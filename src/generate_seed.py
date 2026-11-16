"""Generate Mini #16 demo data (Noor Electronics) and write data/seed.sql.

SAMPLE / DEMO data only. Fictional shop, fictional people, fictional sales.
Run:  python3 src/generate_seed.py
Then:  python3 run_queries.py   (builds data/demo.db and verifies everything)

Design targets (all enforced here, retried over seeds until they hold):
  - 30 customers (28 bought, 2 never bought), 15 products, 3 stores
  - 120 fact_sales lines, ~70 receipts, Jan-Jun 2026
  - gross sales EXACTLY PKR 6,500,000 (the last receipt's four lines are
    found by exact subset-sum search, so no price is ever fudged and
    every line's unit_price equals its SCD2 as-of price)
  - 8 returns totalling EXACTLY PKR 60,000 (exact DP search)
    -> net revenue PKR 6,440,000
  - Infinix Note 40 (PRD-02) changes price 52,000 -> 48,500 on 2026-04-01
    (SCD Type 2): at least 3 sale lines on each side of the change
  - every store x month cell has at least one sale (18 cells)
  - exactly one product never sold (PRD-15 Ceiling Fan Inverter)
  - every category has at least 5 lines
"""
import itertools
import random
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TARGET_GROSS = 6_500_000
TARGET_RETURNS = 60_000
N_LINES = 120
N_FINAL = 4  # lines on the engineered final receipt

PRODUCTS = [
    # code, name, category, price (PKR). PRD-02 has two SCD2 versions.
    ("PRD-01", "Samsung Galaxy A55", "Mobiles", 85_000),
    ("PRD-02", "Infinix Note 40", "Mobiles", 52_000),   # v1, to 2026-03-31
    ("PRD-03", "Xiaomi Redmi 13", "Mobiles", 38_000),
    ("PRD-04", "HP 15 Laptop", "Laptops", 145_000),
    ("PRD-05", "Lenovo IdeaPad Slim 3", "Laptops", 118_000),
    ("PRD-06", "Dell Inspiron 15", "Laptops", 165_000),
    ("PRD-07", "Wireless Earbuds Pro", "Audio", 7_500),
    ("PRD-08", "Bluetooth Speaker", "Audio", 12_000),
    ("PRD-09", "Soundbar 2.1", "Audio", 28_000),
    ("PRD-10", "Mechanical Keyboard", "Accessories", 9_500),
    ("PRD-11", "Wireless Mouse", "Accessories", 3_200),
    ("PRD-12", "USB-C Hub 7-in-1", "Accessories", 6_800),
    ("PRD-13", '43" Smart TV', "Appliances", 98_000),
    ("PRD-14", "Air Fryer 5L", "Appliances", 22_000),
    ("PRD-15", "Ceiling Fan Inverter", "Appliances", 14_500),  # never sold
]
SELLABLE = [p for p in PRODUCTS if p[0] != "PRD-15"]

CUSTOMERS = [
    ("Ayesha Khan", "Lahore"), ("Bilal Ahmed", "Karachi"),
    ("Fatima Noor", "Islamabad"), ("Maryam Iqbal", "Lahore"),
    ("Usman Tariq", "Faisalabad"), ("Omar Sheikh", "Karachi"),
    ("Hassan Raza", "Multan"), ("Zainab Ali", "Lahore"),
    ("Sana Malik", "Islamabad"), ("Ali Nawaz", "Peshawar"),
    ("Ahmed Raza", "Rawalpindi"), ("Hira Shahid", "Karachi"),
    ("Danish Iqbal", "Lahore"), ("Mahnoor Asif", "Faisalabad"),
    ("Hamza Yousuf", "Multan"), ("Iqra Bibi", "Peshawar"),
    ("Saad Anwar", "Islamabad"), ("Nimra Khalid", "Lahore"),
    ("Fahad Mehmood", "Rawalpindi"), ("Amina Siddiqui", "Karachi"),
    ("Talha Javed", "Lahore"), ("Rabia Akhtar", "Multan"),
    ("Zeeshan Haider", "Islamabad"), ("Kiran Naz", "Karachi"),
    ("Abdul Basit", "Faisalabad"), ("Sajal Mir", "Lahore"),
    ("Waqar Younis", "Peshawar"), ("Nida Hussain", "Islamabad"),
    ("Imran Qureshi", "Quetta"), ("Laiba Tariq", "Lahore"),  # never buy
]
BUYERS = CUSTOMERS[:28]

