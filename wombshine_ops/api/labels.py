"""Batch labels for the Dymo LabelWriter on Large Address labels (Dymo 99012, 89 x 36 mm).

Packs and truffles arrive without a best-before, so every batch we receive or make gets one. The label
page is /ops_labels?batches=A,B&copies=2, printed from the browser to the label printer."""

import io

import frappe
from frappe.utils import cint, formatdate

from wombshine_ops import jobs


def qr_svg(text):
	try:
		import pyqrcode
	except ImportError:
		return ""
	buf = io.BytesIO()
	pyqrcode.create(text, error="M").svg(buf, scale=2, quiet_zone=1, xmldecl=False, svgns=True, omithw=True)
	return buf.getvalue().decode()


@frappe.whitelist()
def get_labels(batches, copies=1):
	batches = jobs.parse(batches, [])
	if isinstance(batches, str):
		batches = [b for b in batches.split(",") if b]
	out = []
	for b in batches:
		if not frappe.has_permission("Batch", "read", b):
			continue
		lab = jobs.label(b)
		lab["best_before_text"] = formatdate(lab["best_before"], "dd MMM yyyy") if lab["best_before"] else ""
		lab["made_on_text"] = formatdate(lab["made_on"], "dd MMM yyyy") if lab["made_on"] else ""
		lab["qr"] = qr_svg(b)
		out += [lab] * max(1, min(cint(copies) or 1, 50))
	return out


@frappe.whitelist()
def get_batches_in_stock():
	"""Every batch with stock in Stores, Finished Goods or at a market, newest first, for reprinting labels."""
	from wombshine_ops import model, stock

	places = [model.stores(), model.finished_goods(), model.market_stall()]
	out = []
	for b in frappe.get_all("Bin", filters={"warehouse": ["in", places], "actual_qty": [">", 0]}, fields=["item_code", "warehouse"]):
		for bt in stock.batches(b.item_code, b.warehouse):
			out.append({**bt, "item_code": b.item_code, "item_name": jobs.item_name(b.item_code), "place": model.place_name(b.warehouse)})
	return sorted(out, key=lambda r: r["batch"], reverse=True)
