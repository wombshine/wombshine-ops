"""A delivery arrived.

Raine picks the order, ticks what came and how much. Supplier packs carry no best-before, so each line
gets one from the item's shelf life, which Raine can change. One Purchase Receipt is made and submitted,
the batches get their best-before in the same step, and labels are offered for the packs.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate

from wombshine_ops import jobs, model, stock


@frappe.whitelist()
def get_open_orders(supplier=None):
	filters = {"docstatus": 1, "is_subcontracted": 0, "status": ["in", ["To Receive and Bill", "To Receive"]]}
	if supplier:
		filters["supplier"] = supplier
	orders = []
	for po in frappe.get_all("Purchase Order", filters=filters, fields=["name", "supplier", "schedule_date", "transaction_date"],
							 order_by="schedule_date asc"):
		lines = []
		for it in frappe.get_all("Purchase Order Item", filters={"parent": po.name},
								 fields=["name", "item_code", "item_name", "qty", "received_qty", "stock_uom", "uom", "conversion_factor"],
								 order_by="idx"):
			pending = flt(it.qty) - flt(it.received_qty)
			if pending <= 0:
				continue
			lines.append({"po_detail": it.name, "item_code": it.item_code, "item_name": it.item_name, "pending": flt(pending, 3),
						  "uom": it.uom, "best_before": stock.default_best_before(it.item_code),
						  "batch_tracked": bool(frappe.get_cached_value("Item", it.item_code, "has_batch_no"))})
		if lines:
			orders.append({**po, "schedule_date": str(po.schedule_date), "transaction_date": str(po.transaction_date),
						   "late": getdate(po.schedule_date) < getdate(), "lines": lines, "url": model.desk_url("Purchase Order", po.name)})
	return orders


@frappe.whitelist(methods=["POST"])
def receive_delivery(purchase_order, lines, posting_date=None):
	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt

	lines = {l["po_detail"]: l for l in (jobs.parse(lines, []) or []) if flt(l.get("qty")) > 0}
	if not lines:
		frappe.throw(_("Tick what came and say how much."))
	pr = make_purchase_receipt(purchase_order)
	pr.items = [row for row in pr.items if row.purchase_order_item in lines]
	if not pr.items:
		frappe.throw(_("Those lines are not open on {0}.").format(purchase_order))
	for row in pr.items:
		q = jobs.positive(lines[row.purchase_order_item]["qty"], row.item_name)
		row.qty = q
		row.received_qty = q
		row.rejected_qty = 0
	jobs.posting(pr, posting_date)
	pr.remarks = "A delivery arrived (ops app)"
	jobs.submit(pr)

	labels = []
	for row in pr.items:
		wanted = lines[row.purchase_order_item].get("best_before")
		for lab in jobs.made_batches(_only(pr, row)):
			if wanted and str(getdate(wanted)) != lab["best_before"]:
				frappe.db.set_value("Batch", lab["batch"], "expiry_date", getdate(wanted))
			labels.append(jobs.label(lab["batch"], qty=row.qty))
	summary = _("Received from {0}: {1}").format(pr.supplier, ", ".join(f"{jobs._fmt(r.qty)} {r.uom} {r.item_name}" for r in pr.items))
	return jobs.result("A delivery arrived", summary, [pr], labels=labels)


class _only:
	"""One row of a document, for made_batches()."""

	def __init__(self, doc, row):
		self.doctype, self.items = doc.doctype, [row]
