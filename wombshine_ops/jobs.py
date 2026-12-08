"""Shared plumbing for the ops app's jobs: input parsing, stock look-ups, the job log and the reply.

Every job runs as the signed-in person in one request, so it is one database transaction: either every
document is created and submitted, or (on any error) nothing is.
"""

import json

import frappe
from frappe import _
from frappe.utils import flt, nowdate

from wombshine_ops import model


def parse(value, default=None):
	"""Lists and dicts arrive as JSON strings from form posts and as objects from JSON posts."""
	if value is None or value == "":
		return default
	if isinstance(value, str):
		try:
			return json.loads(value)
		except ValueError:
			return value
	return value


def positive(value, what):
	v = flt(value)
	if v <= 0:
		frappe.throw(_("{0} must be more than zero.").format(what))
	return v


def whole(value, what):
	v = flt(value)
	if v <= 0 or v != int(v):
		frappe.throw(_("{0} must be a whole number above zero.").format(what))
	return int(v)


def item_name(item_code):
	return frappe.get_cached_value("Item", item_code, "item_name") or item_code


def on_hand(item_code, warehouse):
	return flt(frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty"))


def check_enough(needs):
	"""needs: {(item_code, warehouse): qty}. Throws one plain-English message listing every shortfall."""
	short = []
	for (item_code, warehouse), qty in needs.items():
		have = on_hand(item_code, warehouse)
		if have + 1e-9 < qty:
			short.append(_("{0}: need {1}, {2} has {3}").format(
				item_name(item_code), _fmt(qty), model.place_name(warehouse), _fmt(have)))
	if short:
		frappe.throw(_("Not enough stock, so nothing was recorded:") + "<br>" + "<br>".join(short), title=_("Not enough stock"))


def _fmt(q):
	q = flt(q, 3)
	return str(int(q)) if q == int(q) else str(q)


def doc_ref(doc):
	return {"doctype": doc.doctype, "name": doc.name, "url": model.desk_url(doc.doctype, doc.name)}


def made_batches(doc, item_codes=None):
	"""Batches created for incoming rows of a submitted stock document (for labels)."""
	out = []
	for row in doc.items:
		if item_codes and row.item_code not in item_codes:
			continue
		incoming = row.get("t_warehouse") or doc.doctype in ("Purchase Receipt", "Subcontracting Receipt")
		if row.doctype == "Stock Entry Detail" and not (row.get("is_finished_item") or (row.get("t_warehouse") and not row.get("s_warehouse"))):
			incoming = False
		if not incoming:
			continue
		batches = []
		if row.get("batch_no"):
			batches.append(row.batch_no)
		if row.get("serial_and_batch_bundle"):
			batches += frappe.get_all("Serial and Batch Entry", filters={"parent": row.serial_and_batch_bundle}, pluck="batch_no")
		for b in batches:
			if b and b not in [o["batch"] for o in out]:
				out.append(label(b, qty=row.get("qty") or row.get("received_qty")))
	return out


def label(batch, qty=None):
	b = frappe.db.get_value("Batch", batch, ["name", "item", "item_name", "expiry_date", "manufacturing_date"], as_dict=True)
	return {"batch": b.name, "item_code": b.item, "item_name": b.item_name, "best_before": str(b.expiry_date or ""),
			"made_on": str(b.manufacturing_date or ""), "qty": flt(qty) if qty else None}


def record(job_type, summary, docs):
	job = frappe.get_doc({
		"doctype": "Ops Job", "job_type": job_type, "summary": summary, "status": "Done",
		"documents": [{"reference_doctype": d.doctype, "reference_name": d.name} for d in docs],
	})
	job.insert(ignore_permissions=True)  # the log only; the documents themselves were made as the user
	return job.name


def result(job_type, summary, docs, labels=None, **extra):
	job = record(job_type, summary, docs)
	return {"job": job, "message": summary, "documents": [doc_ref(d) for d in docs], "labels": labels or [], **extra}


def submit(doc):
	"""Insert and submit directly. ERPNext's own mapper flags (save=1, submit=1) swallow errors."""
	doc.insert()
	doc.submit()
	doc.reload()  # bundles and batches are written during submit
	return doc


def posting(doc, posting_date=None):
	if posting_date and str(posting_date) != nowdate():
		doc.posting_date = posting_date
		doc.set_posting_time = 1
	return doc
