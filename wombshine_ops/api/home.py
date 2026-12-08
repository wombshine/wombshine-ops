"""Home: the Monday check as cards, read only. Reads Bin, Batch and document lists (never the
background Stock Balance report), so it opens straight away."""

import frappe
from frappe.utils import add_days, flt, getdate, nowdate

from wombshine_ops import drift, jobs, model, stock
from wombshine_ops.api import receive, truffles, used


def _drafts():
	out = []
	for dt in drift.STOCK_DOCTYPES + ["Purchase Order", "Subcontracting Order"]:
		for d in frappe.get_all(dt, filters={"docstatus": 0}, fields=["name", "creation", "owner"], order_by="creation asc"):
			out.append({"doctype": dt, "name": d.name, "owner": d.owner, "since": str(getdate(d.creation)), "url": model.desk_url(dt, d.name)})
	return out


def _wip():
	return [{"item_code": b.item_code, "item_name": jobs.item_name(b.item_code), "qty": flt(b.actual_qty, 3)}
			for b in frappe.get_all("Bin", filters={"warehouse": model.wip(), "actual_qty": [">", 0]}, fields=["item_code", "actual_qty"])]


def _ready():
	fg, stall = model.finished_goods(), model.market_stall()
	out = []
	for p in frappe.get_all("Item", filters={"item_group": model.SELLABLE_GROUP, "disabled": 0, "is_sales_item": 1}, fields=["item_code", "item_name"], order_by="item_name"):
		good = [b for b in stock.batches(p.item_code, fg) if not b["expired"]]
		out.append({**p, "qty": jobs.on_hand(p.item_code, fg), "at_market": jobs.on_hand(p.item_code, stall),
					"best_before": good[0]["best_before"] if good else None})
	return out


def _batches_by_date(days_ahead=30):
	soon, gone = [], []
	horizon = getdate(add_days(nowdate(), days_ahead))
	places = [model.stores(), model.finished_goods(), model.market_stall()]
	for b in frappe.get_all("Bin", filters={"warehouse": ["in", places], "actual_qty": [">", 0]}, fields=["item_code", "warehouse"]):
		for bt in stock.batches(b.item_code, b.warehouse):
			if not bt["best_before"]:
				continue
			row = {"item_code": b.item_code, "item_name": jobs.item_name(b.item_code), "place": model.place_name(b.warehouse), **bt}
			if bt["expired"]:
				gone.append(row)
			elif getdate(bt["best_before"]) <= horizon:
				soon.append(row)
	key = lambda r: r["best_before"]
	return sorted(soon, key=key), sorted(gone, key=key)


def _shopping():
	out = []
	for r in frappe.get_all("Item Reorder", fields=["parent", "warehouse", "warehouse_reorder_level", "warehouse_reorder_qty"]):
		have = jobs.on_hand(r.parent, r.warehouse)
		if flt(r.warehouse_reorder_level) and have < flt(r.warehouse_reorder_level):
			out.append({"item_code": r.parent, "item_name": jobs.item_name(r.parent), "have": have, "reorder_level": flt(r.warehouse_reorder_level),
						"supplier": stock.default_supplier(r.parent)})
	for mr in frappe.get_all("Material Request", filters={"docstatus": 1, "status": ["in", ["Pending", "Partially Ordered"]]}, fields=["name", "schedule_date"]):
		out.append({"material_request": mr.name, "url": model.desk_url("Material Request", mr.name), "needed_by": str(mr.schedule_date)})
	return out


@frappe.whitelist()
def get_home():
	soon, gone = _batches_by_date()
	return {
		"user": {"name": frappe.session.user, "full_name": frappe.utils.get_fullname(frappe.session.user)},
		"attention": {"drafts": _drafts(), "wip": _wip()},
		"ready": _ready(),
		"use_first": soon,
		"expired": gone,
		"chocolatiers": truffles.get_owed(),
		"on_the_way": [{"name": o["name"], "supplier": o["supplier"], "due": o["schedule_date"], "late": o["late"], "url": o["url"],
						"lines": len(o["lines"])} for o in receive.get_open_orders()],
		"at_market": used.get_market_stock()["items"],
		"shopping": _shopping(),
		"links": {"desk": "/desk", "handbook": "/handbook", "apps": "/apps"},
	}


@frappe.whitelist()
def get_problems():
	return drift.find_problems()
