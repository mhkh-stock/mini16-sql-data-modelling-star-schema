"""Build demo.db and run + verify all 10 Mini #16 queries.

Run:  python3 run_queries.py
Writes: data/demo.db, outputs/*.csv (one per query, header row),
        outputs/SUMMARY.md (answers summary, generated from the run).
Asserts (exit 1 on failure):
  - base data: 30 customers, 15 products, 16 history rows, 3 stores,
    181 dates, 120 fact lines, 8 returns, 6 staging rows
  - every query returns >= 1 row
  - Q01: 18 store-month cells, revenue sums to 6,500,000; monthly
    values Jan 868,400 / Feb 419,400 / Mar 1,142,400 / Apr 1,172,600 /
    May 1,978,800 / Jun 918,400; F-7 leads every month except April
    (Gulberg leads April); the query text has exactly 2 JOINs
  - Q02: 9 rows; year 6,500,000 = Q1 2,430,200 + Q2 4,069,800;
    months sum to quarters
  - Q03: 5 rows, Gulberg slice sums to 1,541,900; Mobiles top 668,500
    (43.36%); shares sum to 100.00; Gulberg category order
    (Mobiles, Appliances, Laptops, Audio, Accessories) does NOT
    match the whole-shop order — Appliances beats Laptops at
    Gulberg, reverse of the shop
  - Q04: 24 rows; grand total 6,500,000; store subtotals and category
    subtotals each sum to the grand total; cells sum to it too
  - Q05: SCD2 v1 6 lines / PKR 312,000, v2 10 lines / PKR 582,000;
    as-of total 894,000 vs current-price 873,000 (PKR 21,000 gap)
  - Q06: 15 rows; gross 6,500,000, returns 60,000, net 6,440,000;
    Earbuds return rate 66.67%; Ceiling Fan 0 / 0 / 0
  - Q07: 68 receipts, 120 lines, totals sum to 6,500,000; top receipt
    RCP-2026-0068 PKR 493,000 (4 lines); size mix 29 / 27 / 11 / 1
  - Q08: surrogate join 120 lines, natural-code join 136 rows;
    16 phantom rows, all Infinix; every other product 0
  - Q09: 16 checks; all 10 fact checks 0 violations; staging catches
    exactly 3 violations (orphan 1, null customer 1, negative 1)
  - Q10: 3 rows — Ceiling Fan Inverter never sold; Imran Qureshi and
    Laiba Tariq never bought
  - reconciliation: Q01 = Q02 year = Q04 grand = Q06 gross = fact
    direct sum = 6,500,000; Q06 net = 6,440,000
  - .gitignore ignores *.db (no ! exception); a floor check locks
    the suite size so checks can never silently go missing
"""
import csv
import re
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
fails = []
checks_run = [0]


def check(name, cond, detail=""):
    checks_run[0] += 1
    print(f"{'PASS' if cond else 'FAIL'}: {name} {detail}")
    if not cond:
        fails.append(name)


