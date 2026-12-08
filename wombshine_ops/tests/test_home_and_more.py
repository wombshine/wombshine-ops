"""Home (the Monday check), What do we need?, labels, item search and the daily drift check."""

import frappe
from frappe.utils import add_days, nowdate

from wombshine_ops import drift
from wombshine_ops.api import home, labels, pack, plan, search
from wombshine_ops.tests.test_make_and_receive import purchase_order
from wombshine_ops.tests.utils import FG, STORES, WIP, OpsTestCase, days

BOX = "WS-PT-CM-06"


class TestHome(OpsTestCase):
	def test_ready_to_sell_shows_boxes(self):
		pack.pack_boxes(groups=[{"boxes": 4, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		ready = {r["item_code"]: r for r in home.get_home()["ready"]}
		self.assertEqual(ready[BOX]["qty"], self.qty(BOX, FG))
		self.assertEqual(ready[BOX]["best_before"], days(90))

	def test_needs_attention_lists_drafts_and_wip(self):
		frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": STORES,
						"items": [{"item_code": "PKG-INNER-BOX-LID", "qty": 5, "basic_rate": 0.45, "t_warehouse": STORES}]}).insert()
		self.receive("PKG-INNER-BOX-LID", 3, WIP)  # as Administrator, like the opening-stock mistake
		h = home.get_home()
		self.assertEqual(len(h["attention"]["drafts"]), 1)
		self.assertEqual(h["attention"]["wip"][0]["item_code"], "PKG-INNER-BOX-LID")

	def test_use_first_and_expired(self):
		self.receive("TEA-NETTLE", 10, STORES, expiry=days(10), posting_date=days(-30))
		self.receive("TEA-RASPBERRY", 4, STORES, expiry=days(-2), posting_date=days(-40))
		h = home.get_home()
		soon = {r["item_code"] for r in h["use_first"]}
		gone = {r["item_code"] for r in h["expired"]}
		self.assertIn("TEA-NETTLE", soon)
		self.assertIn("TEA-RASPBERRY", gone)

	def test_on_the_way_and_late(self):
		po = purchase_order("Indigo Herbs", "RM-CRAMP-BARK", 100)
		frappe.db.set_value("Purchase Order", po.name, "schedule_date", days(-3))
		way = {o["name"]: o for o in home.get_home()["on_the_way"]}
		self.assertTrue(way[po.name]["late"])

	def test_links_for_the_desk(self):
		h = home.get_home()
		self.assertEqual(h["links"]["desk"], "/desk")


class TestWhatDoWeNeed(OpsTestCase):
	def test_nothing_needed_when_in_stock(self):
		pack.pack_boxes(groups=[{"boxes": 4, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		out = plan.what_do_we_need(lines=[{"item_code": BOX, "qty": 2}])
		self.assertEqual(out["steps"], [])

	def test_fifty_boxes(self):
		out = plan.what_do_we_need(lines=[{"item_code": BOX, "qty": 50}])
		kinds = [s["kind"] for s in out["steps"]]
		self.assertIn("order_truffles", kinds)
		self.assertIn("mix", kinds)
		self.assertIn("buy", kinds)
		self.assertIn("pack", kinds)
		buy = [s for s in out["steps"] if s["kind"] == "buy"][0]
		self.assertIn("RM-LADYS-MANTLE", [i["item_code"] for i in buy["items"]])
		truffles = sum(s["qty"] for s in out["steps"] if s["kind"] == "order_truffles")
		# 300 truffles for 50 boxes, less 150 Rosemary Tide in stock
		self.assertEqual(truffles, 150)


class TestLabels(OpsTestCase):
	def test_label_for_a_batch(self):
		out = pack.pack_boxes(groups=[{"boxes": 1, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		batch = out["labels"][0]["batch"]
		got = labels.get_labels(batches=[batch])
		self.assertEqual(got[0]["item_name"], "Period Care Package")
		self.assertEqual(got[0]["best_before"], days(90))
		self.assertIn("<svg", got[0]["qr"])


class TestSearch(OpsTestCase):
	def test_everyday_names(self):
		self.assertEqual(search.search_items("period box")[0]["item_code"], BOX)
		self.assertEqual(search.search_items("bar")[0]["item_code"], "WS-MCB-RC")
		codes = [r["item_code"] for r in search.search_items("magnesium")]
		self.assertIn("RM-MAGNESIUM-GLYCINATE", codes)
		self.assertIn("RM-MAGNESIUM-CITRATE", codes)


class TestDrift(OpsTestCase):
	def test_clean_model_has_no_setting_problems(self):
		kinds = {p["kind"] for p in drift.find_problems()}
		self.assertNotIn("add_to_transit", kinds)
		self.assertNotIn("serial_on_batch", kinds)

	def test_spots_add_to_transit_and_wip(self):
		frappe.db.set_value("Stock Entry Type", "Material Transfer", "add_to_transit", 1)
		self.receive("PKG-INNER-BOX-LID", 3, WIP)
		kinds = {p["kind"] for p in drift.find_problems()}
		self.assertIn("add_to_transit", kinds)
		self.assertIn("stock_in_wip", kinds)

	def test_old_drafts(self):
		se = frappe.get_doc({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "to_warehouse": STORES,
							 "items": [{"item_code": "PKG-INNER-BOX-LID", "qty": 5, "basic_rate": 0.45, "t_warehouse": STORES}]}).insert()
		frappe.db.set_value("Stock Entry", se.name, "creation", add_days(nowdate(), -2), update_modified=False)
		kinds = {p["kind"] for p in drift.find_problems()}
		self.assertIn("old_draft", kinds)

	def test_daily_check_emails_mark(self):
		frappe.db.set_value("Stock Entry Type", "Material Transfer", "add_to_transit", 1)
		sent = drift.daily_check()
		self.assertTrue(sent)