STORES = [
    ("STR-01", "Noor Electronics — Gulberg", "Lahore"),
    ("STR-02", "Noor Electronics — Saddar", "Karachi"),
    ("STR-03", "Noor Electronics — F-7", "Islamabad"),
]

START, END = date(2026, 1, 1), date(2026, 6, 30)
PRICE_CHANGE = date(2026, 4, 1)  # Infinix Note 40: 52,000 -> 48,500


def asof_price(code, on):
    if code == "PRD-02":
        return 52_000 if on < PRICE_CHANGE else 48_500
    return next(p[3] for p in PRODUCTS if p[0] == code)


def rand_date(rng):
    return START + timedelta(days=rng.randrange((END - START).days + 1))


def pick_product(rng):
    weights = {"Mobiles": 3, "Laptops": 1, "Audio": 2,
               "Accessories": 3, "Appliances": 2}
    pool = []
    for p in SELLABLE:
        pool += [p] * weights[p[2]]
    return rng.choice(pool)


def pick_qty(rng, category):
    if category in ("Accessories", "Audio"):
        return rng.choices([1, 2, 3], weights=[60, 30, 10])[0]
    if category == "Mobiles":
        return rng.choices([1, 2], weights=[85, 15])[0]
    return 1


def build_lines(seed):
    """Generate N_LINES - N_FINAL lines, then find an exact N_FINAL-line
    final receipt (subset-sum) that brings the total to TARGET_GROSS."""
    rng = random.Random(seed)
    lines = []  # (sale_date, customer_idx, store_idx, code, qty, price)
    receipts = []  # (sale_date, customer_idx, store_idx, [line idxs])
    buyer_order = list(range(len(BUYERS)))
    rng.shuffle(buyer_order)
    while len(lines) < N_LINES - N_FINAL:
        d = rand_date(rng)
        ri = len(receipts)
        ci = buyer_order[ri] if ri < len(BUYERS) else rng.randrange(len(BUYERS))
        si = rng.randrange(len(STORES))
        n = rng.choices([1, 2, 3], weights=[50, 35, 15])[0]
        n = min(n, N_LINES - N_FINAL - len(lines))
        idxs = []
        for _ in range(n):
            p = pick_product(rng)
            q = pick_qty(rng, p[2])
            lines.append((d, ci, si, p[0], q, asof_price(p[0], d)))
            idxs.append(len(lines) - 1)
        receipts.append((d, ci, si, idxs))
    total = sum(q * pr for (_, _, _, _, q, pr) in lines)
    residual = TARGET_GROSS - total
    if residual < 20_000 or residual > 600_000:
        return None
    # Final receipt in May 2026 (Infinix on its v2 price): search all
    # 4-combinations of distinct (product, qty) for an exact match.
    d = date(2026, 5, rng.randrange(1, 29))
    ci = rng.randrange(len(BUYERS))
    si = rng.randrange(len(STORES))
    cands = []
    for p in SELLABLE:
        pr = asof_price(p[0], d)
        maxq = 3 if p[2] in ("Accessories", "Audio") else 2
        for q in range(1, maxq + 1):
            cands.append((p[0], q, q * pr))
    combo = None
    for c in itertools.combinations(cands, N_FINAL):
        if len({x[0] for x in c}) < N_FINAL:  # one line per product
            continue
        if sum(x[2] for x in c) == residual:
            combo = c
            break
    if combo is None:
        return None
    idxs = []
    for code, q, pr in combo:
        lines.append((d, ci, si, code, q, pr))
        idxs.append(len(lines) - 1)
    receipts.append((d, ci, si, idxs))
    return lines, receipts


def validate(lines, receipts):
    if len(lines) != N_LINES:
        return False
    if sum(q * pr for (_, _, _, _, q, pr) in lines) != TARGET_GROSS:
        return False
    cells = {(s, d.month) for (d, _, s, _, _, _) in lines}
    if len(cells) != 18:
        return False
    v1 = sum(1 for (d, _, _, c, _, _) in lines if c == "PRD-02" and d < PRICE_CHANGE)
    v2 = sum(1 for (d, _, _, c, _, _) in lines if c == "PRD-02" and d >= PRICE_CHANGE)
    if v1 < 3 or v2 < 3:
        return False
    cat = {}
    for (_, _, _, c, _, _) in lines:
        name = next(p[2] for p in PRODUCTS if p[0] == c)
        cat[name] = cat.get(name, 0) + 1
    if len(cat) != 5 or min(cat.values()) < 5:
        return False
    if len({ci for (_, ci, _, _, _, _) in lines}) != 28:
        return False
    if {c for (_, _, _, c, _, _) in lines} != {p[0] for p in SELLABLE}:
        return False
    return True


