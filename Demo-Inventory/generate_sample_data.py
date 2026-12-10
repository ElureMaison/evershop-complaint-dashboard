#!/usr/bin/env python3
"""
generate_sample_data.py -> data.js

Invented data for the 3PL Inventory Planner demo. The brand (Brightwater Home
Co.), its products, its suppliers and every figure are fictional. Nothing comes
from a real business. The seed is fixed, so re-running this reproduces the
published demo.

Dates are written as day offsets from "today" (0 = today, -1 = yesterday), so
the page always opens with recent sales, live POs and payments that are due
this week, whatever day it is opened.

The workflow it models: a product master (supplier, MOQ, unit cost, payment
terms, production days), stock held at a 3PL warehouse and at Amazon FBA,
daily Shopify + Amazon unit sales, a sales-velocity forecast that flags what
to reorder and how much, purchase orders with an expected arrival from
production + shipping time, and the supplier payments those POs create.
"""
import json
import os
import random

SEED = 20261211
rng = random.Random(SEED)

SUPPLIERS = [
    "Lantern Bay Manufacturing",
    "Silverleaf Textiles",
    "Orchid Point Ceramics",
    "Redwood Crest Housewares",
    "Northgate Glassworks",
]
TERMS = ["Net 30", "50% Advance / 50% Balance", "100% Advance"]

# name, supplier index, unit cost, avg daily units, days of stock on hand
PRODUCTS = [
    ("Bamboo Cutting Board Set (3 pc)",   3,  6.80, 70, 27),
    ("Linen Table Runner, Sand",          1,  4.10, 14, 75),
    ("Stoneware Mug Set (4)",             2,  9.40, 40, 47),
    ("Glass Meal-Prep Containers (10)",   4, 11.20, 48, 62),
    ("Waffle Weave Bath Towel, Ivory",    1,  5.60, 55, 24),
    ("Ceramic Planter, Medium",           2,  7.25,  9, 150),
    ("Stainless Utensil Holder",          3,  3.90, 12, 70),
    ("Cotton Throw Blanket, Moss",        1, 12.50,  6, 170),
    ("Borosilicate Pour-Over Carafe",     4,  8.75, 18, 34),
    ("Acacia Serving Tray",               0,  9.10,  8, 80),
    ("Silicone Baking Mat (2)",           0,  2.95, 85, 55),
    ("Enamel Dutch Oven, 5 qt",           2, 24.60,  5, 60),
    ("Woven Storage Basket, Large",       0,  6.40, 22, 20),
    ("Insulated Water Bottle, 24 oz",     4,  5.15, 95, 36),
]
METHODS = [  # name, lead min, lead max, notes
    ("Air",       15, 20, "Door to warehouse, for urgent restocks"),
    ("Fast Boat", 10, 15, "Express ocean, limited space"),
    ("Sea",       30, 60, "Standard ocean freight, cheapest per unit"),
    ("Sea Express Line", 20, 45, "Scheduled ocean line, fixed sailings"),
    ("Courier",    3,  7, "Samples and small top-ups only"),
]
MARKETS = [("United States", 0.78), ("Canada", 0.14), ("United Kingdom", 0.08)]
SALES_DAYS = 45


def pick_market():
    r, acc = rng.random(), 0
    for m, w in MARKETS:
        acc += w
        if r <= acc:
            return m
    return MARKETS[0][0]


products, inventory, sales, pos, paid, returns, ops = [], [], [], [], [], [], []
RETURN_REASONS = [("Damaged in transit", 18), ("Wrong item shipped", 16), ("Defective", 10),
                  ("Not as described", 9), ("No longer needed", 8), ("Arrived late", 6)]
RETURN_REASONS_FRAGILE = [("Damaged in transit", 46), ("Wrong item shipped", 10), ("Defective", 12),
                          ("Not as described", 6), ("No longer needed", 5), ("Arrived late", 5)]
DELAY_CAUSES = [("Port congestion", 34), ("Supplier production overrun", 26), ("Customs hold", 14),
                ("Missing shipping documents", 12), ("Vessel rollover", 9), ("Carrier capacity", 5)]

for i, (name, sup, cost, daily, cover) in enumerate(PRODUCTS, 1):
    sku = f"BW-{i:03d}"
    lt_min = rng.choice([20, 25, 30])
    moq = rng.choice([300, 500, 500, 800, 1000])
    products.append({
        "sku": sku, "name": name, "supplier": SUPPLIERS[sup],
        "ltMin": lt_min, "ltMax": lt_min + rng.choice([10, 15, 20]),
        "moq": moq, "cost": cost, "terms": TERMS[(i + sup) % 3],
        "prodDays": rng.choice([18, 21, 25, 30, 35]),
        "safetyDays": rng.choice([7, 10, 14]), "bufferDays": rng.choice([5, 7, 10]),
        "price": round(cost * rng.uniform(2.6, 3.6)) - 0.01,
        "perPallet": rng.choice([120, 160, 200, 240, 320, 400]),
    })
    on_hand = int(daily * cover)
    fba = int(on_hand * rng.uniform(0.35, 0.6))
    inventory.append({
        "sku": sku, "tpl": on_hand - fba, "fba": fba,
        "updated": -rng.randint(0, 3), "notes": "",
    })
    # daily sales: one row per SKU per day, Shopify + Amazon units
    for d in range(-SALES_DAYS, 0):
        weekday_lift = 1.18 if (d % 7) in (0, 6) else 1.0
        units = max(0, round(rng.gauss(daily * weekday_lift, daily * 0.22)))
        shop = round(units * rng.uniform(0.35, 0.55))
        amz = units - shop
        rate = 0.05 if sku in ("BW-003", "BW-009") else 0.025
        ret = sum(1 for _ in range(units) if rng.random() < rate)
        for _ in range(ret):
            reasons = RETURN_REASONS_FRAGILE if sku in ("BW-003", "BW-009", "BW-012") else RETURN_REASONS
            returns.append({"d": d, "sku": sku, "channel": "Amazon" if rng.random() < 0.6 else "Shopify",
                            "reason": rng.choices([r for r, _ in reasons], weights=[w for _, w in reasons])[0]})
        sales.append({"d": d, "market": pick_market(), "sku": sku,
                      "shop": shop, "amz": amz, "ret": ret, "notes": ""})

