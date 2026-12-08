"""We mixed powder.

A printable weigh-out sheet from the recipe, scaled to the grams wanted, with the batch to use first for
each powder. Recording the mix makes one Manufacture entry: powders out of Stores, the mix into Stores
with a new batch and best-before. No work order and nothing left in Work In Progress.
"""

import frappe
from frappe import _
from frappe.utils import flt

from wombshine_ops import jobs, model, stock


@frappe.whitelist()
def get_mixes():
	return [
		{"item_code": m.item_code, "item_name": m.item_name, "in_stock": jobs.on_hand(m.item_code, model.stores())}
		for m in frappe.get_all("Item", filters={"item_group": "Mixed Powders", "disabled": 0, "default_bom": ["is", "set"]},
								fields=["item_code", "item_name"], order_by="item_name")
	]


def _recipe(item_code, grams):
	bom = frappe.db.get_value("Item", item_code, "default_bom")
	if not bom:
		frappe.throw(_("{0} has no recipe. Ask Mark.").format(jobs.item_name(item_code)))
	per = flt(frappe.db.get_value("BOM", bom, "quantity")) or 1
	rows = frappe.get_all("BOM Item", filters={"parent": bom}, fields=["item_code", "item_name", "stock_qty"], order_by="idx")
	return bom, [(r.item_code, r.item_name, flt(r.stock_qty) * grams / per) for r in rows]


@frappe.whitelist()
def get_mix_sheet(item_code, grams):
	grams = jobs.positive(grams, _("Grams"))
	bom, rows = _recipe(item_code, grams)
	stores = model.stores()
	out, short = [], []
	for code, name, need in rows:
		have = jobs.on_hand(code, stores)
		usable = [b for b in stock.batches(code, stores) if not b["expired"]]
		row = {"item_code": code, "item_name": name, "grams": flt(need, 3), "in_stock": flt(have, 3),
			   "use_batch": usable[0]["batch"] if usable else None, "best_before": usable[0]["best_before"] if usable else None}
		out.append(row)
		if have + 1e-9 < need:
			short.append({**row, "short_by": flt(need - have, 3)})
	return {"item_code": item_code, "item_name": jobs.item_name(item_code), "grams": grams, "bom": bom, "rows": out, "short": short}


@frappe.whitelist(methods=["POST"])
def record_mix(item_code, grams, grams_made=None, posting_date=None):
	grams = jobs.positive(grams, _("Grams"))
	made = jobs.positive(grams_made, _("Grams made")) if grams_made not in (None, "") else grams
	bom, rows = _recipe(item_code, grams)
	stores = model.stores()
	jobs.check_enough({(code, stores): need for code, _name, need in rows})

	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Manufacture"
	se.purpose = "Manufacture"
	se.company = model.COMPANY
	se.from_bom = 0
	se.fg_completed_qty = made
	for code, _name, need in rows:
		se.append("items", {"item_code": code, "qty": flt(need, 6), "s_warehouse": stores})
	se.append("items", {"item_code": item_code, "qty": made, "t_warehouse": stores, "is_finished_item": 1, "bom_no": bom})
	se.remarks = f"We mixed powder (ops app): {jobs._fmt(grams)} g planned, {jobs._fmt(made)} g made"
	jobs.posting(se, posting_date)
	jobs.submit(se)
	labels = jobs.made_batches(se, {item_code})
	summary = _("Mixed {0} g of {1}").format(jobs._fmt(made), jobs.item_name(item_code))
	return jobs.result("We mixed powder", summary, [se], labels=labels)
