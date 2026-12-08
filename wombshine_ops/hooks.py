app_name = "wombshine_ops"
app_title = "Wombshine Ops"
app_publisher = "Wombshine"
app_description = "A simple operations app for Wombshine on top of ERPNext"
app_email = "hello@wombshine.com"
app_license = "mit"
required_apps = ["erpnext"]

doc_events = {
	"Warehouse": {"validate": "wombshine_ops.guardrails.warehouse_validate"},
	"Stock Entry Type": {"validate": "wombshine_ops.guardrails.stock_entry_type_validate"},
	"Item": {
		"validate": "wombshine_ops.guardrails.item_validate",
		"before_insert": "wombshine_ops.guardrails.item_before_insert",
	},
	"Stock Entry": {"validate": "wombshine_ops.guardrails.stock_entry_validate"},
	"Purchase Receipt": {"validate": "wombshine_ops.guardrails.purchase_receipt_validate"},
	"Subcontracting Receipt": {"validate": "wombshine_ops.guardrails.subcontracting_receipt_validate"},
	"Stock Reconciliation": {"validate": "wombshine_ops.guardrails.stock_reconciliation_validate"},
	"Delivery Note": {"on_submit": "wombshine_ops.guardrails.delivery_note_on_submit"},
}

scheduler_events = {"daily": ["wombshine_ops.drift.daily_check"]}

# The ops app lives at /ops (a single-page app; every /ops/... path serves the same page).
website_route_rules = [{"from_route": "/ops/<path:app_path>", "to_route": "ops"}]

# Shown on /apps and in ERPNext's app switcher, so moving between ERPNext and the ops app is one click.
add_to_apps_screen = [
	{
		"name": "wombshine_ops",
		"logo": "/assets/wombshine_ops/logo.svg",
		"title": "Operations",
		"route": "/ops",
		"has_permission": "wombshine_ops.www.ops.has_app_permission",
	}
]

app_include_js = ["/assets/wombshine_ops/js/open_in_ops.js"]

after_install = "wombshine_ops.install.after_install"
after_migrate = "wombshine_ops.install.after_migrate"
