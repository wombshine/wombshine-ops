"""What we used: After posting, Off to a market, After a market, and Count or throw away.

Only stock is recorded here. Money (Shopify, PayWhirl, SumUp, cash, invoices) is Ellie's side.
"""

from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import flt

from wombshine_ops import jobs, model, stock


def _sellable():
	return frappe.get_all("Item", filters={"item_group": model.SELLABLE_GROUP, "disabled": 0, "is_sales_item": 1},
						  fields=["item_code", "item_name"], order_by="item_name")


@frappe.whitelist()
def get_products():
	fg, stall = model.finished_goods(), model.market_stall()
	return [{**p, "in_stock": jobs.on_hand(p.item_code, fg), "at_market": jobs.on_hand(p.item_code, stall)} for p in _sellable()]


def _lines(lines, *fields):
	out = []
	sellable = {p.item_code for p in _sellable()}
	for l in jobs.parse(lines, []) or []:
		q = {f: flt(l.get(f)) for f in fields}
		if not any(v > 0 for v in q.values()):
			continue
		if l["item_code"] not in sellable:
			frappe.throw(_("{0} is not something we sell.").format(l["item_code"]))
		for f, v in q.items():
			if v < 0 or v != int(v):
				frappe.throw(_("Counts must be whole numbers."))
		out.append({"item_code": l["item_code"], **q})
	return out


def _delivery(customer, rows, remarks, posting_date=None, reference=None):
	"""rows: [(item_code, qty, warehouse)]. Delivery Notes keep notes in 'instructions'."""
	dn = frappe.new_doc("Delivery Note")
	dn.customer = customer
	dn.company = model.COMPANY
	for code, q, warehouse in rows:
		dn.append("items", {"item_code": code, "qty": q, "warehouse": warehouse})
	dn.instructions = remarks
	if reference:
		dn.po_no = reference  # the customer's order numbers (Shopify)
	jobs.posting(dn, posting_date)
	dn.set_missing_values()
	dn.calculate_taxes_and_totals()
	return jobs.submit(dn)


def _issue(rows, remarks, posting_date=None):
	"""rows: [(item_code, qty, warehouse, batch or None)]"""
	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Issue"
	se.purpose = "Material Issue"
	se.company = model.COMPANY
	for code, q, warehouse, batch in rows:
		row = {"item_code": code, "qty": q, "s_warehouse": warehouse}
		if batch:
			row.update({"batch_no": batch, "use_serial_batch_fields": 1})
		se.append("items", row)
	se.remarks = remarks
	jobs.posting(se, posting_date)
	return jobs.submit(se)


def _transfer(rows, source, target, remarks, posting_date=None):
	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Transfer"
	se.purpose = "Material Transfer"
	se.company = model.COMPANY
	se.from_warehouse, se.to_warehouse = source, target
	for code, q in rows:
		se.append("items", {"item_code": code, "qty": q, "s_warehouse": source, "t_warehouse": target})
	se.remarks = remarks
	jobs.posting(se, posting_date)
	return jobs.submit(se)


# ------------------------------------------------------------------------------------ After posting
@frappe.whitelist(methods=["POST"])
def after_posting(lines, parcels=None, reference=None, posting_date=None):
	lines = _lines(lines, "qty")
	if not lines:
		frappe.throw(_("Say what was posted."))
	fg, stores = model.finished_goods(), model.stores()
	if parcels in (None, ""):
		parcels = sum(l["qty"] for l in lines if l["item_code"] == model.BOX) or 0
	parcels = int(flt(parcels))
	postal = parcels if parcels > 0 and frappe.db.exists("Item", {"name": model.POSTAL_BOX, "disabled": 0}) else 0
	needs = {(l["item_code"], fg): l["qty"] for l in lines}
	if postal:
		needs[(model.POSTAL_BOX, stores)] = postal
	jobs.check_enough(needs)

	note = "After posting (ops app)" + (f". Shopify orders: {reference}" if reference else "")
	docs = [_delivery(model.WEB_SHOP_CUSTOMER, [(l["item_code"], l["qty"], fg) for l in lines], note, posting_date, reference)]
	if postal:
		docs.append(_issue([(model.POSTAL_BOX, postal, stores, None)], f"Postal boxes for {parcels} parcels (ops app)", posting_date))
	summary = _("Posted {0}").format(", ".join(f"{jobs._fmt(l['qty'])} {jobs.item_name(l['item_code'])}" for l in lines))
	if postal:
		summary += _(" in {0} postal boxes").format(postal)
	return jobs.result("After posting", summary, docs)


# ---------------------------------------------------------------------------------------- Markets
@frappe.whitelist()
def get_market_stock():
	stall = model.market_stall()
	items = [{"item_code": b.item_code, "item_name": jobs.item_name(b.item_code), "qty": flt(b.actual_qty)}
			 for b in frappe.get_all("Bin", filters={"warehouse": stall, "actual_qty": [">", 0]}, fields=["item_code", "actual_qty"])]
	return {"warehouse": stall, "items": items}


@frappe.whitelist(methods=["POST"])
def off_to_market(market, lines, posting_date=None):
	if not (market or "").strip():
		frappe.throw(_("Which market or festival?"))
	lines = _lines(lines, "qty")
	if not lines:
		frappe.throw(_("Say what you're taking."))
	fg, stall = model.finished_goods(), model.market_stall()
	jobs.check_enough({(l["item_code"], fg): l["qty"] for l in lines})
	se = _transfer([(l["item_code"], l["qty"]) for l in lines], fg, stall, f"Off to {market} (ops app)", posting_date)
	summary = _("Took {0} to {1}").format(", ".join(f"{jobs._fmt(l['qty'])} {jobs.item_name(l['item_code'])}" for l in lines), market)
	return jobs.result("Off to a market", summary, [se])


