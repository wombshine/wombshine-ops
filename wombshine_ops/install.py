"""Install and migrate hooks: make the ops app easy to reach from ERPNext."""

import frappe

LABEL = "Operations app"


def add_navbar_item():
	"""An 'Operations app' entry in ERPNext's user menu (top right), for everyone."""
	settings = frappe.get_single("Navbar Settings")
	if any(i.route == "/ops" for i in settings.settings_dropdown):
		return
	settings.append("settings_dropdown", {"item_label": LABEL, "item_type": "Route", "route": "/ops", "is_standard": 0, "hidden": 0})
	settings.save(ignore_permissions=True)


def after_install():
	add_navbar_item()


def after_migrate():
	add_navbar_item()