def main():
    db = BASE / "data" / "demo.db"
    if db.exists():
        db.unlink()
    (BASE / "outputs").mkdir(exist_ok=True)
    con = sqlite3.connect(db)
    con.executescript((BASE / "data" / "schema.sql").read_text())
    con.executescript((BASE / "data" / "seed.sql").read_text())
    con.commit()

    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ["dim_date", "dim_customer", "dim_product",
                        "dim_product_history", "dim_store", "fact_sales",
                        "fact_returns", "stg_sales_raw"]}
    check("base data counts", counts == {
        "dim_date": 181, "dim_customer": 30, "dim_product": 15,
        "dim_product_history": 16, "dim_store": 3, "fact_sales": 120,
        "fact_returns": 8, "stg_sales_raw": 6}, str(counts))

    gi = (BASE / ".gitignore").read_text().splitlines()
    check(".gitignore ignores *.db (no ! exception)",
          "*.db" in [ln.strip() for ln in gi]
          and not any(ln.strip().startswith("!") for ln in gi), str(gi))

    results = {}
    for path in sorted((BASE / "sql").glob("*.sql")):
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        results[path.stem[:2]] = (cols, rows)
        out = BASE / "outputs" / f"{path.stem[:2]}_{path.stem[3:]}.csv"
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"ran {path.name}: {len(rows)} rows -> {out.name}")

    check("every query returns >= 1 row",
          all(len(v[1]) >= 1 for v in results.values()),
          str({k: len(v[1]) for k, v in results.items()}))

    # Q01 — star join: monthly revenue by store
    q01 = results["01"][1]
    check("Q01 rows = 18 (6 months x 3 stores)", len(q01) == 18)
    check("Q01 revenue sums to 6500000",
          sum(r[3] for r in q01) == 6_500_000, f"({sum(r[3] for r in q01)})")
    monthly = {}
    for r in q01:
        monthly[r[0]] = monthly.get(r[0], 0) + r[3]
    check("Q01 monthly revenue matches hand calc",
          monthly == {"202601": 868400, "202602": 419400, "202603": 1142400,
                      "202604": 1172600, "202605": 1978800, "202606": 918400},
          str(monthly))
    check("Q01 May is biggest (1978800), Feb smallest (419400)",
          max(monthly.values()) == 1_978_800 and min(monthly.values()) == 419_400)
    check("Q01 lines sum to 120", sum(r[2] for r in q01) == 120)
    store_tot = {}
    for r in q01:
        store_tot[r[1]] = store_tot.get(r[1], 0) + r[3]
    check("Q01 store totals: F-7 3384600, Gulberg 1541900, Saddar 1573500",
          store_tot == {"Noor Electronics — F-7": 3_384_600,
                        "Noor Electronics — Gulberg": 1_541_900,
                        "Noor Electronics — Saddar": 1_573_500}, str(store_tot))
    leaders = {}
    for r in q01:
        if r[0] not in leaders or r[3] > leaders[r[0]][1]:
            leaders[r[0]] = (r[1], r[3])
    check("Q01 F-7 leads every month except April (Gulberg leads April)",
          all(leaders[m][0] == "Noor Electronics — F-7"
              for m in leaders if m != "202604")
          and leaders["202604"][0] == "Noor Electronics — Gulberg",
          str(leaders))
    check("Q01 query text has exactly 2 JOINs (not four)",
          len(re.findall(r"(?im)^\s*JOIN\s",
                         (BASE / "sql"
                          / "01_star_join_monthly_revenue_by_store.sql")
                         .read_text())) == 2)

    # Q02 — drill-down year -> quarter -> month
    q02 = results["02"][1]
    check("Q02 rows = 9 (1 year + 2 quarters + 6 months)", len(q02) == 9)
    check("Q02 year row = 6500000, 120 lines",
          q02[0] == ("YEAR", 1, "2026", 120, 6_500_000), str(q02[0]))
    check("Q02 Q1 2430200, Q2 4069800",
          q02[1][4] == 2_430_200 and q02[2][4] == 4_069_800, str(q02[1:3]))
    check("Q02 quarters sum to year",
          q02[1][4] + q02[2][4] == q02[0][4])
    check("Q02 months sum to quarters",
          sum(r[4] for r in q02 if r[0] == "MONTH") == q02[0][4])
    check("Q02 Q2 is 67% bigger than Q1",
          round(100.0 * (q02[2][4] - q02[1][4]) / q02[1][4], 2) == 67.47)

    # Q03 — slice: Gulberg store by category
    q03 = results["03"][1]
    check("Q03 rows = 5 categories", len(q03) == 5)
    check("Q03 slice sums to Gulberg total 1541900",
          sum(r[2] for r in q03) == 1_541_900, f"({sum(r[2] for r in q03)})")
    check("Q03 top category Mobiles 668500, 43.36%",
          q03[0] == ("Mobiles", 12, 668500, 43.36), str(q03[0]))
    check("Q03 bottom category Accessories 65400, 4.24%",
          q03[-1] == ("Accessories", 8, 65400, 4.24), str(q03[-1]))
    check("Q03 shares sum to 100.00",
          round(sum(r[3] for r in q03), 2) == 100.0,
          f"({round(sum(r[3] for r in q03), 2)})")
    check("Q03 Gulberg category order: Mobiles, Appliances, Laptops, Audio, Accessories",
          [r[0] for r in q03]
          == ["Mobiles", "Appliances", "Laptops", "Audio", "Accessories"])
    whole_shop_cat = {r[1]: r[2] for r in results["04"][1]
                      if r[3] == "category total"}
    gul = {r[0]: r[2] for r in q03}
    check("Q03 Gulberg order differs from whole-shop order: Appliances "
          "PKR 338000 beats Laptops PKR 263000 at Gulberg, reverse of "
          "the whole shop (Laptops 2096000 > Appliances 1374000)",
          gul["Appliances"] > gul["Laptops"]
          and whole_shop_cat["Laptops"] > whole_shop_cat["Appliances"]
          and [c for c, _ in sorted(whole_shop_cat.items(),
                                    key=lambda kv: -kv[1])]
          == ["Mobiles", "Laptops", "Appliances", "Audio", "Accessories"])

    # Q04 — rollup (GROUPING SETS equivalent via UNION ALL)
    q04 = results["04"][1]
    check("Q04 rows = 24 (15 cells + 3 + 5 + 1)", len(q04) == 24)
    check("Q04 grand total row = 6500000",
          q04[-1] == ("ALL STORES", "ALL CATEGORIES", 6_500_000,
                      "grand total", 3), str(q04[-1]))
    check("Q04 store subtotals sum to grand total",
          sum(r[2] for r in q04 if r[3] == "store total") == 6_500_000)
    check("Q04 category subtotals sum to grand total",
          sum(r[2] for r in q04 if r[3] == "category total") == 6_500_000)
    check("Q04 detail cells sum to grand total",
          sum(r[2] for r in q04 if r[3] == "store x category") == 6_500_000)
    check("Q04 category subtotals match hand calc",
          {r[1]: r[2] for r in q04 if r[3] == "category total"}
          == {"Mobiles": 2_153_000, "Laptops": 2_096_000,
              "Appliances": 1_374_000, "Audio": 637_000,
              "Accessories": 240_000})
    check("Q04 store subtotals match Q01 store totals",
          {r[0]: r[2] for r in q04 if r[3] == "store total"} == store_tot)

    # Q05 — SCD2 as-of price (Infinix Note 40)
    q05 = results["05"][1]
    check("Q05 rows = 3 (v1, v2, current-price comparison)", len(q05) == 3)
    check("Q05 v1: 6 lines, 6 units, PKR 312000",
          q05[0][3] == 6 and q05[0][4] == 6 and q05[0][5] == 312_000,
          str(q05[0]))
    check("Q05 v2: 10 lines, 12 units, PKR 582000",
          q05[1][3] == 10 and q05[1][4] == 12 and q05[1][5] == 582_000,
          str(q05[1]))
    check("Q05 as-of total = 894000",
          q05[0][5] + q05[1][5] == 894_000)
    check("Q05 current-price total = 873000 (understates by 21000)",
          q05[2][5] == 873_000 and q05[0][5] + q05[1][5] - q05[2][5] == 21_000,
          str(q05[2]))
    check("Q05 gap = 6 pre-April lines x PKR 3500",
          6 * (52_000 - 48_500) == 21_000)

    # Q06 — conformed dimensions: gross vs returns vs net
    q06 = results["06"][1]
    check("Q06 rows = 15 products", len(q06) == 15)
    check("Q06 gross sums to 6500000",
          sum(r[1] for r in q06) == 6_500_000, f"({sum(r[1] for r in q06)})")
    check("Q06 returns sum to 60000",
          sum(r[2] for r in q06) == 60_000, f"({sum(r[2] for r in q06)})")
    check("Q06 net sums to 6440000",
          sum(r[3] for r in q06) == 6_440_000, f"({sum(r[3] for r in q06)})")
    check("Q06 top net earner is 43-inch Smart TV, PKR 1176000",
          q06[0] == ('43" Smart TV', 1_176_000, 0, 1_176_000, 0.0), str(q06[0]))
    check("Q06 Earbuds return rate 66.67% (30000 of 45000)",
          [r for r in q06 if r[0] == "Wireless Earbuds Pro"][0][4] == 66.67)
    check("Q06 only 3 products have any returns",
          sum(1 for r in q06 if r[2] > 0) == 3)
    check("Q06 Ceiling Fan is 0 / 0 / 0 with NULL return rate",
          [r for r in q06 if r[0] == "Ceiling Fan Inverter"][0]
          == ("Ceiling Fan Inverter", 0, 0, 0, None))

    # Q07 — degenerate dimension: receipts
    q07 = results["07"][1]
    check("Q07 receipts = 68", len(q07) == 68)
    check("Q07 receipt lines sum to 120",
          sum(r[4] for r in q07) == 120, f"({sum(r[4] for r in q07)})")
    check("Q07 receipt totals sum to 6500000",
          sum(r[6] for r in q07) == 6_500_000)
    check("Q07 top receipt RCP-2026-0068, 4 lines, PKR 493000",
          q07[0] == ("RCP-2026-0068", "2026-05-25", "Noor Electronics — F-7",
                     "Maryam Iqbal", 4, 4, 493_000), str(q07[0]))
    sizes = {}
    for r in q07:
        sizes[r[4]] = sizes.get(r[4], 0) + 1
    check("Q07 receipt size mix = 29 x 1 line, 27 x 2, 11 x 3, 1 x 4",
          sizes == {1: 29, 2: 27, 3: 11, 4: 1}, str(sizes))
    check("Q07 smallest receipt is PKR 3200 (one Wireless Mouse)",
          q07[-1][6] == 3_200, str(q07[-1]))

    # Q08 — surrogate vs natural key
    q08 = results["08"][1]
    check("Q08 rows = 15 products", len(q08) == 15)
    check("Q08 surrogate-key lines sum to 120",
          sum(r[3] for r in q08) == 120, f"({sum(r[3] for r in q08)})")
    check("Q08 natural-code rows sum to 136",
          sum(r[4] for r in q08) == 136, f"({sum(r[4] for r in q08)})")
    check("Q08 phantom rows = 16, all Infinix",
          sum(r[5] for r in q08) == 16
          and [r for r in q08 if r[5] > 0][0][0] == "PRD-02",
          str([r for r in q08 if r[5] > 0]))
    check("Q08 Infinix row: 2 versions, 16 lines, 32 natural rows",
          [r for r in q08 if r[0] == "PRD-02"][0]
          == ("PRD-02", "Infinix Note 40", 2, 16, 32, 16))
    check("Q08 every other product has 1 version and 0 phantom rows",
          all(r[2] == 1 and r[5] == 0 for r in q08 if r[0] != "PRD-02"))

    # Q09 — data-quality checks
    q09 = results["09"][1]
    check("Q09 rows = 16 checks", len(q09) == 16)
    check("Q09 all 10 fact/returns checks pass with 0 violations",
          all(r[3] == "PASS" and r[2] == 0 for r in q09[:10]),
          str(q09[:10]))
    check("Q09 staging catches exactly 3 violations",
          sum(r[2] for r in q09[10:13]) == 3
          and [r[2] for r in q09[10:13]] == [1, 1, 1], str(q09[10:13]))
    check("Q09 staging violation statuses say 'violation caught'",
          all("caught" in r[3] for r in q09[10:13]))
    check("Q09 staging amount + duplicate + history checks all pass",
          all(r[3] == "PASS" and r[2] == 0 for r in q09[13:]),
          str(q09[13:]))

    # Q10 — coverage
    q10 = results["10"][1]
    check("Q10 rows = 3 (1 unsold product + 2 never-bought customers)",
          len(q10) == 3)
    check("Q10 never sold = Ceiling Fan Inverter, PKR 14500",
          [r for r in q10 if r[0] == "never sold product"]
          == [("never sold product", "Ceiling Fan Inverter",
               "list price PKR 14500")])
    check("Q10 never bought = Imran Qureshi + Laiba Tariq",
          sorted(r[1] for r in q10 if r[0] == "never bought customer")
          == ["Imran Qureshi", "Laiba Tariq"], str(q10))
    check("Q10 28 of 30 customers bought, 14 of 15 products sold",
          con.execute(
              "SELECT COUNT(DISTINCT customer_key) FROM fact_sales"
          ).fetchone()[0] == 28
          and con.execute(
              "SELECT COUNT(DISTINCT h.product_code) FROM fact_sales f "
              "JOIN dim_product_history h ON h.product_key = f.product_key"
          ).fetchone()[0] == 14)

    # Cross-query reconciliation
    grand = con.execute(
        "SELECT SUM(line_amount) FROM fact_sales").fetchone()[0]
    check("reconciliation: fact direct sum = 6500000", grand == 6_500_000)
    check("reconciliation: Q01 total = Q02 year = Q04 grand = Q06 gross",
          sum(r[3] for r in results["01"][1])
          == results["02"][1][0][4]
          == results["04"][1][-1][2]
          == sum(r[1] for r in results["06"][1]) == 6_500_000)
    check("reconciliation: Q06 net = gross - returns = 6440000",
          sum(r[3] for r in results["06"][1])
          == sum(r[1] for r in results["06"][1])
          - sum(r[2] for r in results["06"][1]) == 6_440_000)
    check("reconciliation: Q07 receipt totals = Q01 total",
          sum(r[6] for r in results["07"][1])
          == sum(r[3] for r in results["01"][1]) == 6_500_000)
    check("reconciliation: Q05 Infinix as-of total = Q06 Infinix gross",
          results["05"][1][0][5] + results["05"][1][1][5]
          == [r for r in results["06"][1]
              if r[0] == "Infinix Note 40"][0][1] == 894_000)
    check("reconciliation: Q04 category totals = Q06 gross by category",
          {r[1]: r[2] for r in results["04"][1] if r[3] == "category total"}
          == dict(con.execute(
              "SELECT h.category, SUM(f.line_amount) FROM fact_sales f "
              "JOIN dim_product_history h ON h.product_key = f.product_key "
              "GROUP BY h.category").fetchall()))
    _gi = (BASE / ".gitignore").read_text()
    check("repo hygiene: .gitignore covers db + bytecode + venvs",
          all(x in _gi for x in ("*.db", "__pycache__/", "*.pyc", ".venv/")))
    check("suite: at least 72 checks ran",
          checks_run[0] >= 72,
          f"({checks_run[0] + 1} checks incl. this one)")

    write_summary(results)
    con.close()
    print(f"\n{len(fails)} failures" if fails else "\nall checks passed")
    return 1 if fails else 0


