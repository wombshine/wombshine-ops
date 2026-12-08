"""What do we need? A read-only answer (release 1): from boxes and bars wanted, what to pack, which
truffles to order from whom, how much powder to mix, and what to buy. Nothing is created."""

import math
from collections import defaultdict

import frappe
from frappe.utils import flt

from wombshine_ops import jobs, model, stock
from wombshine_ops.api import make, pack, truffles


def _buy_line(code, need, have):
	short = need - have
	pack_size = flt(frappe.db.get_value("Item", code, "min_order_qty"))
	buy = math.ceil(short / pack_size) * pack_size if pack_size else math.ceil(short * 1000) / 1000
	return {"item_code": code, "item_name": jobs.item_name(code), "need": flt(need, 3), "have": flt(have, 3), "buy": flt(buy, 3),
			"uom": frappe.get_cached_value("Item", code, "stock_uom"), "supplier": stock.default_supplier(code)}


@frappe.whitelist()
def what_do_we_need(lines):
	fg, stall, stores_ = model.finished_goods(), model.market_stall(), model.stores()
	want = defaultdict(float)
	for l in jobs.parse(lines, []) or []:
		if flt(l.get("qty")) > 0:
			want[l["item_code"]] += flt(l["qty"])
	steps, buy = [], defaultdict(lambda: [0.0, 0.0])

	for code, qty in want.items():
		have = jobs.on_hand(code, fg) + jobs.on_hand(code, stall)
		short = max(0.0, qty - have)
		if not short:
			continue
		if code != model.BOX:
			steps.append({"kind": "buy_product", "item_code": code, "item_name": jobs.item_name(code), "qty": short,
						  "text": f"Get {jobs._fmt(short)} more {jobs.item_name(code)}"})
			continue
		boxes = math.ceil(short)
		steps.append({"kind": "pack", "item_code": code, "qty": boxes, "text": f"Pack {boxes} boxes"})

		# truffles
		types = truffles.get_truffle_options()
		need_t = boxes * model.TRUFFLES_PER_BOX
		in_stock_t = sum(t["in_stock"] for t in types)
		owed_t = sum(o["pending"] for o in truffles.get_owed())
		to_order = max(0, need_t - in_stock_t - owed_t)
		powder = defaultdict(float)
		if to_order and types:
			each = math.ceil(to_order / len(types))
			for t in types:
				p = truffles.get_truffle_plan(t["item_code"], each)
				steps.append({"kind": "order_truffles", "item_code": t["item_code"], "item_name": t["item_name"], "qty": each,
							  "chocolatier": p["chocolatier"], "text": f"Order {each} {t['item_name']} from {p['chocolatier']}"})
				for m in p["materials"]:
					powder[m["item_code"]] += m["to_send"]
		# powder to mix
		for mix_code, grams in powder.items():
			short_g = grams - jobs.on_hand(mix_code, stores_)
			if short_g > 0:
				to_mix = math.ceil(short_g / 10) * 10
				steps.append({"kind": "mix", "item_code": mix_code, "item_name": jobs.item_name(mix_code), "grams": to_mix,
							  "text": f"Mix {to_mix} g of {jobs.item_name(mix_code)}"})
				for r in make.get_mix_sheet(mix_code, to_mix)["rows"]:
					buy[r["item_code"]][0] += r["grams"]
		# box kit and cards (nominal recipe)
		_bom, kit = pack.box_kit()
		for kcode, per in kit:
			buy[kcode][0] += per * boxes
		for t in types:
			card = pack.truffle_card(t["item_code"])
			if card:
				buy[card][0] += boxes  # at most one card of each type per box

	items = []
	for code, (need, _x) in buy.items():
		have = jobs.on_hand(code, stores_)
		if need > have + 1e-9:
			items.append(_buy_line(code, need, have))
	if items:
		steps.append({"kind": "buy", "items": sorted(items, key=lambda i: (i["supplier"] or "", i["item_name"])),
					  "text": f"Buy {len(items)} things"})
	order = {"buy": 0, "buy_product": 1, "mix": 2, "order_truffles": 3, "pack": 4}
	steps.sort(key=lambda s: order[s["kind"]])
	return {"steps": steps, "want": [{"item_code": c, "qty": q} for c, q in want.items()]}
