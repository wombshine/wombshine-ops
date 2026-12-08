"""Read-only stock look-ups shared by the screens."""

import frappe
from frappe.utils import add_days, flt, getdate, nowdate

from wombshine_ops import model


def default_best_before(item_code, from_date=None):
	shelf, has_expiry = frappe.get_cached_value("Item", item_code, ["shelf_life_in_days", "has_expiry_date"])
	if not has_expiry or not shelf:
		return None
	return str(add_days(from_date or nowdate(), int(shelf)))


def batches(item_code, warehouse):
	"""Batches of an item held in a warehouse, oldest best-before first: [{batch, qty, best_before, expired}]."""
	from erpnext.stock.doctype.batch.batch import get_batch_qty

	if not frappe.get_cached_value("Item", item_code, "has_batch_no"):
		return []
	rows = get_batch_qty(item_code=item_code, warehouse=warehouse, for_stock_levels=True) or []  # include expired
	out = []
	today = getdate(nowdate())
	for r in rows:
		if flt(r.get("qty")) <= 0:
			continue
		expiry = frappe.db.get_value("Batch", r["batch_no"], "expiry_date")
		out.append({"batch": r["batch_no"], "qty": flt(r["qty"], 3), "best_before": str(expiry or ""),
					"expired": bool(expiry and getdate(expiry) < today)})
	return sorted(out, key=lambda b: b["best_before"] or "9999")


def default_supplier(item_code):
	sup = frappe.db.get_value("Item Default", {"parent": item_code, "company": model.COMPANY}, "default_supplier")
	return sup or frappe.db.get_value("Item Supplier", {"parent": item_code}, "supplier")
