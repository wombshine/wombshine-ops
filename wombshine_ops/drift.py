"""The daily drift check (design §3): settings and item flags that matter, stock stuck in Work In
Progress, and forgotten drafts. Mailed to Mark when anything is wrong; also shown on the home page."""

import frappe
from frappe.utils import add_days, flt, now_datetime

from wombshine_ops import model

STOCK_DOCTYPES = ["Stock Entry", "Purchase Receipt", "Subcontracting Receipt", "Delivery Note", "Stock Reconciliation"]


def _p(kind, problem, fix, url=None):
	return {"kind": kind, "problem": problem, "fix": fix, "url": url}


def find_problems():
	out = []
	if frappe.db.get_value("Stock Entry Type", "Material Transfer", "add_to_transit"):
		out.append(_p("add_to_transit", "'Add to Transit' is ticked on the Material Transfer stock entry type.",
					  "Untick it, or every move offers only Goods In Transit.", model.desk_url("Stock Entry Type", "Material Transfer")))
	for it in frappe.get_all("Item", filters={"has_batch_no": 1, "has_serial_no": 1, "disabled": 0}, fields=["name", "item_name"]):
		out.append(_p("serial_on_batch", f"{it.item_name} has both batches and serial numbers.", "Untick Has Serial No (check its stock first).",
					  model.desk_url("Item", it.name)))
	for it in frappe.get_all("Item", filters={"item_group": ["in", ["Nutrient Powders", "Mixed Powders", "Cacao"]], "stock_uom": ["!=", "Gram"], "disabled": 0},
							 fields=["name", "item_name", "stock_uom"]):
		out.append(_p("powder_not_grams", f"{it.item_name} is counted in {it.stock_uom}, not grams.", "Powders are kept in grams; it may be a duplicate.",
					  model.desk_url("Item", it.name)))
	for it in frappe.get_all("Item", filters={"has_expiry_date": 1, "disabled": 0}, fields=["name", "item_name", "shelf_life_in_days"]):
		if not it.shelf_life_in_days:
			out.append(_p("no_shelf_life", f"{it.item_name} has no shelf life, so new batches get no best-before.", "Set Shelf Life in Days.",
						  model.desk_url("Item", it.name)))
	if frappe.db.get_single_value("Stock Settings", "allow_negative_stock"):
		out.append(_p("negative_stock", "Negative stock is allowed.", "Untick Allow Negative Stock in Stock Settings.", model.desk_url("Stock Settings")))
	for w in frappe.get_all("Warehouse", filters={"customer": ["is", "set"]}, fields=["name"]):
		out.append(_p("customer_warehouse", f"Warehouse {w.name} belongs to a customer.", "Stockists are customers with addresses; disable this warehouse.",
					  model.desk_url("Warehouse", w.name)))
	running = frappe.get_all("Work Order", filters={"status": "In Process", "docstatus": 1}, pluck="name")
	for b in frappe.get_all("Bin", filters={"warehouse": model.wip(), "actual_qty": [">", 0]}, fields=["item_code", "actual_qty"]):
		if not running:
			out.append(_p("stock_in_wip", f"{flt(b.actual_qty):g} {frappe.get_cached_value('Item', b.item_code, 'item_name')} is sitting in Work In Progress with no job running.",
						  "Move it to Stores or Finished Goods (or finish the job).", model.desk_url("Stock Entry") + "/new"))
	cutoff = add_days(now_datetime(), -1)
	for dt in STOCK_DOCTYPES:
		for d in frappe.get_all(dt, filters={"docstatus": 0, "creation": ["<", cutoff]}, fields=["name", "owner"]):
			out.append(_p("old_draft", f"{dt} {d.name} (by {d.owner}) has been a draft for over a day.", "Submit it or delete it.",
						  model.desk_url(dt, d.name)))
	for it in frappe.get_all("Item", filters={"creation": [">", cutoff], "disabled": 0}, fields=["name", "item_name", "owner"]):
		if it.owner != "Administrator":
			out.append(_p("new_item", f"New item {it.name} ({it.item_name}) added by {it.owner}.", "Check it isn't a duplicate.",
						  model.desk_url("Item", it.name)))
	return out


def recipients():
	return frappe.conf.get("wombshine_ops_alerts") or ["mark@wombshine.com"]


def daily_check():
	problems = find_problems()
	if not problems:
		return False
	rows = "".join(f"<li>{p['problem']} {p['fix']}" + (f" <a href='{frappe.utils.get_url(p['url'])}'>Open</a>" if p.get("url") else "") + "</li>" for p in problems)
	frappe.sendmail(recipients=recipients(), subject=f"ERPNext: {len(problems)} thing(s) to check",
					message=f"<p>The ops app's daily check found:</p><ul>{rows}</ul>")
	return True
