import argparse, csv, json, random, datetime as dt
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--start-date", required=True, help="YYYY-MM-DD (use today)")
start = dt.date.fromisoformat(ap.parse_args().start_date)
random.seed(42)

REGIONS = ["East", "Central", "West"]
cust = {i: dict(customer_id=f"C{i:04d}", customer_name=f"Customer {i}",
                email=f"cust{i}@example.com", phone=f"+1-555-{i:04d}",
                address=f"{i} Main St", region=REGIONS[i % 3]) for i in range(1, 201)}
prods = [dict(product_id=f"P{i:03d}", product_name=f"Product {i}",
              category=random.choice(["Home", "Outdoor", "Kitchen", "Office"]),
              unit_price=round(random.uniform(5, 120), 2)) for i in range(1, 41)]

def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

def order(oid, day, c, p, qty_col="quantity"):
    return {"order_id": oid, "order_date": day.isoformat(), **c, "product_id": p["product_id"],
            qty_col: random.randint(1, 5), "unit_price": p["unit_price"],
            "modified_at": f"{day.isoformat()}T01:30:00"}

history, next_id = [], 1
for d in range(4):
    day = start + dt.timedelta(days=d)
    folder = Path("data") / day.isoformat()
    qty_col = "qty" if d == 2 else "quantity"      # D2: upstream renames a column (injection #1)
    rows = []
    if d == 1:                                      # D1: 10 customers move, 3 change region
        for i in range(1, 11):
            cust[i]["address"] = f"{i} New Ave"
            if i <= 3: cust[i]["region"] = REGIONS[(i + 1) % 3]
            rows.append(order(next_id, day, cust[i], random.choice(prods))); next_id += 1
        for o in random.sample(history, 20):        # D1: 20 earlier orders corrected upstream
            rows.append({**o, **cust[int(o["customer_id"][1:])], "quantity": o["quantity"] + 1,
                         "modified_at": f"{day.isoformat()}T01:45:00"})
    for _ in range(800 if d == 0 else 150):
        rows.append(order(next_id, day, random.choice(list(cust.values())),
                          random.choice(prods), qty_col)); next_id += 1
    if d < 2: history += rows
    write_csv(folder / "orders.csv", rows)
    inv = [dict(product_id=p["product_id"], product_name=p["product_name"],
                category=p["category"], stock_on_hand=random.randint(0, 500)) for p in prods]
    (folder / "inventory.json").write_text(json.dumps(inv))
    dist = [dict(product_id=p["product_id"], supplier=f"Supplier {1 + int(p['product_id'][1:]) % 5}",
                 lead_time_days=random.randint(2, 21), cost_price=round(p["unit_price"] * 0.6, 2))
            for p in prods]
    write_csv(folder / "distributor.csv", dist[:5] if d == 3 else dist)  # D3: partial at 02:00
    if d == 3: write_csv(folder / "distributor_full.csv", dist)          # D3: real file at 06:00
    print(day, len(rows), "orders")
