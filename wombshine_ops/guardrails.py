"""Server-side guardrails (design §3).

Raine keeps full permissions (decision 2, 2026-12-04), so the desk will not stop the mistakes found on the
live site on 2026-11-05. These hooks refuse those specific changes for every user, in the desk, the ops app
and the API, each with a plain-English reason. Administrator (the set-up script) is exempt, so Mark can
still make a deliberate change through setup_wombshine.py.
"""

import frappe
from frappe import _
from frappe.utils import getdate

from wombshine_ops import model

ASK = _("If this really needs changing, ask Mark.")


def _exempt():
	return (
		frappe.session.user == "Administrator"
		or frappe.flags.in_install
		or frappe.flags.in_migrate
		or frappe.flags.in_patch
		or frappe.flags.in_setup_wizard
	)


def _refuse(message):
	frappe.throw(f"{message} {ASK}", title=_("Not allowed"))


# ---------------------------------------------------------------------------------------- warehouses
def warehouse_validate(doc, method=None):
	if _exempt():
		return
	if doc.get("customer"):
		_refuse(_("A shop or stockist is a customer with an address, not one of our warehouses. Add their shop as an address on the customer instead."))


def stock_entry_type_validate(doc, method=None):
	if _exempt():
		return
	if doc.name == "Material Transfer" and doc.get("add_to_transit"):
		_refuse(_("'Add to Transit' must stay off for Material Transfer, or every move offers only Goods In Transit."))


# --------------------------------------------------------------------------------------------- items
def item_validate(doc, method=None):
	if _exempt():
		return
	if doc.get("has_batch_no") and doc.get("has_serial_no"):
		_refuse(_("{0} is tracked by batch and best-before, so it can't also have serial numbers.").format(doc.item_name or doc.name))


def item_before_insert(doc, method=None):
	"""Warn (don't block) when a new item looks like one we already have: duplicates split stock."""
	similar = similar_items(doc.item_name or doc.item_code, exclude=doc.item_code)
	if similar:
		listing = ", ".join(f"{s['item_code']} ({s['item_name']})" for s in similar[:3])
		frappe.msgprint(
			_("This looks similar to an item we already have: {0}. If it's the same thing, use that item instead, or stock will be split.").format(listing),
			title=_("Similar item exists"), indicator="orange",
		)


def similar_items(name, exclude=None, threshold=85):
	from rapidfuzz import fuzz

	name = (name or "").strip().lower()
	if not name:
		return []
	out = []
	for it in frappe.get_all("Item", filters={"disabled": 0}, fields=["item_code", "item_name"]):
		if it.item_code == exclude:
			continue
		score = max(fuzz.token_set_ratio(name, (it.item_name or "").lower()), fuzz.token_set_ratio(name, it.item_code.lower()))
		if score >= threshold:
			out.append({**it, "score": score})
	return sorted(out, key=lambda s: -s["score"])


# ------------------------------------------------------------------------------- where stock may go
def _check_target(item_code, warehouse, in_work_order=False):
	if not warehouse:
		return
	group, name = frappe.get_cached_value("Item", item_code, ["item_group", "item_name"])
	if warehouse == model.wip():
		if not in_work_order:
			_refuse(_("{0}: Work In Progress is only for stock inside a running mixing or packing job. Put it in {1}.").format(
				name, " or ".join(sorted(model.place_name(w) for w in (model.home_warehouses(group) or {model.stores()})))))
		return
	allowed = model.home_warehouses(group)
	if allowed is not None and warehouse not in allowed:
		_refuse(_("{0} belongs in {1}, not {2}.").format(
			name, " or ".join(sorted(model.place_name(w) for w in allowed)), model.place_name(warehouse)))


def stock_entry_validate(doc, method=None):
	if _exempt():
		return
	in_wo = bool(doc.get("work_order"))
	for row in doc.items:
		_check_target(row.item_code, row.t_warehouse, in_work_order=in_wo)


def purchase_receipt_validate(doc, method=None):
	if _exempt():
		return
	for row in doc.items:
		_check_target(row.item_code, row.warehouse)


def subcontracting_receipt_validate(doc, method=None):
	if _exempt():
		return
	for row in doc.items:
		_check_target(row.item_code, row.warehouse)


def stock_reconciliation_validate(doc, method=None):
	if _exempt():
		return
	for row in doc.items:
		_check_target(row.item_code, row.warehouse)


# ---------------------------------------------------------------------------------- expired stock
def batches_of(doc):
	"""(item_code, batch_no) for every row of a stock document, from batch_no or its bundle."""
	out = []
	for row in doc.items:
		if row.get("batch_no"):
			out.append((row.item_code, row.batch_no))
		if row.get("serial_and_batch_bundle"):
			for b in frappe.get_all("Serial and Batch Entry", filters={"parent": row.serial_and_batch_bundle}, pluck="batch_no"):
				if b:
					out.append((row.item_code, b))
	return out


def delivery_note_on_submit(doc, method=None):
	"""ERPNext only stops expired batches on four stock-entry purposes; never send them to a customer."""
	if doc.get("is_return"):
		return
	posting = getdate(doc.posting_date)
	for item_code, batch in batches_of(doc):
		expiry = frappe.db.get_value("Batch", batch, "expiry_date")
		if expiry and getdate(expiry) < posting:
			frappe.throw(_("Batch {0} of {1} is past its best-before ({2}), so it can't be sent out. Throw it away instead (Count or throw away).").format(
				batch, item_code, frappe.format(expiry, "Date")), title=_("Past its best-before"))
