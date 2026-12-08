"""Local dev bench only: finish ERPNext's setup wizard as Wombshine, or add test users.
Run inside the backend container from the bench directory:
    env/bin/python apps/wombshine_ops/dev/setup_site.py [users]
"""
import os
import sys

import frappe

os.chdir("/home/frappe/frappe-bench/sites")
frappe.init(site="dev", sites_path=".")
frappe.connect()
assert frappe.local.site == "dev"
frappe.set_user("Administrator")

if "users" in sys.argv:
	# Raine keeps full permissions (decision 2, 2026-12-04): the test operator mirrors that.
	for email, first in [("raine@example.com", "Raine"), ("mark@example.com", "Mark")]:
		if not frappe.db.exists("User", email):
			u = frappe.get_doc({"doctype": "User", "email": email, "first_name": first, "send_welcome_email": 0,
								"user_type": "System User"}).insert()
		u = frappe.get_doc("User", email)
		u.add_roles("System Manager", "Stock Manager", "Stock User", "Purchase Manager", "Purchase User",
					"Manufacturing Manager", "Manufacturing User", "Sales Manager", "Sales User", "Item Manager",
					"Accounts User")
		from frappe.utils.password import update_password
		update_password(email, "dev-password-1")
	frappe.db.commit()
	print("users ready")
	sys.exit(0)

if frappe.db.get_single_value("System Settings", "setup_complete"):
	print("setup already complete")
	sys.exit(0)

from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

setup_complete({
	"language": "English", "country": "United Kingdom", "timezone": "Europe/London", "currency": "GBP",
	"full_name": "Mark Claydon", "email": "mark@example.com", "password": "dev-password-1",
	"company_name": "Wombshine", "company_abbr": "WS", "chart_of_accounts": "Standard",
	"fy_start_date": "2026-04-06", "fy_end_date": "2027-04-05", "setup_demo": 0,
})
frappe.db.commit()
print("setup complete")
