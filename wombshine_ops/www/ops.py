"""The ops app page (/ops and /ops/...). Same site and session as ERPNext, so no second sign-in."""

import json
from urllib.parse import quote

import frappe

no_cache = 1


def has_app_permission():
	"""Shown on /apps and in ERPNext's app switcher for people who can work with stock."""
	if frappe.session.user == "Guest":
		return False
	roles = set(frappe.get_roles())
	return bool(roles & {"System Manager", "Stock User", "Stock Manager", "Manufacturing User", "Purchase User"})


def get_boot():
	user = frappe.session.user
	first, full = frappe.db.get_value("User", user, ["first_name", "full_name"]) or ("", "")
	return {
		"user": {"name": user, "first_name": first, "full_name": full},
		"links": {"desk": "/desk", "handbook": "/handbook", "apps": "/apps", "logout": "/?cmd=web_logout"},
		"site": frappe.local.site,
	}


def get_context(context):
	if frappe.session.user == "Guest":
		path = frappe.request.path if getattr(frappe.local, "request", None) else "/ops"
		frappe.local.flags.redirect_location = "/login?redirect-to=" + quote(path)
		raise frappe.Redirect
	context.no_cache = 1
	context.csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()  # a GET is not committed, and the new CSRF token must outlive it
	context.boot_json = json.dumps(get_boot()).replace("</", "<\\/")
	return context
