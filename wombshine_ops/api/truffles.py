"""Order truffles and Truffles arrived.

Ordering works out how much powder to post: 2.5 g per truffle, less what the chocolatier already holds
beyond their open orders. It records the subcontract Purchase Order, the Subcontracting Order and the
powder sent, in one step. When truffles arrive, one Subcontracting Receipt books them into Finished Goods
with a new batch and best-before; the powder they used comes off the chocolatier's stock.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from wombshine_ops import jobs, model, stock


def _sc_bom(truffle):
	sc = frappe.db.get_value("Subcontracting BOM", {"finished_good": truffle, "is_active": 1},
							 ["name", "service_item", "service_item_qty", "finished_good_qty", "finished_good_bom"], as_dict=True)
	if not sc:
		frappe.throw(_("{0} is not set up to be made by a chocolatier. Ask Mark.").format(jobs.item_name(truffle)))
	return sc


def _per_truffle(truffle):
	"""What we supply per truffle: [(item_code, qty)] from the truffle's recipe."""
	bom = _sc_bom(truffle).finished_good_bom or frappe.db.get_value("Item", truffle, "default_bom")
	per = flt(frappe.db.get_value("BOM", bom, "quantity")) or 1
	return [(r.item_code, flt(r.stock_qty) / per) for r in frappe.get_all("BOM Item", filters={"parent": bom}, fields=["item_code", "stock_qty"])]


def _open_orders(supplier=None):
	filters = {"docstatus": 1, "status": ["not in", ["Completed", "Closed", "Cancelled"]]}
	if supplier:
		filters["supplier"] = supplier
	return frappe.get_all("Subcontracting Order", filters=filters, fields=["name", "supplier", "schedule_date", "supplier_warehouse"],
						  order_by="schedule_date asc")


def _pending(sco_name):
	out = []
	for it in frappe.get_all("Subcontracting Order Item", filters={"parent": sco_name}, fields=["item_code", "item_name", "qty", "received_qty"]):
		p = flt(it.qty) - flt(it.received_qty)
		if p > 0:
			out.append({"item_code": it.item_code, "item_name": it.item_name, "pending": p, "ordered": flt(it.qty)})
	return out


@frappe.whitelist()
def get_truffle_options():
	out = []
	for t in frappe.get_all("Item", filters={"item_group": "Truffles", "disabled": 0, "is_sub_contracted_item": 1},
							fields=["item_code", "item_name"], order_by="item_name"):
		out.append({**t, "chocolatier": stock.default_supplier(t.item_code), "in_stock": jobs.on_hand(t.item_code, model.finished_goods())})
	return out


@frappe.whitelist()
def get_truffle_plan(truffle, qty):
	qty = jobs.whole(qty, _("Number of truffles"))
	chocolatier = stock.default_supplier(truffle)
	if not chocolatier:
		frappe.throw(_("No chocolatier is set for {0}. Ask Mark.").format(jobs.item_name(truffle)))
	choc_wh = model.wh(chocolatier)
	materials = []
	for code, per in _per_truffle(truffle):
		committed = 0
		for sco in _open_orders(chocolatier):
			for p in _pending(sco.name):
				committed += p["pending"] * dict(_per_truffle(p["item_code"])).get(code, 0)
		held = jobs.on_hand(code, choc_wh)
		need = per * qty
		send = max(0.0, need - max(0.0, held - committed))
		materials.append({"item_code": code, "item_name": jobs.item_name(code), "needed": flt(need, 3), "at_chocolatier": flt(held, 3),
						  "promised": flt(committed, 3), "to_send": flt(send, 3), "in_stores": jobs.on_hand(code, model.stores())})
	first = materials[0] if materials else {}
	return {"truffle": truffle, "truffle_name": jobs.item_name(truffle), "qty": qty, "chocolatier": chocolatier,
			"chocolatier_warehouse": choc_wh, "materials": materials,
			"powder_needed": first.get("needed", 0), "powder_at_chocolatier": first.get("at_chocolatier", 0),
			"powder_to_send": first.get("to_send", 0)}


