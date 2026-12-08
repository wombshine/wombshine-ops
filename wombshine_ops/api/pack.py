"""We packed boxes.

A box holds six truffles of one, two or three types, with one Truffle Card per type, plus the box kit
(insert, sticker, lid, base, holders, two tea bags). Raine says how many boxes of which mix; this records
one Manufacture entry that uses up exactly what was packed and makes the boxes, with a new batch and
best-before. No work order and nothing left in Work In Progress.
"""

from collections import defaultdict

import frappe
from frappe import _

from wombshine_ops import jobs, model


def truffle_card(truffle_code):
	card = "CARD-TRUFFLE-" + truffle_code.removeprefix("TRF-")
	return card if frappe.db.exists("Item", {"name": card, "disabled": 0}) else None


def box_kit():
	"""Box recipe rows other than truffles and cards, per box."""
	bom = frappe.db.get_value("Item", model.BOX, "default_bom")
	if not bom:
		frappe.throw(_("The Period Care Package has no recipe (BOM). Ask Mark."))
	rows = frappe.get_all("BOM Item", filters={"parent": bom}, fields=["item_code", "stock_qty", "qty"], order_by="idx")
	bom_qty = frappe.db.get_value("BOM", bom, "quantity") or 1
	kit = []
	for r in rows:
		group = frappe.get_cached_value("Item", r.item_code, "item_group")
		if group in ("Truffles", "Cards"):
			continue
		kit.append((r.item_code, (r.stock_qty or r.qty) / bom_qty))
	return bom, kit


def _truffles():
	return frappe.get_all("Item", filters={"item_group": "Truffles", "disabled": 0}, fields=["item_code", "item_name"], order_by="item_name")


@frappe.whitelist()
def get_packing_options():
	fg = model.finished_goods()
	return {
		"per_box": model.TRUFFLES_PER_BOX,
		"max_types": model.MAX_TRUFFLE_TYPES,
		"truffles": [
			{**t, "in_stock": jobs.on_hand(t.item_code, fg), "card": truffle_card(t.item_code)}
			for t in _truffles()
		],
		"boxes_in_stock": jobs.on_hand(model.BOX, fg),
	}


def _needs(groups):
	truffle_codes = {t.item_code for t in _truffles()}
	truffles, cards, boxes = defaultdict(float), defaultdict(float), 0
	for g in groups:
		n = jobs.whole(g.get("boxes"), _("Number of boxes"))
		mix = {k: int(v) for k, v in (jobs.parse(g.get("truffles"), {}) or {}).items() if int(v or 0) > 0}
		if not mix:
			frappe.throw(_("Say which truffles went in each box."))
		if len(mix) > model.MAX_TRUFFLE_TYPES:
			frappe.throw(_("A box can hold at most three types of truffle."))
		for code in mix:
			if code not in truffle_codes:
				frappe.throw(_("{0} is not a truffle we pack.").format(code))
		if sum(mix.values()) != model.TRUFFLES_PER_BOX:
			frappe.throw(_("Each box holds six truffles; this mix has {0}.").format(sum(mix.values())))
		for code, per_box in mix.items():
			truffles[code] += per_box * n
			card = truffle_card(code)
			if not card:
				frappe.throw(_("There is no Truffle Card for {0}. Ask Mark to add one.").format(jobs.item_name(code)))
			cards[card] += n
		boxes += n
	return truffles, cards, boxes


@frappe.whitelist(methods=["POST"])
def pack_boxes(groups, posting_date=None):
	groups = jobs.parse(groups, [])
	if not groups:
		frappe.throw(_("Say how many boxes you packed."))
	truffles, cards, boxes = _needs(groups)
	bom, kit = box_kit()
	fg, stores = model.finished_goods(), model.stores()

	needs = {}
	for code, q in truffles.items():
		needs[(code, fg)] = q
	for code, q in cards.items():
		needs[(code, stores)] = q
	for code, per_box in kit:
		needs[(code, stores)] = needs.get((code, stores), 0) + per_box * boxes
	jobs.check_enough(needs)

	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Manufacture"
	se.purpose = "Manufacture"
	se.company = model.COMPANY
	se.from_bom = 0
	se.fg_completed_qty = boxes
	se.remarks = "We packed boxes (ops app): " + "; ".join(
		f"{int(g['boxes'])} × " + " + ".join(f"{v} {jobs.item_name(k)}" for k, v in jobs.parse(g['truffles']).items() if int(v or 0))
		for g in groups)
	for (code, warehouse), q in needs.items():
		se.append("items", {"item_code": code, "qty": q, "s_warehouse": warehouse})
	se.append("items", {"item_code": model.BOX, "qty": boxes, "t_warehouse": fg, "is_finished_item": 1, "bom_no": bom})
	jobs.posting(se, posting_date)
	jobs.submit(se)

	labels = jobs.made_batches(se, {model.BOX})
	summary = _("Packed {0} boxes").format(boxes)
	return jobs.result("We packed boxes", summary, [se], labels=labels)
