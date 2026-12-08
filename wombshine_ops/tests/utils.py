"""Shared helpers for the wombshine_ops tests.

The tests run against the local dev site (dev/bench.sh init), which holds the Wombshine model from
setup_wombshine.py and the sandbox opening stock. Every test runs as the operator test user, who has
full permissions like Raine (decision 2, 2026-12-04), and is rolled back afterwards.
"""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

OPERATOR = "raine@example.com"
STORES, FG, WIP, MARKET = "Stores - WS", "Finished Goods - WS", "Work In Progress - WS", "Market Stall - WS"


class OpsTestCase(IntegrationTestCase):
	def setUp(self):
		frappe.set_user(OPERATOR)
		frappe.local.message_log = []

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	# ---- helpers -------------------------------------------------------------------------------
	def qty(self, item_code, warehouse):
		return frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty") or 0

	def as_admin(self):
		frappe.set_user("Administrator")

	def receive(self, item_code, qty, warehouse, rate=1.0, expiry=None, posting_date=None):
		"""Book stock in directly (as Administrator, like the set-up scripts), returning the batch made."""
		user = frappe.session.user
		frappe.set_user("Administrator")
		se = frappe.get_doc({
			"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": warehouse,
			"posting_date": posting_date or nowdate(), "set_posting_time": 1 if posting_date else 0,
			"items": [{"item_code": item_code, "qty": qty, "basic_rate": rate, "t_warehouse": warehouse}],
		}).insert()
		se.submit()
		se.reload()
		frappe.set_user(user)
		batch = _batch_of(se.items[0])
		if batch and expiry:
			frappe.db.set_value("Batch", batch, "expiry_date", expiry)
		return batch

	def messages(self):
		return " ".join(str(m.get("message", m)) if isinstance(m, dict) else str(m) for m in frappe.local.message_log)


def _batch_of(row):
	if row.get("batch_no"):
		return row.batch_no
	if row.get("serial_and_batch_bundle"):
		return frappe.db.get_value("Serial and Batch Entry", {"parent": row.serial_and_batch_bundle}, "batch_no")
	return None


def days(n):
	return add_days(nowdate(), n)
