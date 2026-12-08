"""A delivery arrived, We mixed powder, Order truffles and Truffles arrived."""

import frappe
from frappe.utils import add_days, getdate, nowdate

from wombshine_ops.api import make, receive, truffles
from wombshine_ops.tests.utils import FG, STORES, WIP, OpsTestCase, days

CHOC_WH = "Sara Samain - WS"


def purchase_order(supplier, item_code, qty, rate=0.1):
	frappe.set_user("Administrator")
	po = frappe.get_doc({"doctype": "Purchase Order", "supplier": supplier, "schedule_date": days(3), "company": "Wombshine",
						 "items": [{"item_code": item_code, "qty": qty, "rate": rate, "warehouse": STORES, "schedule_date": days(3)}]})
	po.insert()
	po.submit()
	frappe.set_user("raine@example.com")
	return po


class TestDeliveryArrived(OpsTestCase):
	def test_open_orders_list_pending_lines_with_a_best_before(self):
		po = purchase_order("Indigo Herbs", "RM-CRAMP-BARK", 200)
		orders = {o["name"]: o for o in receive.get_open_orders()}
		line = orders[po.name]["lines"][0]
		self.assertEqual(line["item_code"], "RM-CRAMP-BARK")
		self.assertEqual(line["pending"], 200)
		self.assertEqual(line["best_before"], str(add_days(nowdate(), 730)))  # shelf life, packs carry none

	def test_receive_part_with_a_changed_best_before(self):
		po = purchase_order("Indigo Herbs", "RM-CRAMP-BARK", 200)
		line = po.items[0].name
		before = self.qty("RM-CRAMP-BARK", STORES)
		out = receive.receive_delivery(purchase_order=po.name, lines=[{"po_detail": line, "qty": 100, "best_before": days(400)}])
		self.assertEqual(self.qty("RM-CRAMP-BARK", STORES) - before, 100)
		self.assertEqual(len(out["labels"]), 1)
		self.assertEqual(str(getdate(frappe.db.get_value("Batch", out["labels"][0]["batch"], "expiry_date"))), days(400))
		self.assertEqual(out["labels"][0]["best_before"], days(400))
		pr = out["documents"][0]
		self.assertEqual(pr["doctype"], "Purchase Receipt")
		self.assertEqual(frappe.db.get_value("Purchase Receipt", pr["name"], "docstatus"), 1)
		self.assertEqual(receive.get_open_orders()[0]["lines"][0]["pending"], 100)

	def test_nothing_ticked_is_refused(self):
		po = purchase_order("Indigo Herbs", "RM-CRAMP-BARK", 200)
		with self.assertRaisesRegex(frappe.ValidationError, "what came"):
			receive.receive_delivery(purchase_order=po.name, lines=[])


class TestMixing(OpsTestCase):
	def test_sheet_scales_the_recipe(self):
		sheet = make.get_mix_sheet("MIX-PERIOD", 200)
		rows = {r["item_code"]: r for r in sheet["rows"]}
		self.assertAlmostEqual(rows["RM-B-COMPLEX"]["grams"], 44.444, places=2)
		self.assertIn("in_stock", rows["RM-B-COMPLEX"])
		self.assertEqual(sheet["short"], [])

	def test_sheet_shows_shortfalls(self):
		sheet = make.get_mix_sheet("MIX-PERIOD", 1000)  # seed holds 10 g of Lady's Mantle
		self.assertIn("RM-LADYS-MANTLE", [s["item_code"] for s in sheet["short"]])

	def test_record_mix_goes_to_stores_with_a_batch(self):
		before_mix, before_b = self.qty("MIX-PERIOD", STORES), self.qty("RM-B-COMPLEX", STORES)
		out = make.record_mix(item_code="MIX-PERIOD", grams=200)
		self.assertAlmostEqual(self.qty("MIX-PERIOD", STORES) - before_mix, 200, places=2)
		self.assertAlmostEqual(before_b - self.qty("RM-B-COMPLEX", STORES), 44.444, places=2)
		self.assertEqual(self.qty("MIX-PERIOD", WIP), 0)
		self.assertEqual(self.qty("MIX-PERIOD", FG), 0)
		self.assertEqual(len(out["labels"]), 1)
		self.assertEqual(out["labels"][0]["item_code"], "MIX-PERIOD")

	def test_record_mix_with_less_made_than_planned(self):
		before = self.qty("MIX-PERIOD", STORES)
		make.record_mix(item_code="MIX-PERIOD", grams=200, grams_made=190)
		self.assertAlmostEqual(self.qty("MIX-PERIOD", STORES) - before, 190, places=2)

	def test_not_enough_powder_is_refused(self):
		with self.assertRaisesRegex(frappe.ValidationError, "Lady's Mantle"):
			make.record_mix(item_code="MIX-PERIOD", grams=1000)


class TestTruffles(OpsTestCase):
	def setUp(self):
		super().setUp()
		make.record_mix(item_code="MIX-PERIOD", grams=300)

	def test_plan_works_out_powder_to_post(self):
		plan = truffles.get_truffle_plan("TRF-COCOA-MOON", 100)
		self.assertEqual(plan["chocolatier"], "Sara Samain")
		self.assertEqual(plan["powder_needed"], 250)
		self.assertEqual(plan["powder_at_chocolatier"], 0)
		self.assertEqual(plan["powder_to_send"], 250)

	def test_order_sends_powder_and_records_the_order(self):
		out = truffles.order_truffles(truffle="TRF-COCOA-MOON", qty=100, wanted_by=days(14))
		self.assertEqual([d["doctype"] for d in out["documents"]], ["Purchase Order", "Subcontracting Order", "Stock Entry"])
		self.assertAlmostEqual(self.qty("MIX-PERIOD", CHOC_WH), 250, places=2)
		owed = {o["name"]: o for o in truffles.get_owed()}
		sco = out["documents"][1]["name"]
		self.assertEqual(owed[sco]["pending"], 100)

	def test_plan_counts_powder_already_there(self):
		truffles.order_truffles(truffle="TRF-COCOA-MOON", qty=40, wanted_by=days(14))   # sends 100 g
		frappe.set_user("Administrator")
		se = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Transfer",
							 "items": [{"item_code": "MIX-PERIOD", "qty": 50, "s_warehouse": STORES, "t_warehouse": CHOC_WH}]}).insert()
		se.submit()   # 50 g spare at Sara's
		frappe.set_user("raine@example.com")
		plan = truffles.get_truffle_plan("TRF-COCOA-MOON", 40)
		self.assertEqual(plan["powder_to_send"], 50)

	def test_truffles_arrived(self):
		out = truffles.order_truffles(truffle="TRF-COCOA-MOON", qty=100, wanted_by=days(14))
		sco = out["documents"][1]["name"]
		before = self.qty("TRF-COCOA-MOON", FG)
		got = truffles.truffles_arrived(subcontracting_order=sco, qty=60, note="Six broken")
		self.assertEqual(self.qty("TRF-COCOA-MOON", FG) - before, 60)
		self.assertAlmostEqual(self.qty("MIX-PERIOD", CHOC_WH), 100, places=2)  # 150 g used
		self.assertEqual(got["labels"][0]["best_before"], days(90))
		owed = {o["name"]: o for o in truffles.get_owed()}
		self.assertEqual(owed[sco]["pending"], 40)
