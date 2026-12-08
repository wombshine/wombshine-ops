"""The /ops page, the label page and the ways to switch between the ops app and ERPNext."""

import json

import frappe

from wombshine_ops import install
from wombshine_ops.api import labels, pack, recent
from wombshine_ops.tests.utils import OpsTestCase


class TestOpsPage(OpsTestCase):
	def test_boot_for_signed_in_person(self):
		from wombshine_ops.www import ops

		ctx = frappe._dict()
		ops.get_context(ctx)
		self.assertTrue(ctx.csrf_token)
		boot = json.loads(ctx.boot_json)
		self.assertEqual(boot["user"]["name"], "raine@example.com")
		self.assertEqual(boot["user"]["first_name"], "Raine")
		self.assertEqual(boot["links"]["desk"], "/desk")
		self.assertNotIn("</script", ctx.boot_json)

	def test_guest_is_sent_to_sign_in(self):
		from wombshine_ops.www import ops

		frappe.set_user("Guest")
		with self.assertRaises(frappe.Redirect):
			ops.get_context(frappe._dict())
		self.assertIn("/login?redirect-to=", frappe.local.flags.redirect_location)

	def test_app_permission(self):
		from wombshine_ops.www import ops

		self.assertTrue(ops.has_app_permission())
		frappe.set_user("Guest")
		self.assertFalse(ops.has_app_permission())

	def test_routes_and_apps_screen(self):
		hooks = frappe.get_hooks(app_name="wombshine_ops")
		self.assertIn({"from_route": "/ops/<path:app_path>", "to_route": "ops"}, hooks["website_route_rules"])
		self.assertEqual(hooks["add_to_apps_screen"][0]["route"], "/ops")


class TestSwitching(OpsTestCase):
	def test_user_menu_has_the_ops_app(self):
		install.add_navbar_item()
		install.add_navbar_item()  # idempotent
		items = [i for i in frappe.get_single("Navbar Settings").settings_dropdown if i.route == "/ops"]
		self.assertEqual(len(items), 1)

	def test_job_for_a_document(self):
		out = pack.pack_boxes(groups=[{"boxes": 1, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		d = out["documents"][0]
		self.assertEqual(recent.job_for(d["doctype"], d["name"])["job"], out["job"])
		self.assertIsNone(recent.job_for("Stock Entry", "nope"))


class TestLabelPage(OpsTestCase):
	def test_batches_in_stock(self):
		out = pack.pack_boxes(groups=[{"boxes": 1, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		batches = {b["batch"] for b in labels.get_batches_in_stock()}
		self.assertIn(out["labels"][0]["batch"], batches)

	def test_label_page_context(self):
		from wombshine_ops.www import ops_labels

		out = pack.pack_boxes(groups=[{"boxes": 1, "truffles": {"TRF-ROSEMARY-TIDE": 6}}])
		frappe.form_dict.update({"batches": out["labels"][0]["batch"], "copies": "3"})
		ctx = frappe._dict()
		ops_labels.get_context(ctx)
		self.assertEqual(len(ctx.labels), 3)
		self.assertEqual(ctx.labels[0]["item_name"], "Period Care Package")
