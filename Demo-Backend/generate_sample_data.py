#!/usr/bin/env python3
"""Seeded sample data for the Back Office demo (returns, refunds, chargebacks).

Everything here is invented: the retail group, its stores, products, customers,
agents, order numbers and tracking numbers. Re-running this script reproduces
the published data.js exactly (fixed seed), which is the evidence that the
figures are generated rather than scrubbed from a real business.

Three patterns are planted on purpose so the monthly report has something real
to find, the way a live month would:
  1. November: the Ridgeline Rain Shell starts coming back as "Doesn't fit"
     (its size chart runs a size small).
  2. Damaged-in-transit returns cluster on the ceramic products shipped by one
     supplier (Kestrel Goods) in thin cartons.
  3. Most "item not received" chargebacks are on orders delivered without a
     signature, which is why they are hard to win.
"""
import json, random
from datetime import date, timedelta

random.seed(20251207)
TODAY = date(2025, 12, 7)
START = date(2025, 9, 1)

STORES = {
    "Rosewood Home": [
        ("Glazed Ceramic Vase, Tall", 64, "Kestrel Goods", "ceramic"),
        ("Stoneware Dinner Set (12 pc)", 129, "Kestrel Goods", "ceramic"),
        ("Linen Duvet Cover, Queen", 98, "Linfield Supply", "textile"),
        ("Rattan Wall Mirror", 145, "Linfield Supply", "decor"),
        ("Woven Storage Basket Set", 49, "Linfield Supply", "decor"),
        ("Ceramic Table Lamp", 112, "Kestrel Goods", "ceramic"),
    ],
    "Trailhead Outdoors": [
        ("Ridgeline Rain Shell", 139, "Linfield Supply", "apparel"),
        ("Summit Trail Runner", 118, "Linfield Supply", "footwear"),
        ("Packable Down Vest", 89, "Linfield Supply", "apparel"),
        ("Insulated Steel Bottle 1L", 34, "Kestrel Goods", "gear"),
        ("Trekking Poles, Carbon", 96, "Kestrel Goods", "gear"),
        ("Merino Base Layer Top", 72, "Linfield Supply", "apparel"),
    ],
    "Petal & Pine": [
        ("Pressed Flower Frame Set", 58, "Kestrel Goods", "decor"),
        ("Soy Candle Trio", 42, "Linfield Supply", "decor"),
        ("Ceramic Bud Vase Set", 46, "Kestrel Goods", "ceramic"),
        ("Botanical Print, Framed A2", 88, "Linfield Supply", "decor"),
        ("Dried Flower Wreath", 74, "Kestrel Goods", "decor"),
        ("Hand-thrown Planter", 66, "Kestrel Goods", "ceramic"),
    ],
}
STORE_CODE = {"Rosewood Home": "RH", "Trailhead Outdoors": "TO", "Petal & Pine": "PP"}
AGENTS = ["Mara Delgado", "Joel Fenwick", "Priya Raman", "Tess Okafor"]
CARRIERS = ["UPS", "USPS", "FedEx"]
FIRST = ["Avery","Jordan","Casey","Riley","Morgan","Quinn","Harper","Rowan","Emerson","Finley",
         "Sage","Blake","Reese","Dakota","Hayden","Parker","Skyler","Elliot","Marlow","Kendall",
         "Lena","Omar","Nadia","Theo","Iris","Felix","Mina","Hugo","Clara","Ezra","June","Silas"]
LAST = ["Whitlock","Carver","Lindqvist","Abernathy","Okonkwo","Prescott","Vance","Hollis",
        "Marchetti","Sutherland","Delacroix","Brennan","Kowalski","Ashford","Navarro","Pemberton",
        "Castellano","Rourke","Fairbanks","Ellery","Thorne","Galloway","Quintero","Haverford"]
CITIES = [("Austin","TX"),("Columbus","OH"),("Raleigh","NC"),("Boise","ID"),("Tucson","AZ"),
          ("Madison","WI"),("Richmond","VA"),("Spokane","WA"),("Omaha","NE"),("Savannah","GA"),
          ("Albany","NY"),("Eugene","OR"),("Tulsa","OK"),("Reno","NV"),("Burlington","VT")]
SIZES = ["XS","S","M","L","XL"]

def rday(a, b):
    return a + timedelta(days=random.randint(0, (b - a).days))

def person():
    f, l = random.choice(FIRST), random.choice(LAST)
    c, st = random.choice(CITIES)
    return {"name": f"{f} {l}", "email": f"{f.lower()}.{l.lower()}@mail.example",
            "city": f"{c}, {st}"}