def build_returns(lines):
    """Exactly 8 returns from distinct sale lines, totalling exactly
    TARGET_RETURNS. DP over (count, sum) — amounts are multiples of 100."""
    target = TARGET_RETURNS // 100
    cands = []  # (line_idx, qty, amount_hundreds)
    for j, (_, _, _, _, q, pr) in enumerate(lines):
        for qq in range(1, q + 1):
            if qq * pr // 100 <= target:
                cands.append((j, qq, qq * pr // 100))
    # dp[count][sum] = list of (line_idx, qty)
    dp = {0: {0: []}}
    for (j, qq, amt) in cands:
        for count in range(7, -1, -1):
            if count not in dp:
                continue
            for s, chosen in list(dp[count].items()):
                if any(c[0] == j for c in chosen):
                    continue
                ns = s + amt
                if ns > target:
                    continue
                dp.setdefault(count + 1, {}).setdefault(ns, chosen + [(j, qq)])
    return dp.get(8, {}).get(target)


def main():
    data = None
    for seed in range(16, 5000):
        built = build_lines(seed)
        if built is None:
            continue
        lines, receipts = built
        if not validate(lines, receipts):
            continue
        rets = build_returns(lines)
        if rets is None:
            continue
        data = (seed, lines, receipts, rets)
        break
    if data is None:
        raise SystemExit("no seed satisfied all targets")
    seed, lines, receipts, rets = data

    out = []
    out.append("-- Mini #16 — seed data (SAMPLE / DEMO only)")
    out.append("-- Fictional shop Noor Electronics, fictional people, fictional sales.")
    out.append("-- Generated by src/generate_seed.py (seed %d); re-run it to rebuild." % seed)
    out.append("-- Gross sales PKR 6,500,000 exactly; returns PKR 60,000; net PKR 6,440,000.")
    out.append("")
    out.append("-- dim_date: 2026-01-01 .. 2026-06-30 (181 days)")
    d = START
    while d <= END:
        q = (d.month - 1) // 3 + 1
        dow = ["Monday", "Tuesday", "Wednesday", "Thursday",
               "Friday", "Saturday", "Sunday"][d.weekday()]
        out.append(
            "INSERT INTO dim_date VALUES (%d, '%s', %d, %d, %d, '%s', %d, '%s', %d);"
            % (int(d.strftime("%Y%m%d")), d, d.year, q, d.month,
               d.strftime("%B"), d.day, dow, 1 if d.weekday() >= 5 else 0))
        d += timedelta(days=1)
    out.append("")
    out.append("-- dim_customer: 30 customers (surrogate key + natural code)")
    for i, (name, city) in enumerate(CUSTOMERS, 1):
        out.append(
            "INSERT INTO dim_customer VALUES (%d, 'CUST-%03d', '%s', '%s', '2025-%02d-%02d');"
            % (i, i, name, city, (i % 12) + 1, (i % 28) + 1))
    out.append("")
    out.append("-- dim_product: current snapshot, one row per product")
    for i, (code, name, cat, price) in enumerate(PRODUCTS, 1):
        cur = 48_500 if code == "PRD-02" else price
        out.append(
            "INSERT INTO dim_product VALUES (%d, '%s', '%s', '%s', %d);"
            % (i, code, name.replace("'", "''"), cat, cur))
    out.append("")
    out.append("-- dim_product_history: SCD Type 2 versions (16 rows).")
    out.append("-- PRD-02 Infinix Note 40: 52,000 until 2026-03-31, then 48,500.")
    hk = 0
    hist_key = {}
    for i, (code, name, cat, price) in enumerate(PRODUCTS, 1):
        if code == "PRD-02":
            hk += 1
            hist_key[(code, "v1")] = hk
            out.append(
                "INSERT INTO dim_product_history VALUES (%d, '%s', '%s', '%s', 52000, '2026-01-01', '2026-03-31', 0);"
                % (hk, code, name, cat))
            hk += 1
            hist_key[(code, "v2")] = hk
            out.append(
                "INSERT INTO dim_product_history VALUES (%d, '%s', '%s', '%s', 48500, '2026-04-01', '9999-12-31', 1);"
                % (hk, code, name, cat))
        else:
            hk += 1
            hist_key[(code, "v1")] = hk
            out.append(
                "INSERT INTO dim_product_history VALUES (%d, '%s', '%s', '%s', %d, '2026-01-01', '9999-12-31', 1);"
                % (hk, code, name.replace("'", "''"), cat, price))
    out.append("")
    out.append("-- dim_store: 3 stores")
    for i, (code, name, city) in enumerate(STORES, 1):
        out.append("INSERT INTO dim_store VALUES (%d, '%s', '%s', '%s');"
                   % (i, code, name, city))
    out.append("")
    out.append("-- fact_sales: one row per sale line (grain), receipt_no is the")
    out.append("-- degenerate dimension. unit_price always equals the SCD2 as-of price.")
    for n, (d, ci, si, code, q, pr) in enumerate(lines, 1):
        version = "v1" if (code == "PRD-02" and d < PRICE_CHANGE) else "v2" if code == "PRD-02" else "v1"
        pk = hist_key[(code, version)]
        receipt = next("RCP-2026-%04d" % (ri + 1)
                       for ri, r in enumerate(receipts) if n - 1 in r[3])
        out.append(
            "INSERT INTO fact_sales VALUES (%d, '%s', %d, %d, %d, %d, %d, %d, %d);"
            % (n, receipt, int(d.strftime("%Y%m%d")), ci + 1, pk, si + 1,
               q, pr, q * pr))
    out.append("")
    out.append("-- fact_returns: 8 returns, PKR 60,000 total")
    reasons = ["Defective unit", "Wrong item delivered", "Changed mind",
               "Damaged in transit", "Late delivery", "Defective unit",
               "Wrong item delivered", "Changed mind"]
    for n, (li, q) in enumerate(rets, 1):
        d, _, _, code, _, pr = lines[li]
        rd = min(d + timedelta(days=3 + (n * 2) % 17), END)
        version = "v1" if (code == "PRD-02" and d < PRICE_CHANGE) else "v2" if code == "PRD-02" else "v1"
        pk = hist_key[(code, version)]
        out.append(
            "INSERT INTO fact_returns VALUES (%d, %d, %d, %d, %d, %d, '%s');"
            % (n, li + 1, int(rd.strftime("%Y%m%d")), pk, q, q * pr, reasons[n - 1]))
    out.append("")
    out.append("-- stg_sales_raw: staging, 6 rows — 3 clean, 3 deliberately dirty")
    out.append("-- so the data-quality query (09) has real violations to catch.")
    out.append("INSERT INTO stg_sales_raw VALUES (1, 'RCP-STG-0001', '2026-05-10', 'CUST-001', 'PRD-07', 2, 7500, 15000);")
    out.append("INSERT INTO stg_sales_raw VALUES (2, 'RCP-STG-0002', '2026-05-11', 'CUST-005', 'PRD-11', 1, 3200, 3200);")
    out.append("INSERT INTO stg_sales_raw VALUES (3, 'RCP-STG-0003', '2026-05-12', 'CUST-009', 'PRD-04', 1, 145000, 145000);")
    out.append("INSERT INTO stg_sales_raw VALUES (4, 'RCP-STG-0004', '2026-05-13', 'CUST-002', 'PRD-99', 1, 5000, 5000);  -- orphan: PRD-99 does not exist")
    out.append("INSERT INTO stg_sales_raw VALUES (5, 'RCP-STG-0005', '2026-05-14', NULL, 'PRD-08', 1, 12000, 12000);  -- null customer")
    out.append("INSERT INTO stg_sales_raw VALUES (6, 'RCP-STG-0006', '2026-05-15', 'CUST-003', 'PRD-10', -2, 9500, -19000);  -- negative quantity + amount")
    out.append("")

    (BASE / "data" / "seed.sql").write_text("\n".join(out))
    print("seed=%d lines=%d receipts=%d gross=%d returns=%d net=%d"
          % (seed, len(lines), len(receipts), TARGET_GROSS, TARGET_RETURNS,
             TARGET_GROSS - TARGET_RETURNS))
    print("Infinix v1/v2 lines:",
          sum(1 for (dd, _, _, c, _, _) in lines if c == "PRD-02" and dd < PRICE_CHANGE),
          sum(1 for (dd, _, _, c, _, _) in lines if c == "PRD-02" and dd >= PRICE_CHANGE))
    print("wrote data/seed.sql")


if __name__ == "__main__":
    main()