@frappe.whitelist(methods=["POST"])
def after_market(market, lines, still_away=0, posting_date=None):
	if not (market or "").strip():
		frappe.throw(_("Which market or festival?"))
	lines = _lines(lines, "sold", "given_away", "spoiled")
	fg, stall = model.finished_goods(), model.market_stall()
	needs, sold, issued = defaultdict(float), [], []
	for l in lines:
		source = stall if jobs.on_hand(l["item_code"], stall) > 0 else fg
		used = l["sold"] + l["given_away"] + l["spoiled"]
		needs[(l["item_code"], source)] += used
		if l["sold"]:
			sold.append((l["item_code"], l["sold"], source))
		if l["given_away"]:
			issued.append((l["item_code"], l["given_away"], source, None, "given away or tasters"))
		if l["spoiled"]:
			issued.append((l["item_code"], l["spoiled"], source, None, "spoiled"))
	jobs.check_enough(dict(needs))

	docs = []
	where = f"{market} (ops app)"
	if sold:
		docs.append(_delivery(model.MARKET_CUSTOMER, sold, f"Sold at {where}", posting_date))
	if issued:
		docs.append(_issue([r[:4] for r in issued], f"At {where}: " + "; ".join(f"{jobs._fmt(r[1])} {jobs.item_name(r[0])} {r[4]}" for r in issued), posting_date))
	brought_back = []
	if not int(still_away or 0):
		brought_back = [(i["item_code"], i["qty"]) for i in get_market_stock()["items"]]
		if brought_back:
			docs.append(_transfer(brought_back, stall, fg, f"Back from {where}", posting_date))
	if not docs:
		frappe.throw(_("Nothing to record: say what was sold, given away or spoiled."))

	parts = []
	if sold:
		parts.append(_("sold {0}").format(", ".join(f"{jobs._fmt(q)} {jobs.item_name(c)}" for c, q, _w in sold)))
	if issued:
		parts.append(_("{0} given away or spoiled").format(jobs._fmt(sum(r[1] for r in issued))))
	if brought_back:
		parts.append(_("brought back {0}").format(", ".join(f"{jobs._fmt(q)} {jobs.item_name(c)}" for c, q in brought_back)))
	summary = f"{market}: " + "; ".join(parts)
	return jobs.result("After a market", summary, docs, brought_back=[{"item_code": c, "qty": q} for c, q in brought_back])


# ----------------------------------------------------------------------------- Count or throw away
@frappe.whitelist()
def get_places():
	places = [model.stores(), model.finished_goods(), model.market_stall()]
	return [{"warehouse": w, "name": model.place_name(w)} for w in places if frappe.db.exists("Warehouse", w)]


@frappe.whitelist()
def get_count_sheet(warehouse):
	rows = []
	for b in frappe.get_all("Bin", filters={"warehouse": warehouse, "actual_qty": [">", 0]}, fields=["item_code", "actual_qty", "stock_uom"]):
		name = jobs.item_name(b.item_code)
		batches = stock.batches(b.item_code, warehouse)
		if batches:
			for bt in batches:
				rows.append({"item_code": b.item_code, "item_name": name, "uom": b.stock_uom, "batch": bt["batch"], "expected": bt["qty"],
							 "best_before": bt["best_before"], "expired": bt["expired"]})
		else:
			rows.append({"item_code": b.item_code, "item_name": name, "uom": b.stock_uom, "batch": None, "expected": flt(b.actual_qty, 3),
						 "best_before": None, "expired": False})
	rows.sort(key=lambda r: (r["item_name"], r["best_before"] or ""))
	return {"warehouse": warehouse, "place": model.place_name(warehouse), "rows": rows}


@frappe.whitelist(methods=["POST"])
def record_count(warehouse, lines, posting_date=None):
	expected = {(r["item_code"], r["batch"]): r["expected"] for r in get_count_sheet(warehouse)["rows"]}
	changes = []
	for l in jobs.parse(lines, []) or []:
		if l.get("counted") in (None, ""):
			continue
		counted = flt(l["counted"])
		if counted < 0:
			frappe.throw(_("A count can't be below zero."))
		key = (l["item_code"], l.get("batch") or None)
		if abs(counted - expected.get(key, 0)) > 1e-9:
			changes.append((key, counted, expected.get(key, 0)))
	if not changes:
		return {"job": None, "message": _("Everything matched; nothing to record."), "documents": [], "labels": []}

	sr = frappe.new_doc("Stock Reconciliation")
	sr.purpose = "Stock Reconciliation"
	sr.company = model.COMPANY
	for (code, batch), counted, _was in changes:
		row = {"item_code": code, "warehouse": warehouse, "qty": counted}
		if batch:
			row.update({"batch_no": batch, "use_serial_batch_fields": 1})
		sr.append("items", row)
	jobs.posting(sr, posting_date)
	jobs.submit(sr)
	summary = _("Counted {0}: {1}").format(model.place_name(warehouse), ", ".join(
		f"{jobs.item_name(c)} {jobs._fmt(was)} → {jobs._fmt(n)}" for (c, _b), n, was in changes))
	return jobs.result("Count", summary, [sr])


@frappe.whitelist(methods=["POST"])
def throw_away(item_code, qty, warehouse, reason=None, batch=None, posting_date=None):
	qty = jobs.positive(qty, _("Amount"))
	jobs.check_enough({(item_code, warehouse): qty})
	se = _issue([(item_code, qty, warehouse, batch or None)], f"Thrown away (ops app): {reason or 'no reason given'}", posting_date)
	summary = _("Threw away {0} {1}{2}").format(jobs._fmt(qty), jobs.item_name(item_code), f" ({reason})" if reason else "")
	return jobs.result("Throw away", summary, [se])