@frappe.whitelist(methods=["POST"])
def order_truffles(truffle, qty, wanted_by, send_powder=1):
	from erpnext.buying.doctype.purchase_order.purchase_order import make_subcontracting_order
	from erpnext.controllers.subcontracting_controller import make_rm_stock_entry

	plan = get_truffle_plan(truffle, qty)
	qty = plan["qty"]
	if getdate(wanted_by) < getdate(nowdate()):
		frappe.throw(_("'Wanted by' can't be in the past."))
	sc = _sc_bom(truffle)
	send = [m for m in plan["materials"] if m["to_send"] > 0] if int(send_powder) else []
	jobs.check_enough({(m["item_code"], model.stores()): m["to_send"] for m in send})

	po = frappe.new_doc("Purchase Order")
	po.supplier = plan["chocolatier"]
	po.company = model.COMPANY
	po.is_subcontracted = 1
	po.supplier_warehouse = plan["chocolatier_warehouse"]
	po.schedule_date = wanted_by
	po.set_warehouse = model.finished_goods()
	po.append("items", {"item_code": sc.service_item, "qty": qty * flt(sc.service_item_qty or 1) / flt(sc.finished_good_qty or 1),
						"fg_item": truffle, "fg_item_qty": qty, "schedule_date": wanted_by, "warehouse": model.finished_goods()})
	jobs.submit(po)

	sco = make_subcontracting_order(po.name)
	sco.supplier_warehouse = plan["chocolatier_warehouse"]
	if sco.meta.has_field("set_reserve_warehouse"):
		sco.set_reserve_warehouse = model.stores()  # our powder is kept in Stores
	for r in sco.get("supplied_items") or []:
		r.reserve_warehouse = model.stores()
	jobs.submit(sco)
	docs = [po, sco]

	if send:
		se = make_rm_stock_entry(sco.name)
		se = frappe.get_doc(se) if isinstance(se, dict) else se
		wanted = {m["item_code"]: m["to_send"] for m in send}
		se.items = [r for r in se.items if wanted.get(r.item_code)]
		for r in se.items:
			r.qty = wanted[r.item_code]
			r.s_warehouse = model.stores()
			r.t_warehouse = plan["chocolatier_warehouse"]
		se.remarks = "Powder posted with the truffle order (ops app)"
		jobs.submit(se)
		docs.append(se)

	summary = _("Ordered {0} {1} from {2} by {3}").format(qty, plan["truffle_name"], plan["chocolatier"], frappe.format(wanted_by, "Date"))
	if send:
		summary += _("; post them {0}").format(", ".join(f"{jobs._fmt(m['to_send'])} g {m['item_name']}" for m in send))
	return jobs.result("Order truffles", summary, docs, powder_to_send=send)


@frappe.whitelist()
def get_owed():
	out = []
	for sco in _open_orders():
		pending = _pending(sco.name)
		if not pending:
			continue
		out.append({"name": sco.name, "chocolatier": sco.supplier, "wanted_by": str(sco.schedule_date),
					"late": bool(sco.schedule_date and getdate(sco.schedule_date) < getdate()),
					"items": pending, "pending": sum(p["pending"] for p in pending), "url": model.desk_url("Subcontracting Order", sco.name),
					"powder_held": jobs.on_hand("MIX-PERIOD", sco.supplier_warehouse) if sco.supplier_warehouse else 0})
	return out


@frappe.whitelist(methods=["POST"])
def truffles_arrived(subcontracting_order, qty, note=None, posting_date=None):
	from erpnext.subcontracting.doctype.subcontracting_order.subcontracting_order import make_subcontracting_receipt

	qty = jobs.whole(qty, _("Number of truffles"))
	pending = _pending(subcontracting_order)
	if not pending:
		frappe.throw(_("Nothing is still owed on {0}.").format(subcontracting_order))
	if qty > pending[0]["pending"]:
		frappe.throw(_("Only {0} are still owed on this order. If more came, open it in ERPNext.").format(jobs._fmt(pending[0]["pending"])))
	scr = make_subcontracting_receipt(subcontracting_order)
	scr = frappe.get_doc(scr) if isinstance(scr, dict) else scr
	scr.items = scr.items[:1]
	scr.items[0].qty = qty
	scr.items[0].received_qty = qty
	scr.items[0].rejected_qty = 0
	scr.items[0].warehouse = model.finished_goods()
	scr.remarks = "Truffles arrived (ops app)" + (f": {note}" if note else "")
	jobs.posting(scr, posting_date)
	scr.set_missing_values()
	jobs.submit(scr)
	labels = jobs.made_batches(scr, {scr.items[0].item_code})
	summary = _("{0} {1} arrived from {2}").format(qty, scr.items[0].item_name, scr.supplier)
	return jobs.result("Truffles arrived", summary, [scr], labels=labels)
