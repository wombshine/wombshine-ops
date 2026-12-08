"""Recent and undo: the person's own jobs, and a plain-English undo for today's.

Undo cancels the job's documents in reverse order, in one transaction. Anything ERPNext won't cancel
(for example boxes already posted) stops the undo with the reason, and nothing changes.
"""

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime, nowdate

from wombshine_ops import model


def _can_undo(job):
	return job.status == "Done" and job.owner == frappe.session.user and getdate(job.creation) == getdate(nowdate())


@frappe.whitelist()
def get_recent(limit=20):
	out = []
	for j in frappe.get_all("Ops Job", filters={"owner": frappe.session.user}, fields=["name", "job_type", "summary", "status", "creation", "owner"],
							order_by="creation desc", limit=int(limit)):
		docs = frappe.get_all("Ops Job Document", filters={"parent": j.name, "parenttype": "Ops Job"},
							  fields=["reference_doctype", "reference_name"], order_by="idx")
		out.append({**j, "creation": str(j.creation), "can_undo": _can_undo(j),
					"documents": [{"doctype": d.reference_doctype, "name": d.reference_name, "url": model.desk_url(d.reference_doctype, d.reference_name)} for d in docs]})
	return out


@frappe.whitelist(methods=["POST"])
def undo(job):
	j = frappe.get_doc("Ops Job", job)
	if j.owner != frappe.session.user:
		frappe.throw(_("You can only undo your own jobs. Open the documents in ERPNext instead."))
	if j.status == "Undone":
		frappe.throw(_("This job has already been undone."))
	if getdate(j.creation) != getdate(nowdate()):
		frappe.throw(_("Only today's jobs can be undone here. Open the documents in ERPNext to cancel or amend them."))
	for d in reversed(j.documents):
		doc = frappe.get_doc(d.reference_doctype, d.reference_name)
		try:
			if doc.docstatus == 1:
				doc.cancel()
			elif doc.docstatus == 0:
				doc.delete()
		except frappe.ValidationError as e:
			frappe.throw(_("Couldn't undo {0} {1}, so nothing was changed: {2}").format(d.reference_doctype, d.reference_name, e))
	j.db_set({"status": "Undone", "undone_by": frappe.session.user, "undone_on": now_datetime()})
	return {"job": j.name, "message": _("Undone: {0}").format(j.summary)}


@frappe.whitelist()
def job_for(doctype, name):
	"""The ops-app job that made this document, if any (for ERPNext's 'Open in ops app' button)."""
	parent = frappe.db.get_value("Ops Job Document", {"reference_doctype": doctype, "reference_name": name, "parenttype": "Ops Job"}, "parent")
	if not parent:
		return None
	return {"job": parent, "job_type": frappe.db.get_value("Ops Job", parent, "job_type"), "url": "/ops/recent"}
