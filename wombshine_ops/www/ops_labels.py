"""Printable batch labels: /ops_labels?batches=A,B&copies=2 (DYMO LabelWriter, Large Address 99012, 89 x 36 mm)."""

from urllib.parse import quote

import frappe

from wombshine_ops.api.labels import get_labels

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=" + quote("/ops/labels")
		raise frappe.Redirect
	context.no_cache = 1
	context.labels = get_labels(frappe.form_dict.get("batches") or "", frappe.form_dict.get("copies") or 1)
	return context