inventory[4]["notes"] = "FBA inbound shipment checked in short by 40 units, case open"
inventory[12]["notes"] = "Cycle count done at 3PL"
inventory[7]["notes"] = "Slow mover, hold reorders"
sales[-1]["notes"] = "Prime Day style promo on Amazon"
sales.sort(key=lambda r: (r["d"], r["sku"]))

# Purchase orders across the last ~4 months. Older ones have arrived.
po_no = 1040
for k in range(22):
    p = rng.choice(products)
    order_d = -rng.randint(2, 125)
    m = rng.choices(METHODS, weights=[3, 2, 4, 3, 1])[0]
    qty = p["moq"] + rng.choice([0, 0, 100, 200, 500])
    arrival = order_d + p["prodDays"] + m[2]
    pos.append({
        "po": f"PO-{po_no}", "sku": p["sku"], "qty": qty, "orderD": order_d,
        "method": m[0], "freight": "FTL" if qty >= 800 else "LTL",
        "received": arrival < -3 and rng.random() < 0.92,
    })
    po_no += 1
for p in pos:
    m = next(x for x in METHODS if x[0] == p["method"])
    late_p = {"Sea": 0.65, "Sea Express Line": 0.45, "Fast Boat": 0.3, "Air": 0.15, "Courier": 0.1}[m[0]]
    if rng.random() < late_p:
        p["delay"] = rng.randint(2, 6) if m[0] in ("Air", "Courier") else rng.randint(3, 16)
        p["cause"] = rng.choices([c for c, _ in DELAY_CAUSES], weights=[w for _, w in DELAY_CAUSES])[0]
        if m[0] in ("Air", "Courier") and p["cause"] in ("Port congestion", "Vessel rollover"):
            p["cause"] = "Carrier capacity"
    else:
        p["delay"] = 0
pos.sort(key=lambda x: x["orderD"])
for n, p in enumerate(pos):
    p["po"] = f"PO-{1040 + n}"

# 3PL warehouse daily operations: orders received, shipped within SLA, mispicks, damages.
for d in range(-SALES_DAYS, 0):
    orders = sum(r["shop"] for r in sales if r["d"] == d)
    late = rng.randint(0, max(1, orders // 30)) + (rng.randint(4, 12) if d in (-23, -22, -9) else 0)
    mis = sum(1 for _ in range(orders) if rng.random() < (0.009 if -30 < d < -18 else 0.004))
    dmg = sum(1 for _ in range(orders) if rng.random() < 0.006)
    ops.append({"d": d, "orders": orders, "onTime": orders - min(late, orders), "mispicks": mis, "damaged": dmg,
                "note": "Peak-staffing gap at 3PL" if d in (-23, -22) else ("New picker onboarding" if d == -27 else "")})

# Payments: which installments are already paid. Most past-due ones are paid,
# a few are left overdue so the alert screen has something to chase.
prod_by = {p["sku"]: p for p in products}
lead_by = {m[0]: m[2] for m in METHODS}
overdue_left = 0
for p in pos:
    pr = prod_by[p["sku"]]
    ship_d = p["orderD"] + pr["prodDays"]
    arr_d = ship_d + lead_by[p["method"]]
    if pr["terms"] == "100% Advance":
        dues = [("full", p["orderD"])]
    elif pr["terms"] == "Net 30":
        dues = [("net", arr_d + 30)]
    else:
        dues = [("dep", p["orderD"]), ("bal", ship_d)]
    for key, due in dues:
        if due < 0:
            if overdue_left < 3 and due > -20 and rng.random() < 0.5:
                overdue_left += 1
                continue
            paid.append(f"{p['po']}:{key}")

data = {
    "company": "Brightwater Home Co.",
    "settings": {"bufferDays": 10, "reorderDays": 30, "coverDays": 90, "avgWindow": 30},
    "products": products, "inventory": inventory, "sales": sales,
    "methods": [{"name": a, "min": b, "max": c, "notes": d} for a, b, c, d in METHODS],
    "pos": pos, "paid": paid, "returns": returns, "ops": ops,
    "sla": {"onTime": 98.0, "accuracy": 99.5, "damage": 0.5},
    "palletFee": 24.0,
}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.js")
with open(out, "w") as f:
    f.write("// Generated by generate_sample_data.py. Invented data, seed %d.\n" % SEED)
    f.write("window.SAMPLE = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(f"wrote {out}: {len(products)} products, {len(sales)} sales rows, "
      f"{len(pos)} POs, {len(paid)} paid installments")
