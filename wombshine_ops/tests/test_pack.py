"""We packed boxes: one to three truffle types per box of six, one Truffle Card per type (Mark, 2026-12-08)."""

import frappe

from wombshine_ops.api import pack
from wombshine_ops.tests.utils import FG, STORES, WIP, OpsTestCase

CM, RT = "TRF-COCOA-MOON", "TRF-ROSEMARY-TIDE"
CARD_CM, CARD_RT = "CARD-TRUFFLE-COCOA-MOON", "CARD-TRUFFLE-ROSEMARY-TIDE"


class TestPackBoxes(OpsTestCase):
	def setUp(self):
		super().setUp()
		self.receive(CM, 30, FG)  # seed only has Rosemary Tide truffles

	def snapshot(self, *items):
		return {i: self.qty(i, FG if i.startswith(("TRF", "WS-")) else STORES) for i in items}

	def test_two_types_three_and_three(self):
		before = self.snapshot("WS-PT-CM-06", CM, RT, CARD_CM, CARD_RT, "PKG-CHOCOLATE-HOLDER", "TEA-NETTLE")
		out = pack.pack_boxes(groups=[{"boxes": 2, "truffles": {CM: 3, RT: 3}}])
		after = self.snapshot("WS-PT-CM-06", CM, RT, CARD_CM, CARD_RT, "PKG-CHOCOLATE-HOLDER", "TEA-NETTLE")
		self.assertEqual(after["WS-PT-CM-06"] - before["WS-PT-CM-06"], 2)
		self.assertEqual(before[CM] - after[CM], 6)
		self.assertEqual(before[RT] - after[RT], 6)
		self.assertEqual(before[CARD_CM] - after[CARD_CM], 2)
		self.assertEqual(before[CARD_RT] - after[CARD_RT], 2)
		self.assertEqual(before["PKG-CHOCOLATE-HOLDER"] - after["PKG-CHOCOLATE-HOLDER"], 12)
		self.assertEqual(before["TEA-NETTLE"] - after["TEA-NETTLE"], 2)
		self.assertEqual(self.qty(CM, WIP), 0)
		self.assertEqual(len(out["labels"]), 1)
		self.assertTrue(frappe.db.exists("Batch", out["labels"][0]["batch"]))
		self.assertTrue(out["job"])
		self.assertEqual(out["documents"][0]["doctype"], "Stock Entry")
		self.assertEqual(frappe.db.get_value("Stock Entry", out["documents"][0]["name"], "docstatus"), 1)

	def test_one_type_uses_one_card(self):
		before = self.snapshot(RT, CARD_CM, CARD_RT)
		pack.pack_boxes(groups=[{"boxes": 3, "truffles": {RT: 6}}])
		after = self.snapshot(RT, CARD_CM, CARD_RT)
		self.assertEqual(before[RT] - after[RT], 18)
		self.assertEqual(before[CARD_RT] - after[CARD_RT], 3)
		self.assertEqual(before[CARD_CM], after[CARD_CM])

	def test_mixed_groups_in_one_go(self):
		before = self.snapshot("WS-PT-CM-06", CM, RT, CARD_CM, CARD_RT)
		pack.pack_boxes(groups=[{"boxes": 1, "truffles": {CM: 3, RT: 3}}, {"boxes": 2, "truffles": {CM: 6}}])
		after = self.snapshot("WS-PT-CM-06", CM, RT, CARD_CM, CARD_RT)
		self.assertEqual(after["WS-PT-CM-06"] - before["WS-PT-CM-06"], 3)
		self.assertEqual(before[CM] - after[CM], 15)
		self.assertEqual(before[CARD_CM] - after[CARD_CM], 3)
		self.assertEqual(before[CARD_RT] - after[CARD_RT], 1)

	def test_a_box_must_hold_six(self):
		with self.assertRaisesRegex(frappe.ValidationError, "six"):
			pack.pack_boxes(groups=[{"boxes": 1, "truffles": {CM: 3, RT: 2}}])

	def test_no_more_than_three_types(self):
		with self.assertRaisesRegex(frappe.ValidationError, "three"):
			pack.pack_boxes(groups=[{"boxes": 1, "truffles": {CM: 2, RT: 2, "TRF-X": 1, "TRF-Y": 1}}])

	def test_only_truffles(self):
		with self.assertRaisesRegex(frappe.ValidationError, "truffle"):
			pack.pack_boxes(groups=[{"boxes": 1, "truffles": {"TEA-NETTLE": 6}}])

	def test_not_enough_truffles_says_so_before_anything_is_made(self):
		count = frappe.db.count("Stock Entry")
		with self.assertRaisesRegex(frappe.ValidationError, "Cocoa Moon"):
			pack.pack_boxes(groups=[{"boxes": 20, "truffles": {CM: 6}}])
		self.assertEqual(frappe.db.count("Stock Entry"), count)

	def test_options_list_truffles_with_stock(self):
		opts = pack.get_packing_options()
		codes = {t["item_code"]: t for t in opts["truffles"]}
		self.assertEqual(codes[CM]["in_stock"], 30)
		self.assertEqual(codes[CM]["card"], CARD_CM)
		self.assertEqual(opts["per_box"], 6)
