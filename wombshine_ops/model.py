"""Wombshine's stock model, as the ops app and the guardrails see it.

Kept in one place so the screens, the endpoints and the server-side checks agree on where things live.
The names match infrastructure/docs/erpnext/Operations Plan.md and setup_wombshine.py.
"""

from urllib.parse import quote

import frappe

COMPANY = "Wombshine"

# Item groups and their home warehouse.
STORES_GROUPS = {"Nutrient Powders", "Cacao", "Mixed Powders", "Cards", "Packaging", "Tea"}
FINISHED_GROUPS = {"Truffles", "Finished Products"}
SELLABLE_GROUP = "Finished Products"

BOX = "WS-PT-CM-06"
TRUFFLES_PER_BOX = 6
MAX_TRUFFLE_TYPES = 3
POSTAL_BOX = "PKG-POSTAL-BOX"
POWDER_PER_TRUFFLE = 2.5  # grams of mix per truffle (truffle BOMs)

WEB_SHOP_CUSTOMER = "Shopify Web Shop"
MARKET_CUSTOMER = "Market Sales"
CHOCOLATIER_GROUP = "Chocolatiers"


def abbr():
	return frappe.get_cached_value("Company", COMPANY, "abbr") or "WS"


def wh(name):
	return f"{name} - {abbr()}"


def stores():
	return wh("Stores")


def finished_goods():
	return wh("Finished Goods")


def wip():
	return wh("Work In Progress")


def market_stall():
	return wh("Market Stall")


def chocolatier_warehouses():
	"""Each chocolatier holds our powder in a warehouse named after them."""
	names = frappe.get_all("Supplier", filters={"supplier_group": CHOCOLATIER_GROUP}, pluck="name")
	return {wh(n) for n in names if frappe.db.exists("Warehouse", wh(n))}


def home_warehouses(item_group):
	"""Where an item of this group may be put (outside a running work order). None = no rule."""
	if item_group in STORES_GROUPS:
		allowed = {stores()}
		if item_group == "Mixed Powders":
			allowed |= chocolatier_warehouses()  # powder posted to the chocolatiers
		return allowed
	if item_group in FINISHED_GROUPS:
		return {finished_goods(), market_stall()}
	return None


def place_name(warehouse):
	"""'Stores - WS' -> 'Stores'."""
	suffix = f" - {abbr()}"
	return warehouse[: -len(suffix)] if warehouse and warehouse.endswith(suffix) else warehouse


def desk_url(doctype, name=None):
	slug = doctype.lower().replace(" ", "-")
	return f"/desk/{slug}/{quote(str(name), safe='')}" if name else f"/desk/{slug}"
