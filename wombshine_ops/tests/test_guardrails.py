"""Server-side guardrails: refuse the specific changes that went wrong on the live site (design §3).
They apply to everyone in the desk, the ops app and the API, except Administrator (the set-up script)."""

import frappe

from wombshine_ops.tests.utils import FG, STORES, WIP, OpsTestCase, days


class TestWarehouseRules(OpsTestCase):
	def test_warehouse_cannot_belong_to_a_customer(self):
		wh = frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Kindly", "company": "Wombshine",
							 "customer": "Kindly of Brighton"})
		with self.assertRaisesRegex(frappe.ValidationError, "address"):
			wh.insert()

	def test_plain_warehouse_is_fine(self):
		frappe.get_doc({"doctype": "Warehouse", "warehouse_name": "Spare Shelf", "company": "Wombshine"}).insert()

	def test_opening_stock_cannot_go_into_work_in_progress(self):
		se = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": WIP,
							 "items": [{"item_code": "PKG-INNER-BOX-LID", "qty": 5, "basic_rate": 0.45, "t_warehouse": WIP}]})
		with self.assertRaisesRegex(frappe.ValidationError, "Work In Progress"):
			se.insert()

	def test_mix_cannot_go_into_finished_goods(self):
		se = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": FG,
							 "items": [{"item_code": "MIX-PERIOD", "qty": 100, "basic_rate": 0.1, "t_warehouse": FG}]})
		with self.assertRaisesRegex(frappe.ValidationError, "Stores"):
			se.insert()

	def test_boxes_cannot_go_into_stores(self):
		se = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": STORES,
							 "items": [{"item_code": "WS-PT-CM-06", "qty": 1, "basic_rate": 5, "t_warehouse": STORES}]})
		with self.assertRaisesRegex(frappe.ValidationError, "Finished Goods"):
			se.insert()

	def test_packaging_into_stores_is_fine(self):
		frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": STORES,
						"items": [{"item_code": "PKG-INNER-BOX-LID", "qty": 5, "basic_rate": 0.45, "t_warehouse": STORES}]}).insert()

	def test_administrator_is_exempt(self):
		self.as_admin()
		frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": WIP,
						"items": [{"item_code": "PKG-INNER-BOX-LID", "qty": 5, "basic_rate": 0.45, "t_warehouse": WIP}]}).insert()


class TestSettingsAndItems(OpsTestCase):
	def test_add_to_transit_cannot_be_ticked_on_material_transfer(self):
		t = frappe.get_doc("Stock Entry Type", "Material Transfer")
		t.add_to_transit = 1
		with self.assertRaisesRegex(frappe.ValidationError, "Transit"):
			t.save()

	def test_batch_item_cannot_have_serial_numbers(self):
		item = frappe.get_doc({"doctype": "Item", "item_code": "RM-TEST-POWDER", "item_name": "Test powder for serials",
							   "item_group": "Nutrient Powders", "stock_uom": "Gram", "has_batch_no": 1}).insert()
		item.has_serial_no = 1
		with self.assertRaisesRegex(frappe.ValidationError, "serial"):
			item.save()

	def test_new_item_with_a_similar_name_warns(self):
		frappe.get_doc({"doctype": "Item", "item_code": "MAGNESIUM", "item_name": "Magnesium glycinate",
						"item_group": "Nutrient Powders", "stock_uom": "Nos"}).insert()
		self.assertIn("RM-MAGNESIUM-GLYCINATE", self.messages())

	def test_new_item_with_a_new_name_is_quiet(self):
		frappe.get_doc({"doctype": "Item", "item_code": "PKG-RIBBON", "item_name": "Gift ribbon",
						"item_group": "Packaging", "stock_uom": "Nos"}).insert()
		self.assertNotIn("similar", self.messages().lower())


class TestExpiredStock(OpsTestCase):
	def test_expired_batch_cannot_be_delivered(self):
		batch = self.receive("WS-MCB-RC", 5, FG, rate=3, expiry=days(-1), posting_date=days(-100))
		dn = frappe.get_doc({"doctype": "Delivery Note", "customer": "Shopify Web Shop", "set_warehouse": FG,
							 "items": [{"item_code": "WS-MCB-RC", "qty": 1, "rate": 9, "warehouse": FG,
										"batch_no": batch, "use_serial_batch_fields": 1}]})
		with self.assertRaisesRegex(frappe.ValidationError, "expired|best-before"):
			dn.insert()
			dn.submit()