def track(carrier):
    if carrier == "UPS":
        return "1Z" + "".join(random.choice("0123456789ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(16))
    if carrier == "USPS":
        return "9400" + "".join(random.choice("0123456789") for _ in range(18))
    return "".join(random.choice("0123456789") for _ in range(12))

order_seq = {k: random.randint(41200, 41400) for k in STORE_CODE}
def order_no(store):
    order_seq[store] += random.randint(1, 9)
    return f"#{STORE_CODE[store]}{order_seq[store]}"

def pick_product(month, bias=None):
    store = random.choice(list(STORES))
    p = random.choice(STORES[store])
    return store, p

def iso(d):
    return d.isoformat() if d else None

# ------------------------------------------------------------------ returns
RETURN_REASONS = ["Doesn't fit", "Changed mind", "Damaged in transit", "Not as described",
                  "Wrong item sent", "Defective"]

def choose_return(month):
    """Return (store, product, reason) with the planted patterns."""
    r = random.random()
    if month == 11 and r < 0.26:
        p = STORES["Trailhead Outdoors"][0]
        return "Trailhead Outdoors", p, "Doesn't fit"
    if r < 0.40:
        # damaged: mostly Kestrel ceramics
        store = random.choice(list(STORES))
        cer = [p for p in STORES[store] if p[3] == "ceramic"]
        if cer and random.random() < 0.8:
            return store, random.choice(cer), "Damaged in transit"
    store, p = pick_product(month)
    if p[3] in ("apparel", "footwear"):
        reason = random.choices(RETURN_REASONS, [40, 22, 3, 18, 8, 9])[0]
    else:
        reason = random.choices(RETURN_REASONS, [0, 30, 22, 22, 12, 14])[0]
    return store, p, reason

returns = []
d = START
rid = 3100
while d < TODAY:
    month = d.month
    per_day = {9: 2.9, 10: 3.3, 11: 5.6, 12: 5.0}[month]
    n = int(per_day) + (1 if random.random() < per_day % 1 else 0)
    for _ in range(n):
        rid += 1
        store, (prod, price, supplier, cat), reason = choose_return(month)
        qty = 1 if random.random() < 0.85 else 2
        ordered = d - timedelta(days=random.randint(6, 24))
        age = (TODAY - d).days
        # lifecycle by age
        if age <= 1:
            status = "Requested"
        elif age <= 4:
            status = random.choice(["Requested", "Label sent", "Label sent"])
        elif age <= 10:
            status = random.choice(["Label sent", "In transit", "In transit", "Received"])
        else:
            status = random.choices(["Refunded", "Exchanged", "Store credit", "Rejected", "In transit"],
                                    [55, 18, 10, 7, 4 if age < 25 else 0])[0]
        if reason == "Damaged in transit" and status in ("Label sent", "In transit"):
            status = "Requested"  # damaged items are photo-verified, no return shipment
        carrier = random.choice(CARRIERS)
        cust = person()
        value = round(price * qty, 2)
        resolution_days = random.randint(5, 16) if status in ("Refunded", "Exchanged", "Store credit", "Rejected") else None
        rec = {
            "id": f"RMA-{rid}", "store": store, "order": order_no(store), "ordered": iso(ordered),
            "requested": iso(d), "customer": cust, "product": prod, "category": cat,
            "supplier": supplier, "qty": qty, "value": value, "reason": reason,
            "size": random.choice(SIZES) if cat == "apparel" else (str(random.choice([7,8,9,10,11])) if cat == "footwear" else None),
            "status": status, "carrier": carrier if reason != "Damaged in transit" else None,
            "tracking": track(carrier) if status not in ("Requested",) and reason != "Damaged in transit" else None,
            "photos": reason in ("Damaged in transit", "Defective", "Wrong item sent", "Not as described"),
            "resolved": iso(d + timedelta(days=resolution_days)) if resolution_days and d + timedelta(days=resolution_days) <= TODAY else None,
            "refund": round(value if status == "Refunded" else 0, 2),
            "note": "",
        }
        if reason == "Doesn't fit" and prod == "Ridgeline Rain Shell":
            rec["note"] = random.choice([
                "Customer says it is tight across the shoulders; normally a " + (rec["size"] or "M") + ".",
                "Sleeves short. Wants the next size up.",
                "Ordered true to size, fits a size small.",
                "Too snug to layer a fleece under it.",
            ])
        elif reason == "Damaged in transit":
            rec["note"] = random.choice([
                "Arrived cracked; carton had no inner padding.",
                "Chipped rim, box crushed on one corner.",
                "Broken in two. Photos show a single-wall box.",
                "Hairline crack along the base.",
            ])
        elif reason == "Wrong item sent":
            rec["note"] = "Received a different colorway than ordered."
        elif reason == "Defective":
            rec["note"] = random.choice(["Zipper failed on second use.", "Lamp switch does not work.",
                                         "Seam split at the hem.", "Lid seal leaks."])
        returns.append(rec)
    d += timedelta(days=1)

# ------------------------------------------------------------------ refunds
# Refund ladder: offer a partial refund first, step up only if declined.
LADDERS = {
    "Doesn't fit": [20, 30, 50, 100],
    "Damaged in transit": [30, 50, 100],
    "Not as described": [20, 30, 50, 100],
    "Late delivery": [10, 20, 30],
    "Not received": [100],
    "Defective": [30, 50, 100],
    "Changed mind": [100],
    "Wrong item sent": [30, 50, 100],
}
REFUND_REASON_W = {9: [20, 18, 14, 10, 8, 8, 12, 10], 10: [20, 18, 14, 10, 8, 8, 12, 10],
                   11: [30, 16, 13, 9, 8, 7, 9, 8], 12: [28, 17, 13, 10, 8, 7, 9, 8]}
REFUND_REASONS = list(LADDERS)

refunds = []
d = START
fid = 7800
while d < TODAY:
    month = d.month
    per_day = {9: 2.3, 10: 2.5, 11: 3.4, 12: 3.1}[month]
    n = int(per_day) + (1 if random.random() < per_day % 1 else 0)
    for _ in range(n):
        fid += 1
        reason = random.choices(REFUND_REASONS, REFUND_REASON_W[month])[0]
        if reason == "Doesn't fit" and month == 11 and random.random() < 0.45:
            store, p = "Trailhead Outdoors", STORES["Trailhead Outdoors"][0]
        elif reason == "Damaged in transit" and random.random() < 0.75:
            store = random.choice(list(STORES))
            p = random.choice([x for x in STORES[store] if x[3] == "ceramic"] or STORES[store])
        else:
            store, p = pick_product(month)
        prod, price, supplier, cat = p
        value = round(price * (1 if random.random() < 0.85 else 2), 2)
        ladder = LADDERS[reason]
        # how far up the ladder the conversation went
        steps = 1
        while steps < len(ladder) and random.random() < 0.42:
            steps += 1
        offered = ladder[:steps]
        accepted = offered[-1]
        agent = random.choice(AGENTS)
        off = False
        # Joel skips steps more than the others: planted agent finding
        skip_p = 0.22 if agent == "Joel Fenwick" else 0.05
        if len(ladder) > 1 and random.random() < skip_p:
            accepted = 100 if random.random() < 0.6 else random.choice([40, 60, 75])
            offered = [accepted]
            off = accepted not in ladder or ladder.index(accepted) > 0
        amount = round(value * accepted / 100, 2)
        refunds.append({
            "id": f"RF-{fid}", "date": iso(d), "store": store, "order": order_no(store),
            "customer": person(), "product": prod, "supplier": supplier, "category": cat,
            "value": value, "reason": reason, "ladder": ladder, "offered": offered,
            "accepted": accepted, "amount": amount, "agent": agent, "offLadder": off,
            "supplierFault": reason in ("Damaged in transit", "Defective", "Wrong item sent"),
            "claimed": False,
        })
    d += timedelta(days=1)
for r in refunds:
    if r["supplierFault"]:
        r["claimed"] = random.random() < 0.18

# ------------------------------------------------------------------ chargebacks
CB_REASONS = [
    ("Item not received", "Visa 13.1 / MC 4855", 38),
    ("Fraudulent transaction", "Visa 10.4 / MC 4837", 22),
    ("Not as described", "Visa 13.3 / MC 4853", 18),
    ("Credit not processed", "Visa 13.6 / MC 4860", 14),
    ("Duplicate charge", "Visa 12.6.1 / MC 4834", 8),
]
NETWORKS = ["Visa", "Mastercard", "Amex", "Discover"]

chargebacks = []
cid = 0
for i in range(46):
    cid += 1
    opened = rday(START, TODAY - timedelta(days=1))
    reason, code, _ = random.choices(CB_REASONS, [c[2] for c in CB_REASONS])[0]
    store, (prod, price, supplier, cat) = pick_product(opened.month)
    amount = round(price * (1 if random.random() < 0.8 else 2) + random.choice([0, 7.95, 12.5]), 2)
    ordered = opened - timedelta(days=random.randint(15, 55))
    carrier = random.choice(CARRIERS)
    delivered = random.random() < (0.85 if reason == "Item not received" else 0.95)
    signature = delivered and random.random() < (0.18 if reason == "Item not received" else 0.4)
    evidence = {
        "delivery": delivered,
        "signature": signature,
        "comms": random.random() < 0.7,
        "avs": random.random() < (0.55 if reason == "Fraudulent transaction" else 0.9),
        "policy": True,
        "refundRecord": reason in ("Credit not processed", "Duplicate charge") and random.random() < 0.6,
    }
    due = opened + timedelta(days=20)
    age = (TODAY - opened).days
    if due < TODAY or age > 14:
        strength = sum([evidence["delivery"] * 2, evidence["signature"] * 2, evidence["comms"],
                        evidence["avs"] * (2 if reason == "Fraudulent transaction" else 1),
                        evidence["refundRecord"] * 2])
        if reason == "Item not received" and not signature:
            strength -= 2
        if random.random() < 0.12:
            status = "Accepted"
        elif age < 45:
            status = "Under review"
        else:
            status = "Won" if strength + random.uniform(-1.5, 1.5) >= 3.5 else "Lost"
        submitted = status in ("Under review", "Won", "Lost")
    else:
        status = "Needs response"
        submitted = False
    fee = 15.00
    chargebacks.append({
        "id": f"DP-{8810 + cid * 7}", "opened": iso(opened), "due": iso(due), "store": store,
        "order": order_no(store), "ordered": iso(ordered), "customer": person(),
        "network": random.choices(NETWORKS, [55, 30, 10, 5])[0], "reason": reason, "code": code,
        "product": prod, "amount": amount, "fee": fee, "carrier": carrier,
        "tracking": track(carrier), "delivered": iso(ordered + timedelta(days=random.randint(5, 12))) if delivered else None,
        "evidence": evidence, "status": status, "submitted": submitted,
    })
chargebacks.sort(key=lambda c: c["opened"])

# ------------------------------------------------------------------ daily store totals
# Orders, traffic and fulfilment per store per day, for the KPI scorecard.
BASE = {"Rosewood Home": (24, 96), "Trailhead Outdoors": (21, 104), "Petal & Pine": (17, 63)}
daily = []
d = START
while d < TODAY:
    season = {9: 0.92, 10: 1.0, 11: 1.32, 12: 1.45}[d.month]
    if date(2025, 11, 28) <= d <= date(2025, 12, 1):
        season *= 2.4  # Black Friday weekend
    wk = 1.12 if d.weekday() in (5, 6) else 1.0
    for store, (o, aov) in BASE.items():
        orders = max(4, int(random.gauss(o * season * wk, o * 0.15)))
        aov_d = aov * random.uniform(0.92, 1.08) * (0.9 if season > 2 else 1)
        revenue = round(orders * aov_d, 2)
        sessions = int(orders / random.uniform(0.021, 0.029) * (1.15 if season > 2 else 1))
        late = 0.06 if d.month < 11 else 0.11  # November peak strained the suppliers
        daily.append({
            "date": iso(d), "store": store, "orders": orders, "revenue": revenue,
            "units": int(orders * random.uniform(1.25, 1.5)), "sessions": sessions,
            "cogs": round(revenue * random.uniform(0.38, 0.44), 2),
            "shipCost": round(orders * random.uniform(7.2, 8.6), 2),
            "adSpend": round(revenue * random.uniform(0.14, 0.2), 2),
            "newCustomers": int(orders * random.uniform(0.6, 0.72)),
            "shippedOnTime": int(orders * random.uniform(1 - late - 0.03, 1 - late + 0.03)),
            "deliveryDays": round(random.uniform(4.2, 5.4) + (0.9 if d.month >= 11 else 0), 1),
            "tickets": int(orders * random.uniform(0.11, 0.16) * (1.25 if d.month >= 11 else 1)),
            "wismo": int(orders * random.uniform(0.035, 0.06) * (1.5 if d.month >= 11 else 1)),
            "csat": round(random.uniform(4.35, 4.7) - (0.15 if d.month >= 11 else 0), 2),
        })
    d += timedelta(days=1)
returns.sort(key=lambda r: r["requested"], reverse=True)
refunds.sort(key=lambda r: r["date"], reverse=True)

out = {
    "asOf": TODAY.isoformat(),
    "group": "Northfield Collective",
    "stores": list(STORES),
    "agents": AGENTS,
    "returns": returns,
    "refunds": refunds,
    "chargebacks": chargebacks,
    "daily": daily,
}
with open(__file__.rsplit("/", 1)[0] + "/data.js", "w") as f:
    f.write("// Generated by generate_sample_data.py (seeded). Invented sample data.\n")
    f.write("window.DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")
print(len(returns), "returns,", len(refunds), "refunds,", len(chargebacks), "chargebacks")
