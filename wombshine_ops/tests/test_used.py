"""What we used: After posting, Off to a market / After a market, Count or throw away; and Recent and undo."""

import frappe

from wombshine_ops.api import pack, recent, used
from wombshine_ops.tests.utils import FG, MARKET, STORES, OpsTestCase, days

BOX, BAR, POSTAL = "WS-PT-CM-06", "WS-MCB-RC", "PKG-POSTAL-BOX"


class UsedCase(OpsTestCase):
	def setUp(self):
		super().setUp()
		pack.pack_boxes(groups=[{"boxes": 10, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		self.receive(BAR, 20, FG, rate=3)
		self.receive(POSTAL, 50, STORES, rate=0.6)


class TestAfterPosting(UsedCase):
	def test_boxes_and_bars_leave_with_one_postal_box_per_parcel(self):
		b, bar, postal = self.qty(BOX, FG), self.qty(BAR, FG), self.qty(POSTAL, STORES)
		out = used.after_posting(lines=[{"item_code": BOX, "qty": 3}, {"item_code": BAR, "qty": 2}], parcels=4, reference="#1041 #1042")
		self.assertEqual(b - self.qty(BOX, FG), 3)
		self.assertEqual(bar - self.qty(BAR, FG), 2)
		self.assertEqual(postal - self.qty(POSTAL, STORES), 4)
		kinds = [d["doctype"] for d in out["documents"]]
		self.assertEqual(kinds, ["Delivery Note", "Stock Entry"])
		dn = frappe.get_doc("Delivery Note", out["documents"][0]["name"])
		self.assertEqual(dn.customer, "Shopify Web Shop")
		self.assertIn("#1041", dn.po_no or "")

	def test_parcels_default_to_boxes(self):
		postal = self.qty(POSTAL, STORES)
		used.after_posting(lines=[{"item_code": BOX, "qty": 2}])
		self.assertEqual(postal - self.qty(POSTAL, STORES), 2)

	def test_too_many_is_refused(self):
		with self.assertRaisesRegex(frappe.ValidationError, "Not enough"):
			used.after_posting(lines=[{"item_code": BOX, "qty": 50}])


class TestMarkets(UsedCase):
	def test_same_day_market_without_taking_stock_out(self):
		b = self.qty(BOX, FG)
		out = used.after_market(market="Brighton Open Market", lines=[{"item_code": BOX, "sold": 3, "given_away": 1, "spoiled": 0}])
		self.assertEqual(b - self.qty(BOX, FG), 4)
		dn = frappe.get_doc("Delivery Note", out["documents"][0]["name"])
		self.assertEqual(dn.customer, "Market Sales")
		self.assertIn("Brighton Open Market", dn.instructions)

	def test_festival_stock_away_overnight_then_brought_back(self):
		used.off_to_market(market="Wilderness Festival", lines=[{"item_code": BOX, "qty": 6}, {"item_code": BAR, "qty": 10}])
		self.assertEqual(self.qty(BOX, MARKET), 6)
		state = used.get_market_stock()
		self.assertEqual({r["item_code"]: r["qty"] for r in state["items"]}[BOX], 6)
		# day one: still away
		used.after_market(market="Wilderness Festival", lines=[{"item_code": BOX, "sold": 2}], still_away=1)
		self.assertEqual(self.qty(BOX, MARKET), 4)
		# day two: the rest comes home
		fg = self.qty(BOX, FG)
		used.after_market(market="Wilderness Festival", lines=[{"item_code": BOX, "sold": 1, "spoiled": 1}, {"item_code": BAR, "sold": 4}])
		self.assertEqual(self.qty(BOX, MARKET), 0)
		self.assertEqual(self.qty(BAR, MARKET), 0)
		self.assertEqual(self.qty(BOX, FG) - fg, 2)

	def test_selling_more_than_was_taken_is_refused(self):
		used.off_to_market(market="Lewes", lines=[{"item_code": BOX, "qty": 2}])
		with self.assertRaisesRegex(frappe.ValidationError, "Not enough"):
			used.after_market(market="Lewes", lines=[{"item_code": BOX, "sold": 3}])


class TestCountAndThrowAway(UsedCase):
	def test_count_sheet_lists_batches(self):
		sheet = used.get_count_sheet(warehouse=FG)
		rows = [r for r in sheet["rows"] if r["item_code"] == BOX]
		self.assertEqual(sum(r["expected"] for r in rows), self.qty(BOX, FG))
		self.assertTrue(rows[0]["batch"])

	def test_count_books_the_difference(self):
		row = [r for r in used.get_count_sheet(warehouse=FG)["rows"] if r["item_code"] == BAR][0]
		out = used.record_count(warehouse=FG, lines=[{"item_code": BAR, "batch": row["batch"], "counted": row["expected"] - 2}])
		self.assertEqual(self.qty(BAR, FG), 18)
		self.assertEqual(out["documents"][0]["doctype"], "Stock Reconciliation")

	def test_count_with_no_differences_makes_nothing(self):
		row = [r for r in used.get_count_sheet(warehouse=FG)["rows"] if r["item_code"] == BAR][0]
		out = used.record_count(warehouse=FG, lines=[{"item_code": BAR, "batch": row["batch"], "counted": row["expected"]}])
		self.assertEqual(out["documents"], [])

	def test_throw_away(self):
		before = self.qty("TEA-NETTLE", STORES)
		used.throw_away(item_code="TEA-NETTLE", qty=3, warehouse=STORES, reason="Damp")
		self.assertEqual(before - self.qty("TEA-NETTLE", STORES), 3)


class TestRecentAndUndo(UsedCase):
	def test_recent_shows_my_jobs(self):
		jobs_ = recent.get_recent()
		self.assertEqual(jobs_[0]["job_type"], "We packed boxes")
		self.assertTrue(jobs_[0]["can_undo"])

	def test_undo_reverses_the_whole_job(self):
		b = self.qty(BOX, FG)
		out = used.after_posting(lines=[{"item_code": BOX, "qty": 2}])
		recent.undo(job=out["job"])
		self.assertEqual(self.qty(BOX, FG), b)
		self.assertEqual(frappe.db.get_value("Ops Job", out["job"], "status"), "Undone")
		for d in out["documents"]:
			self.assertEqual(frappe.db.get_value(d["doctype"], d["name"], "docstatus"), 2)

	def test_cannot_undo_someone_elses_job(self):
		out = used.after_posting(lines=[{"item_code": BOX, "qty": 1}])
		frappe.set_user("mark@example.com")
		with self.assertRaisesRegex(frappe.ValidationError, "own"):
			recent.undo(job=out["job"])

	def test_cannot_undo_twice(self):
		out = used.after_posting(lines=[{"item_code": BOX, "qty": 1}])
		recent.undo(job=out["job"])
		with self.assertRaisesRegex(frappe.ValidationError, "already"):
			recent.undo(job=out["job"])