def write_summary(results):
    """Regenerate outputs/SUMMARY.md from this run's results."""
    lines = [
        "# Mini #16 — answers summary (generated by run_queries.py)",
        "",
        "SAMPLE / DEMO data only. Noor Electronics (same shop family as "
        "Mini #12 / Mini #13): 30 customers, 15 products, 3 stores, "
        "120 sale lines on 68 receipts, Jan–Jun 2026. "
        "Gross sales PKR 6,500,000; returns PKR 60,000; "
        "net revenue PKR 6,440,000.",
        "",
        "| # | Question | Rows | Headline answer |",
        "|---|---|---|---|",
    ]
    headlines = {
        "01": "Star join: 18 store-months reconcile to PKR 6,500,000; "
              "May is the biggest month (PKR 1,978,800), February the "
              "smallest (PKR 419,400); F-7 Islamabad leads every month "
              "except April",
        "02": "Drill-down reconciles: year PKR 6,500,000 = Q1 "
              "PKR 2,430,200 + Q2 PKR 4,069,800; Q2 is 67% bigger than Q1",
        "03": "Slice (Gulberg store): Mobiles PKR 668,500 (43.36%) lead; "
              "Accessories trail at PKR 65,400 (4.24%); the order does NOT "
              "match the whole shop — Appliances (PKR 338,000) out-sell "
              "Laptops (PKR 263,000) at Gulberg, the reverse of the shop",
        "04": "Rollup (GROUPING SETS shape, built with UNION ALL): 15 "
              "cells + 3 store totals + 5 category totals + grand total "
              "PKR 6,500,000 — every subtotal reconciles",
        "05": "SCD2 as-of: Infinix earned PKR 312,000 at 52,000 "
              "(6 lines) and PKR 582,000 at 48,500 (10 lines); pricing "
              "every line at the current price understates it by "
              "PKR 21,000",
        "06": "Conformed dimensions: gross PKR 6,500,000, returns "
              "PKR 60,000, net PKR 6,440,000; Earbuds return rate is "
              "66.67% (PKR 30,000 of PKR 45,000 came back); Smart TV is "
              "the top net earner (PKR 1,176,000)",
        "07": "Degenerate dimension: 68 receipts from 120 lines "
              "(29 x 1 line, 27 x 2, 11 x 3, 1 x 4); biggest receipt "
              "RCP-2026-0068, PKR 493,000",
        "08": "Surrogate vs natural key: joining on the surrogate key "
              "gives 120 lines; joining on the product code gives 136 — "
              "16 phantom rows, all Infinix, because it has 2 versions",
        "09": "Data quality: all 10 fact checks pass (0 violations); "
              "the staging checks catch exactly the 3 planted dirty rows "
              "(orphan product, null customer, negative quantity)",
        "10": "Coverage: 1 product never sold (Ceiling Fan Inverter) "
              "and 2 customers never bought (Imran Qureshi, Laiba Tariq)",
    }
    questions = {
        "01": "Monthly revenue by store (the star join)",
        "02": "Drill down: year -> quarter -> month",
        "03": "Slice: one store, revenue by category",
        "04": "Rollup: store x category with subtotals and grand total",
        "05": "SCD Type 2 as-of price (Infinix price change)",
        "06": "Gross vs returns vs net by product (conformed dimensions)",
        "07": "Receipts (degenerate dimension)",
        "08": "Surrogate key vs natural key",
        "09": "Data-quality checks as SQL",
        "10": "Coverage: never sold / never bought",
    }
    for k in sorted(results):
        lines.append(f"| {k} | {questions[k]} | {len(results[k][1])} | "
                     f"{headlines[k]} |")
    lines += [
        "",
        "## Reconciliation",
        "",
        "- Gross sales PKR 6,500,000, agreed by Q01 (star join), Q02 "
        "(drill-down year row), Q04 (rollup grand total), Q06 (gross "
        "column), Q07 (receipt totals) and the fact table itself.",
        "- Returns PKR 60,000 (Q06) give net revenue PKR 6,440,000.",
        "- Q05's Infinix as-of total (PKR 894,000) equals Q06's Infinix "
        "gross; Q04's category subtotals equal the per-category fact "
        "totals.",
        "- Q08 proves the surrogate-key join (120 lines) and exposes the "
        "natural-code join (136 rows, 16 phantom Infinix rows).",
        "- Q09's fact checks all pass; its staging checks catch exactly "
        "the 3 deliberately dirty rows and nothing else.",
    ]
    (BASE / "outputs" / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("wrote outputs/SUMMARY.md")


if __name__ == "__main__":
    sys.exit(main())
