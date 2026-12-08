"""Find items by everyday names, so nobody needs the codes (incident 1: couldn't find the box)."""

import frappe

SYNONYMS = {
	"WS-PT-CM-06": ["period box", "period care package", "care package", "box", "period pack"],
	"WS-MCB-RC": ["bar", "menopause bar", "balance bar"],
	"PKG-POSTAL-BOX": ["postal box", "posting box", "cardboard box", "parcel box"],
	"MIX-PERIOD": ["period powder", "period mix"],
	"MIX-MENOPAUSE": ["menopause powder", "menopause mix"],
}


@frappe.whitelist()
def search_items(text, group=None, limit=10):
	from rapidfuzz import fuzz

	text = (text or "").strip().lower()
	if not text:
		return []
	filters = {"disabled": 0}
	if group:
		filters["item_group"] = group
	scored = []
	for it in frappe.get_all("Item", filters=filters, fields=["item_code", "item_name", "item_group", "stock_uom"]):
		names = [it.item_name.lower(), it.item_code.lower()] + SYNONYMS.get(it.item_code, [])
		best = 0
		for n in names:
			if n == text:
				best = max(best, 200)
			elif n.startswith(text) or text in n.split():
				best = max(best, 150)
			best = max(best, fuzz.partial_ratio(text, n) if len(text) >= 3 else 0, fuzz.token_set_ratio(text, n))
		if best >= 70:
			scored.append((best, it))
	scored.sort(key=lambda s: (-s[0], s[1].item_name))
	return [dict(it, score=s) for s, it in scored[: int(limit)]]
