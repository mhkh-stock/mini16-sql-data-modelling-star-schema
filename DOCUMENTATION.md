# Mini #16 — SQL Data Modelling & Star Schema Pack — Full Documentation

I am Muhammad Hashir. I built this project as the fifth pack in my SQL series. The earlier packs taught query
techniques. This pack teaches the thing those queries sit on: how to model the data.

All data in this project is SAMPLE / DEMO data. The shop, Noor Electronics, is fictional. The customers, products,
stores, and sales are fictional too. I do not claim any of it as real client data or real business data.

## 1. Overview

My SQL series builds up in steps. Mini #1 covered window functions. Mini #3 covered CTEs and joins. Mini #10 covered
subqueries and EXISTS. Mini #15 covered advanced patterns. This pack, Mini #16, steps back from query tricks and
teaches data modelling: a star schema, built from a written grain statement.

The model is for a small electronics shop with three stores. It has two fact tables, sales and returns. It has four
dimensions: date, customer, product, and store. The product dimension exists in two forms: a current snapshot, and a
history table that keeps price versions. One price change in the data makes that history necessary.

Ten queries teach ten modelling ideas, one per file:

- The star join: facts hold keys and numbers, dimensions hold labels.
- Drill-down: the same measure at year, quarter, and month grain.
- Slice: filter on a dimension attribute, measure unchanged.
- Rollup: cells, subtotals, and grand total in one result.
- SCD Type 2 as-of: each sale keeps the price valid on its date.
- Conformed dimensions: two facts share dimensions, so they join.
- Degenerate dimension: a dimension with no table lives on the fact.
- Surrogate versus natural key: the key picks one version, the code picks the product.
- Data-quality checks as SQL: every rule is a query, zero is the pass mark.
- Coverage from dimensions: dimensions define the universe, facts only what happened.

The headline numbers are:

| Measure | Value |
|---|---|
| Customers | 30 (28 bought, 2 never bought) |
| Products | 15 (14 sold, 1 never sold) |
| Stores | 3 |
| Sale lines | 120, on 68 receipts |
| Returns | 8 |
| Period | January to June 2026 |
| Gross sales | PKR 6,500,000 |
| Returns value | PKR 60,000 |
| Net revenue | PKR 6,440,000 |
| Queries | 10, one modelling idea per file |
| Verification checks | 74, all passing |

The engine is SQLite. The schema needs SQLite 3.8.3 or newer. I verified the pack on SQLite 3.45.1 with Python 3.12.3.
Only the Python standard library is used.

A design document, `data/DESIGN.md`, explains every modelling choice and why I made it. This documentation covers the
whole project. The design document goes deeper on the schema decisions alone.

## 2. Business problem

A shop's raw till data answers almost nothing directly. Rows arrive with codes instead of names. Prices change over
time. Returns sit in a separate list. Some customers never buy. Some products never sell. Before any question can be
answered, the data needs a shape.

The questions this pack answers are ordinary shop questions:

- How much did each store sell each month?
- How does revenue build up from the year down to each month?
- What does one store actually sell, category by category?
- What are the store and category subtotals, and the grand total?
- A phone changed price in April. How much did it earn at each price?
- After returns, which products actually made money?
- What does each receipt look like?
- Could the fact table join on the product code instead of a key?
- Is the data actually clean? What breaks, and where?
- What never sold, and who never bought?

Each question is easy once the model is right, and painful or wrong when the model is wrong. Join sales to today's
price list and April's price change silently rewrites January's revenue. Join on the product code and one product's
sales double. Ask the fact table what never sold and it cannot answer, because the fact only contains what did sell.

So the problem I set myself was this. Design the star schema properly, from a written grain statement. Load a
fictional shop into it. Then prove each modelling idea on the data, with numbers, instead of only describing it. Every
idea in this pack is demonstrated by a query whose output would break if the idea were ignored.

## 3. What it delivers

The project delivers a star schema, a generated seed dataset, ten SQL files, ten saved outputs, an answers summary, a
design document, and a runner script that rebuilds the database, runs every query, and asserts 74 checks.

Each query, its idea, and its verified headline answer:

| File | Idea | Verified answer |
|---|---|---|
| `01_star_join_monthly_revenue_by_store.sql` | Star join | 18 store-months sum to PKR 6,500,000. May biggest, February smallest. |
| `02_drill_down_year_quarter_month.sql` | Drill-down | 9 rows. Year PKR 6,500,000 = Q1 PKR 2,430,200 + Q2 PKR 4,069,800. |
| `03_slice_by_dimension_lahore_category.sql` | Slice | 5 categories at Gulberg sum to PKR 1,541,900. Mobiles lead at 43.36%. |
| `04_rollup_grouping_sets_equivalent.sql` | Rollup | 24 rows. Cells, store totals, category totals, and grand total all reconcile. |
| `05_scd2_as_of_price_infinix.sql` | SCD Type 2 | Infinix: PKR 312,000 at the old price, PKR 582,000 at the new price. |
| `06_conformed_dimensions_sales_vs_returns.sql` | Conformed dimensions | 15 products. Gross PKR 6,500,000, returns PKR 60,000, net PKR 6,440,000. |
| `07_degenerate_dimension_receipts.sql` | Degenerate dimension | 68 receipts from 120 lines. Biggest receipt PKR 493,000. |
| `08_surrogate_vs_natural_key.sql` | Surrogate key | Surrogate join gives 120 lines. Natural-code join gives 136 rows. |
| `09_data_quality_checks.sql` | Quality checks | 16 checks. All fact checks pass. Staging catches 3 planted dirty rows. |
| `10_coverage_never_sold_never_bought.sql` | Coverage | 3 rows. One product never sold. Two customers never bought. |

Every SQL file opens with a comment block. The comment states the business question, explains the modelling idea in
plain words, and states the finding.

The saved outputs in `outputs/` are CSV files, one per query, with a header row. `outputs/SUMMARY.md` collects the ten
headline answers with a reconciliation section. The runner regenerates all of them on every run.

## 4. Data

The data is SAMPLE / DEMO data. The shop is Noor Electronics, the same fictional shop family as Mini #12 and Mini #13.
The dictionary is in `data/README.md`. The design reasoning is in `data/DESIGN.md`.

The seed data is generated, not typed by hand. `src/generate_seed.py` builds `data/seed.sql` from a fixed random seed,
464. It searches seeds until every design target holds, then writes the file. Re-running it reproduces the same seed
file, byte for byte. I verified that from a clean copy.

The design targets matter. Gross sales are exactly PKR 6,500,000. Returns are exactly PKR 60,000. The last receipt's
four lines are found by an exact subset-sum search, so no price is ever fudged to reach the round total. Every line's
price equals the price in force on its sale date.

There are eight tables. The schema is in `data/schema.sql`. The built database, `data/demo.db`, is not shipped in the
repo. The runner rebuilds it, and `.gitignore` keeps it out.

### dim_date — 181 rows

One row per calendar day, 2026-01-01 to 2026-06-30. Columns: `date_key` (primary key, a YYYYMMDD integer such as
20260115), `full_date` as ISO text, `year`, `quarter`, `month`, `month_name`, `day_of_month`, `day_of_week`, and
`is_weekend` as 0 or 1. Fifty-two of the 181 days are weekend days.

The fact joins on `date_key`, never on raw date text. The integer still reads as a date and sorts as a date.

### dim_customer — 30 rows

One row per customer. Columns: `customer_key` (surrogate primary key, 1 to 30), `customer_code` (natural key, CUST-001
to CUST-030, unique), `name`, `city`, and `signup_date`.

Customers live in 8 cities. Lahore has 8. Islamabad and Karachi have 5 each. Faisalabad, Multan, and Peshawar have 3
each. Rawalpindi has 2. Quetta has 1.

Two customers never bought. Imran Qureshi of Quetta and Laiba Tariq of Lahore. They exist only in this dimension. That
is the point of query 10.

### dim_product — 15 rows

The current snapshot. One row per product, holding today's price. Columns: `product_key` (primary key, 1 to 15),
`product_code` (natural key, PRD-01 to PRD-15, unique), `name`, `category`, and `current_price` in PKR.

There are 5 categories. Mobiles, Laptops, Audio, Accessories, and Appliances have 3 products each.

This table is the Type 1 view. A price correction here overwrites history. It is right for corrections and wrong for
real price changes. Query 05 shows the money difference.

### dim_product_history — 16 rows

The SCD Type 2 history. One row per price version. Columns: `product_key` (surrogate primary key, the key the fact
joins on), `product_code` (not unique here), `name`, `category`, `unit_price`, `valid_from`, `valid_to`, and
`is_current`.

Fifteen products need 16 rows because one product changed price. The Infinix Note 40, PRD-02, cost PKR 52,000 from
2026-01-01 to 2026-03-31. From 2026-04-01 it costs PKR 48,500. The open version has `valid_to` 9999-12-31 and
`is_current` 1. Every other product has one version, valid from 2026-01-01.

The fact joins to this table. So each sale keeps the price that was valid on its sale date.

### dim_store — 3 rows

One row per store. Columns: `store_key` (primary key, 1 to 3), `store_code` (STR-01 to STR-03, unique), `store_name`,
and `city`. The stores are Noor Electronics Gulberg in Lahore, Saddar in Karachi, and F-7 in Islamabad.

### fact_sales — 120 rows

The main fact. Its grain is stated in one sentence: one row is one product sold on one line of one receipt, at one
store, on one date.

Columns: `sale_key` (primary key, 1 to 120), `receipt_no`, `date_key`, `customer_key`, `product_key`, `store_key`,
`quantity`, `unit_price`, and `line_amount`. The four keys point at the date, customer, product history, and store
dimensions.

`receipt_no` is the degenerate dimension. It runs RCP-2026-0001 to RCP-2026-0068. It has no attributes of its own, so
it lives on the fact.

Quantity runs from 1 to 3 per line. The 120 lines carry 148 units. `line_amount` always equals `quantity *
unit_price`. A check constraint enforces that, so the rule does not depend on trust.

Sales run from 2026-01-06 to 2026-06-26. Average line value is PKR 54,166.67. Average receipt value is PKR 95,588.24.

### fact_returns — 8 rows

The second fact. Columns: `return_key` (primary key, 1 to 8), `sale_key` pointing at the exact sale line reversed,
`date_key`, `product_key`, `quantity`, `return_amount`, and `reason`.

It shares the date and product history dimensions with `fact_sales`. Those shared tables are the conformed dimensions.
The `sale_key` tie means a return can never exceed its original line. Query 09 checks that.

Only 3 products were returned. Wireless Earbuds Pro returned PKR 30,000. USB-C Hub 7-in-1 returned PKR 20,400.
Wireless Mouse returned PKR 9,600. Reasons across the 8 returns: Defective unit twice, Wrong item delivered twice,
Changed mind twice, Damaged in transit once, and Late delivery once.

### stg_sales_raw — 6 rows

Raw staging, as rows arrive from the till. No foreign keys, no checks. Columns are the till's own codes and values:
receipt number, sale date, customer code, product code, quantity, unit price, and line amount.

Three rows are clean. Three are deliberately dirty. Staging row 4 has an orphan product code, PRD-99, which does not
exist. Row 5 has a null customer code. Row 6 has a negative quantity, minus 2, and a negative amount, minus PKR
19,000.

The dirty rows exist so query 09 has something real to catch. A check that never fires on dirty data is not a check.

### Totals the whole pack reconciles to

- Gross sales: PKR 6,500,000 on 120 lines. Returns PKR 60,000. Net PKR 6,440,000.
- Monthly revenue: Jan PKR 868,400, Feb PKR 419,400, Mar PKR 1,142,400, Apr PKR 1,172,600, May PKR 1,978,800, Jun PKR
  918,400.
- Quarters: Q1 PKR 2,430,200, Q2 PKR 4,069,800.
- Stores: F-7 Islamabad PKR 3,384,600 on 55 lines, Saddar Karachi PKR 1,573,500 on 32 lines, Gulberg Lahore PKR
  1,541,900 on 33 lines.
- Categories: Mobiles PKR 2,153,000 on 36 lines, Laptops PKR 2,096,000 on 14 lines, Appliances PKR 1,374,000 on 21
  lines, Audio PKR 637,000 on 21 lines, Accessories PKR 240,000 on 28 lines.
- Top products by gross: 43-inch Smart TV PKR 1,176,000, Dell Inspiron 15 PKR 990,000, Infinix Note 40 PKR 894,000, HP
  15 Laptop PKR 870,000, Samsung Galaxy A55 PKR 765,000. Ceiling Fan Inverter never sold, PKR 0.

## 5. Architecture / pipeline

The pipeline has two stages. Generation builds the seed. The runner builds the database, runs the queries, and checks
everything.

```text
src/generate_seed.py  ->  data/seed.sql   (fixed seed 464)
data/schema.sql + data/seed.sql
        |
        v
run_queries.py  ->  builds data/demo.db
        |
        v
sql/01..10  ->  outputs/*.csv  (one CSV per query)
        |
        v
74 checks  ->  outputs/SUMMARY.md
```

`src/generate_seed.py` searches random seeds from 16 upward. For each seed it builds 116 sale lines, then finds a
final 4-line receipt that brings gross sales to exactly PKR 6,500,000. It validates the design targets: 18 store-month
cells all have sales, the Infinix has lines on both sides of its price change, every category has at least 5 lines,
exactly 28 customers bought, and exactly one product never sold. It then finds 8 returns totalling exactly PKR 60,000
by dynamic programming. Seed 464 is the first seed that satisfies everything. The generator is deterministic. Re-
running it writes the same `data/seed.sql`.

Day to day, only the runner is needed. `run_queries.py` does this:

1. It deletes `data/demo.db` if it exists. Every run starts clean.
2. It creates the database from `data/schema.sql`, then loads `data/seed.sql`.
3. It checks the base counts for all eight tables.
4. It checks that `.gitignore` ignores the built database, with no exception lines.
5. It runs every file in `sql/`, in filename order, writing each result to `outputs/` as a CSV with a header row.
6. It asserts the checks for each query. Every check prints PASS or FAIL, with the actual value beside it.
7. It asserts the cross-query reconciliation and a suite-size floor.
8. It writes `outputs/SUMMARY.md` from the run's own results.
9. It exits with code 1 if any check failed, and 0 if all passed.

There is no server and no external service. The pack runs offline.

## 6. Database design

This is the heart of the pack. The full reasoning is in `data/DESIGN.md`. This section states the design and the rules
the schema enforces.

### The grain statement

One row of `fact_sales` is one product sold on one line of one receipt, at one store, on one date. That sentence is
the whole design. Everything else follows from it.

A receipt with 3 products is 3 fact rows, never 1 row with 3 product columns. That is why `receipt_no` repeats across
rows. `quantity` and `line_amount` are the only measures. Everything else on the fact is a foreign key.

If a future question cannot be answered at this grain, it is answered by grouping the fact. The grain never changes to
suit a question. Query 07 is the example: grouping by `receipt_no` turns 120 lines back into 68 receipts.

### Facts and dimensions

| Table | Kind | Rows | What it answers |
|---|---|---|---|
| `fact_sales` | Fact | 120 | How much? |
| `fact_returns` | Fact | 8 | How much came back? |
| `dim_date` | Dimension | 181 | When? |
| `dim_customer` | Dimension | 30 | Who? |
| `dim_product` | Dimension, snapshot | 15 | What, today? |
| `dim_product_history` | Dimension, SCD2 | 16 | What, at the time? |
| `dim_store` | Dimension | 3 | Where? |
| `stg_sales_raw` | Staging | 6 | What arrived dirty? |

Rules the schema enforces:

- Facts hold keys and numbers only. No names and no date text on the fact. `date_key` is the only date the fact knows.
- Dimensions never join to each other. Every query joins dimensions to the fact. That is the star shape.
- Dimensions define the universe. The customers who never bought and the product that never sold exist only in
  dimensions.
- Foreign keys are declared on both facts. The schema turns on `PRAGMA foreign_keys`.
- Check constraints guard the values: prices and quantities above zero, quarter between 1 and 4, month between 1 and
  12, `is_weekend` and `is_current` only 0 or 1, and `line_amount = quantity * unit_price`.

### Type 1 versus Type 2

The Infinix price change forces one decision. Type 1 overwrites the price in place. History is lost, and every old
sale is silently repriced. That is what `dim_product` does. Type 2 keeps both rows, each with a validity window. That
is what `dim_product_history` does.

The choice matters in money. Six Infinix lines sold before the change at PKR 52,000. Repricing them at PKR 48,500
understates Infinix revenue by PKR 21,000. Query 05 shows both numbers side by side.

History rules: the open version has `valid_to` 9999-12-31 and `is_current` 1. Versions for one product never overlap.
Query 09 checks the overlap rule. The natural code is not unique in the history table. One code, many versions. That
is exactly why the fact must not join on it. Query 08 demonstrates the damage.

`dim_product` and `dim_product_history` overlap by design. The snapshot is the Type 1 view. The history is the Type 2
view. The fact joins to the history.

### Conformed dimensions

`fact_sales` and `fact_returns` share `dim_date` and `dim_product_history`. Same tables, same keys. Those are
conformed dimensions, and they make query 06 possible. Gross and returns sit side by side per product with no mapping
table, because both facts speak the same product language.

If the shop added a third fact tomorrow, it would reuse the same dimensions. Every existing report would still
reconcile.

### Surrogate keys

Every dimension has an integer surrogate key. The fact joins on those, never on business codes. Three reasons, in
order of importance:

1. History needs them. One product code has two versions. Only the surrogate key picks one version.
2. Stability. If the shop renames a product code, no fact row changes. Only the dimension row changes.
3. Performance. Integer joins are cheaper than text joins. `date_key` sorts as a date while staying an integer.

Natural keys such as CUST-001, PRD-02, and STR-01 are kept as attributes. Humans and source systems identify rows by
them. They are never join keys. Natural keys are unique where they should be: customer code, snapshot product code,
and store code all carry a unique constraint.

### Degenerate dimension

`receipt_no` has no attributes of its own. No receipt table, no receipt description. So it lives directly on the fact.
That is a degenerate dimension: a dimension that never got a table because it has nothing to say beyond its own value.

### What the schema deliberately does not do

- No snowflaking. `category` lives on the product dimension instead of in a separate category table. One extra join
  would buy nothing at this size.
- No junk dimension. There is no flag column to group, so none is invented.
- No Type 3 previous-value column. One price change exists, and Type 2 keeps the full history.
- No bridge tables. No many-to-many relationship exists in the data.
- No extra indexes. With 120 fact rows, every query is instant without them.

## 7. Transformation & analysis logic

This section explains each query. The order matches the file numbers. For each one I state the idea, how it works, and
what it found.

### Query 01 — Monthly revenue by store, the star join

The fact holds only keys and numbers. Every readable label comes from a dimension. So this query is two joins, fact to
date and fact to store, and one `GROUP BY`. The fact answers how much. The dimensions answer when and where.

The month label comes from the first six digits of `date_key`. The store name comes from `dim_store`. Lines and
revenue are counted and summed per store-month.

The result is 18 rows: 6 months times 3 stores. Every cell has sales. That was a design target of the generator, so
the grid has no holes. All 18 cells sum to PKR 6,500,000, and the lines sum to 120.

May 2026 is the biggest month at PKR 1,978,800, on 35 lines. February is the smallest at PKR 419,400, on 10 lines. The
F-7 Islamabad store leads every month except April. In April, Gulberg leads with PKR 641,600. In May, F-7 alone sold
PKR 1,474,400.

The runner also checks the query text itself. It asserts the file contains exactly 2 joins. The star shape is part of
the lesson, so the check protects it.

One honest detail: the query joins `dim_date` but takes the month from `date_key` digits, not from the dimension's
month columns. The join still proves every fact date exists in the dimension. A stricter version would group by the
dimension's year and month. Section 12 notes this.

### Query 02 — Drill-down, year to quarter to month

A drill-down is the same aggregation at three grains. The year row, the quarter rows, and the month rows all come from
the same fact. So they must reconcile. Months sum to quarters. Quarters sum to the year.

The query stacks three grouped queries with `UNION ALL`. A level column says which grain each row belongs to. A sort
key keeps the levels in reading order: year, quarters, then months.

The result is 9 rows. The year row is 120 lines and PKR 6,500,000. Q1 is 51 lines and PKR 2,430,200. Q2 is 69 lines
and PKR 4,069,800. Q2 is 67.47% bigger than Q1. May alone, PKR 1,978,800, beats January and February combined, PKR
1,287,800.

The data covers one year and two quarters. The drill-down shape is the lesson. On multi-year data the same three
levels hold, with more rows at each level.

### Query 03 — Slice, one store by category

A slice is a filter on a dimension attribute. Here the filter is the Gulberg store name. The fact and the measure are
unchanged. Slicing never rewrites the measure. It only narrows the rows the measure is computed over. The same query
slices any other store by changing one literal.

Category comes from the product history dimension. Each category row carries its share of the store total, computed
against a subquery for the Gulberg total.

The result is 5 rows summing to the Gulberg total, PKR 1,541,900. Mobiles lead with PKR 668,500, which is 43.36% of
the store, on 12 lines. Appliances are second at PKR 338,000, 21.92%. Laptops are third at PKR 263,000, 17.06%. Audio
is PKR 207,000, 13.42%. Accessories trail at PKR 65,400, 4.24%, on 8 lines.

The category order at Gulberg does not match the whole-shop order. Appliances out-sell Laptops at Gulberg. Across the
whole shop, Laptops at PKR 2,096,000 beat Appliances at PKR 1,374,000. A slice can differ from the whole. That is
exactly why you slice.

The shares sum to 100.00%. The runner asserts that, and asserts both category orders.

### Query 04 — Rollup, store by category with subtotals

A rollup answers four questions at once. Each store-category cell. Each store total. Each category total. The grand
total.

In databases with `GROUPING SETS`, that is one `GROUP BY` clause. SQLite does not support that syntax. It has no
`ROLLUP` either. So the four groupings are stacked with `UNION ALL`. A level column says which grouping each row came
from. The header comment shows the `GROUPING SETS` syntax being replaced. The numbers are identical either way. Only
the spelling differs.

The result is 24 rows: 15 cells, 3 store totals, 5 category totals, and 1 grand total. Every level reconciles. The 15
cells sum to PKR 6,500,000. The store totals sum to PKR 6,500,000. The category totals sum to PKR 6,500,000.

The biggest cell is F-7 Laptops at PKR 1,240,000. The smallest cell is Gulberg Accessories at PKR 65,400. Every store
sold every category, so all 15 cells exist. On data with a missing combination, that cell would simply not appear. A
reader who needs explicit zero cells would left-join a store-category grid onto the result.

### Query 05 — SCD Type 2 as-of price, the Infinix

The fact joins to `dim_product_history` on the surrogate key. So each sale line keeps the price version valid on its
sale date. That is the as-of price.

The query returns three rows. Version 1, PKR 52,000, valid January to March: 6 lines, 6 units, PKR 312,000. Version 2,
PKR 48,500, valid from April: 10 lines, 12 units, PKR 582,000. The as-of total is PKR 894,000.

The third row is the trap, labelled WRONG in the output. It prices all 18 units at the current price, PKR 48,500. That
gives PKR 873,000. It understates Infinix revenue by PKR 21,000, which is 6 pre-April units times the PKR 3,500 price
drop. That is what a Type 1 overwrite does to history. The row is deliberately wrong. It is the trap the query exists
to expose.

Note the units. Version 1 sold 6 units on 6 lines. Version 2 sold 12 units on 10 lines. The gap is 6 units, not 6
lines by luck. The runner asserts the gap arithmetic directly.

### Query 06 — Conformed dimensions, gross versus returns versus net

Two facts share the same dimensions. Because both join to the same product key, gross and returns can sit side by side
per product, with no mapping table.

The query starts from the product snapshot, so every product appears, even the unsold one. Gross is aggregated from
`fact_sales` by product code, through the history table, so both Infinix versions land in one product row. Returns are
aggregated the same way from `fact_returns`. Left joins and `COALESCE` turn missing sides into zeros. Net is gross
minus returns. Return rate is returns over gross, and null when gross is zero.

The result is 15 rows. Gross sums to PKR 6,500,000. Returns sum to PKR 60,000. Net sums to PKR 6,440,000. The 43-inch
Smart TV is the top net earner at PKR 1,176,000, with no returns.

Only 3 products were ever returned. Wireless Earbuds Pro is the warning. PKR 30,000 of its PKR 45,000 gross came back.
That is a 66.67% return rate, and only PKR 15,000 net. USB-C Hub 7-in-1 returned PKR 20,400 of PKR 74,800, a 27.27%
rate. Wireless Mouse returned PKR 9,600 of PKR 51,200, an 18.75% rate.

The Ceiling Fan Inverter shows 0 gross, 0 returns, 0 net, and a null return rate. Null is correct. A rate over zero
sales is undefined, not zero percent.

### Query 07 — Degenerate dimension, receipts

`receipt_no` lives on the fact. Grouping by it works exactly like grouping by any dimension. It turns 120 sale lines
back into the 68 receipts customers walked out with.

Each receipt row shows its date, store, customer, line count, distinct product count, and total. Results are ordered
by receipt total, biggest first.

The size mix is 29 receipts with 1 line, 27 with 2 lines, 11 with 3 lines, and 1 with 4 lines. That adds to 68
receipts and 120 lines. Receipt totals sum back to PKR 6,500,000.

The biggest receipt is RCP-2026-0068: PKR 493,000, 4 lines, 4 distinct products, at F-7 on 2026-05-25, customer Maryam
Iqbal. It is the engineered final receipt from the generator. It is 24.91% of May's revenue, so May is the biggest
month partly because of it. The smallest receipt is PKR 3,200, one Wireless Mouse.

Distinct products can be fewer than lines. Two receipts in the top rows have 3 lines but only 2 distinct products,
because one product appears on two lines of the same receipt. The query reports both counts, so that case stays
visible.

The grouping includes store and customer beside the receipt number. In this data each receipt belongs to one store and
one customer, so the grouping returns one row per receipt. The runner asserts 68 rows. On till data where a receipt
number could repeat across stores, that grouping choice would matter, and it is the safer one.

### Query 08 — Surrogate key versus natural key

A natural key identifies the product. A surrogate key identifies one version of the product. The history table holds
two rows for PRD-02. Joining the fact on the product code alone matches every Infinix sale line twice. Sixteen lines
become 32 rows, and Infinix revenue doubles. Joining on the surrogate key matches each line exactly once.

The query proves this per product. For each of the 15 products it counts versions, lines via the surrogate key, rows
if joined on the natural code, and the phantom difference. The natural-code count is simulated honestly: fact to
history by key to recover the line's code, then history again by code. That is the join a code-only fact would have to
do. The file comment says so.

The result is 15 rows. Via surrogate keys the fact has 120 lines. Via the natural code it would have 136 rows. The 16
phantom rows are all Infinix. Every other product has one version and zero phantom rows. That is exactly why the bug
is easy to miss. The join looks right on 14 of 15 products.

### Query 09 — Data-quality checks as SQL

Every quality rule is a query that returns the number of rows breaking it. Zero is the pass mark. Sixteen checks are
stacked with `UNION ALL`, each with a name, the table checked, a violation count, and a status.

Ten checks guard the facts: orphan product, customer, date, and store keys; null keys; negative quantity or amount;
line amount not equal to quantity times price; unit price not equal to the SCD2 as-of price; orphan return sale keys;
and returns exceeding the original line amount. All ten pass with 0 violations.

Six checks cover staging and history. Three staging checks must catch exactly one violation each: the orphan PRD-99,
the null customer, and the negative quantity. Their status reads PASS, violation caught. The staging amount check
passes, because even the negative row is internally consistent: minus 2 times PKR 9,500 is minus PKR 19,000. The dirt
is in the keys and the sign, not the arithmetic. The duplicate receipt check passes. The history overlap check passes:
no product has overlapping price versions.

The staging table is the control group. The same style of check must find exactly the three planted violations and
nothing else. A check that never fires on dirty data is not a check.

### Query 10 — Coverage, never sold and never bought

Dimensions define the universe. A left join from a dimension to the fact, with a null filter, finds the members of
that universe with no facts at all. You cannot ask what never sold from the fact alone. The fact only contains what
did sell. Coverage questions always start from the dimension.

The result is 3 rows. One product never sold: Ceiling Fan Inverter, list price PKR 14,500, the only Appliances product
with zero lines. Two customers never bought: Imran Qureshi of Quetta, signed up 2025-06-02, and Laiba Tariq of Lahore,
signed up 2025-07-03. Twenty-eight of 30 customers bought. Fourteen of 15 products sold.

One latent detail: the never-sold branch joins through the history table. If a product with two price versions had
never sold, it would appear once per version. In this data the unsold product has one version, so the output is
correct. Section 12 records the point for a review pass.

## 8. Outputs

All outputs are in `outputs/`. They are regenerated on every run of `run_queries.py`. I do not edit them by hand.

| Output file | Rows | Contents |
|---|---|---|
| `01_star_join_monthly_revenue_by_store.csv` | 18 | Month, store, lines, revenue |
| `02_drill_down_year_quarter_month.csv` | 9 | Year, quarter, and month revenue levels |
| `03_slice_by_dimension_lahore_category.csv` | 5 | Gulberg revenue by category, with shares |
| `04_rollup_grouping_sets_equivalent.csv` | 24 | Cells, store totals, category totals, grand total |
| `05_scd2_as_of_price_infinix.csv` | 3 | Infinix revenue by price version, plus the wrong row |
| `06_conformed_dimensions_sales_vs_returns.csv` | 15 | Gross, returns, net, and return rate per product |
| `07_degenerate_dimension_receipts.csv` | 68 | One row per receipt, biggest first |
| `08_surrogate_vs_natural_key.csv` | 15 | Surrogate lines versus natural-code rows per product |
| `09_data_quality_checks.csv` | 16 | One row per quality check, with status |
| `10_coverage_never_sold_never_bought.csv` | 3 | Unsold product and never-bought customers |
| `SUMMARY.md` | — | Headline answers and reconciliation |

The CSV files have a header row. Null values print as empty fields. That shows in query 05, where the wrong-comparison
row has no validity dates, and in query 06, where the unsold product has an empty return rate.

`SUMMARY.md` is generated from the run's own results. Its row counts come from the query rows. Its headline numbers
are stated in the runner and asserted by the checks before the summary is written. If the data changed, the checks
would fail loudly where the expected values no longer hold.

## 9. Data-quality checks

Verification lives in two places, on purpose. Query 09 is data-quality checks as SQL, inside the model. The runner's
74 checks verify the whole pack from outside. Running the pack and checking the pack are the same command. All 74
checks pass.

The runner checks fall into groups:

- Base data: 181 dates, 30 customers, 15 products, 16 history rows, 3 stores, 120 fact lines, 8 returns, 6 staging
  rows.
- Housekeeping: `.gitignore` ignores the built database with no exception lines, and later covers bytecode and
  virtual-environment folders too.
- Every query returns at least 1 row, with row counts asserted per query.
- Query 01: 18 cells, revenue and lines sum correctly, monthly values match hand calculation, May biggest and February
  smallest, store totals exact, F-7 leads every month except April, and the query text has exactly 2 joins.
- Query 02: 9 rows, year row exact, quarters exact and summing to the year, months summing to the year, Q2 growth
  67.47%.
- Query 03: 5 rows, slice sums to the Gulberg total, top and bottom categories exact, shares sum to 100.00, Gulberg
  category order exact, and the order differs from the whole-shop order in the stated way.
- Query 04: 24 rows, grand total exact, store subtotals, category subtotals, and detail cells each sum to the grand
  total, category subtotals match hand calculation, store subtotals match query 01.
- Query 05: 3 rows, version lines, units, and revenue exact, as-of total PKR 894,000, current-price total PKR 873,000,
  gap PKR 21,000, and the gap arithmetic asserted.
- Query 06: 15 rows, gross, returns, and net sums exact, top net earner exact, Earbuds return rate 66.67%, only 3
  products returned, Ceiling Fan 0 / 0 / 0 with null rate.
- Query 07: 68 receipts, lines and totals sum correctly, top receipt exact including date, store, and customer, size
  mix 29 / 27 / 11 / 1, smallest receipt PKR 3,200.
- Query 08: 15 rows, surrogate lines sum to 120, natural rows sum to 136, 16 phantom rows all Infinix, the Infinix row
  exact, every other product one version and zero phantom rows.
- Query 09: 16 checks, all 10 fact and returns checks pass at 0, staging catches exactly 3 violations split 1 / 1 / 1
  with caught statuses, and the remaining staging and history checks pass.
- Query 10: 3 rows, unsold product exact with its list price, never-bought customers exact, and direct counts confirm
  28 buyers and 14 sold products.
- Reconciliation: the fact direct sum is PKR 6,500,000. Query 01 total, query 02 year, query 04 grand total, and query
  06 gross all equal it. Query 06 net equals gross minus returns. Query 07 receipt totals equal query 01. Query 05
  Infinix as-of total equals query 06 Infinix gross. Query 04 category totals equal per-category fact totals.
- A floor check asserts at least 72 checks ran, so checks can never silently go missing. The suite runs 74.

There is no file-inventory or file-count check in this suite. Adding this DOCUMENTATION.md does not break any check. I
ran the full suite with this file present, and all 74 checks still pass.

I also verified the pack two ways beyond the runner. A clean copy of the project, without the built database,
regenerated the seed with `src/generate_seed.py`, rebuilt, and passed all 74 checks with outputs identical to the
original. The seed regeneration printed seed 464, 120 lines, 68 receipts, and the exact gross, returns, and net
totals.

What the checks do not do: they do not test the SQL on any engine except SQLite. They do not test performance at
scale. They do not prove the business reading of the numbers. They prove the numbers, from the seed up.

## 10. How to run / reproduce

You need Python 3 with its standard `sqlite3` module. Nothing else. No packages to install.

1. Clone the repo and enter it: `git clone https://github.com/mhkh-stock/mini16-sql-data-modelling-star-schema` then
   `cd mini16-sql-data-modelling-star-schema`.
2. Run `python3 run_queries.py`. It builds `data/demo.db`, runs all 10 queries, writes `outputs/*.csv` and
   `outputs/SUMMARY.md`, and prints every check.
3. Confirm the last line says `all checks passed` and the exit code is 0.
4. Optional: run one query by hand, for example `sqlite3 -header -column data/demo.db <
   sql/05_scd2_as_of_price_infinix.sql`. This needs the `sqlite3` command-line tool. The pack itself does not.
5. Optional: rebuild the seed from scratch with `python3 src/generate_seed.py`, then repeat step 2. The generator is
   deterministic and writes the same `data/seed.sql`.

The built `data/demo.db` is not in the repo. Step 2 creates it. Deleting it and re-running gives the same outputs. I
verified that from a clean copy, including seed regeneration.

## 11. Results

These are the findings, stated plainly. All of them come from the verified outputs. The data is SAMPLE data, so the
findings describe the fictional shop. The modelling methods are the real product.

### One store carries the shop

F-7 Islamabad sold PKR 3,384,600. That is 52.07% of gross sales, more than the other two stores combined. Saddar
Karachi sold PKR 1,573,500. Gulberg Lahore sold PKR 1,541,900. F-7 also has the most lines, 55 of 120.

F-7 leads five of the six months. April is the exception. Gulberg sold PKR 641,600 in April while F-7 sold PKR
116,000. A manager reading only the shop total would miss that swap completely. The star join makes it one glance.

### The second quarter is much stronger

Q1 revenue is PKR 2,430,200. Q2 revenue is PKR 4,069,800, which is 67.47% higher. May is the peak month at PKR
1,978,800, about 30.44% of the half year. February is the weakest month at PKR 419,400.

May needs an honest footnote. Its biggest receipt, PKR 493,000, is 24.91% of the month. May is the biggest month
partly because of one large receipt. The drill-down shows the shape. The receipt query explains it.

### Categories are led by phones and laptops

Mobiles earned PKR 2,153,000 and Laptops PKR 2,096,000. Together they are about two-thirds of gross sales. Appliances
earned PKR 1,374,000, Audio PKR 637,000, and Accessories PKR 240,000.

Accessories sell often and earn little. They have 28 lines, the second-most of any category, but the lowest revenue.
Laptops are the opposite: 14 lines, the second-highest revenue. Line count and revenue tell different stories. The
model keeps both measures side by side.

### The Gulberg slice disagrees with the shop

At Gulberg, Mobiles lead with 43.36% of store revenue. Appliances beat Laptops there, PKR 338,000 to PKR 263,000.
Across the shop the order is reversed. A buying decision made from the shop total would stock Gulberg wrong. That is
the practical value of a slice.

### The price change is worth PKR 21,000 of history

The Infinix earned PKR 894,000 at the prices it actually sold at. Pricing every line at today's price gives PKR
873,000. The PKR 21,000 difference is small. The principle is not. Type 1 modelling rewrites history silently, and the
error grows with every price change and every old sale.

The natural-key join is the sharper warning. It invents 16 phantom rows and doubles Infinix lines from 16 to 32. It
looks correct on the other 14 products. Modelling mistakes hide exactly where the data has history.

### Returns are small, except for one product

Returns total PKR 60,000 against PKR 6,500,000 gross. Net revenue is PKR 6,440,000. At shop level, returns are under
1% of gross.

At product level, one product stands out. Wireless Earbuds Pro returned 66.67% of its gross. Only PKR 15,000 of its
PKR 45,000 stayed sold. The conformed dimensions put gross and returns in one row, so that warning cannot hide in a
separate report.

### Receipts are mostly small

Twenty-nine receipts have 1 line. Twenty-seven have 2 lines. Only 12 receipts have 3 or 4 lines. The average receipt
is PKR 95,588.24, but the biggest is PKR 493,000 and the smallest is PKR 3,200. The average alone describes almost no
real receipt. The degenerate dimension keeps every receipt visible.

### The model is clean, and the checks prove they can bite

All 10 fact checks pass with zero violations. The staging checks catch exactly the 3 planted dirty rows and nothing
else. Clean data passing is only half the proof. Dirty data being caught is the other half.

Coverage closes the loop. One product never sold and two customers never bought. A fact-only report would never
mention them. The dimensions keep them in view.

## 12. Limitations & honest notes

- SAMPLE / DEMO data only. Fictional shop, January to June 2026, 120 sale lines. The round totals, PKR 6,500,000 gross
  and PKR 60,000 returns, are engineered by the generator's exact search. No price was fudged to reach them, but real
  till data does not land on round numbers.
- SQLite only. The patterns transfer to other engines. Exact syntax does not. SQLite has no `GROUPING SETS` and no
  `ROLLUP`. Query 04 builds the rollup with `UNION ALL` and shows the syntax it replaces.
- One SCD2 event exists: one product, one price change, two versions. The schema supports a third version unchanged,
  but that case is not exercised by the data.
- `dim_product` and `dim_product_history` overlap by design. A reader must know which one a query should join. The
  fact joins to history. Query 06 starts from the snapshot for the product list and aggregates through history. Both
  choices are stated in the files.
- Query 01 joins `dim_date` but derives the month from `date_key` digits. The join validates the dates. Grouping by
  the dimension's year and month columns would be the stricter star pattern.
- Query 03 slices by store name, a text literal with an em dash. Slicing by store code or key would be safer against a
  rename. The file comment states the literal plainly.
- Query 04's rollup shows no explicit zero cells. Every store sold every category here, so all 15 cells exist. A
  missing combination would be absent, not zero.
- Query 05's third row is deliberately wrong and labelled WRONG. Anyone copying the output without the label would
  copy a trap. The label is part of the output on purpose.
- Query 07 groups by receipt number, store, and customer. That is safe here, where each receipt has one store and one
  customer. It also means a receipt number reused by two customers would correctly stay two receipts.
- Query 10's never-sold branch joins through the history table. A never-sold product with two price versions would
  appear twice. The unsold product here has one version, so the output is correct. I note it for a review pass.
- The generator has a latent weakness in its final-receipt search. Candidate lines carry their line total where a unit
  price is expected. With quantity 1, total and unit price are equal, and the shipped final receipt is all quantity 1.
  A winning combination with a higher quantity would fail the generator's own validation and be rejected, so no wrong
  seed can be written. The code should still be cleaned up in a review pass.
- Staging is a teaching table, not a loading pipeline. Nothing moves staging rows into the fact. The pack shows how to
  catch dirty rows. It does not build the loader that would reject or repair them.
- There are no costs, margins, taxes, discounts, or payment methods in this dataset. Revenue here is gross and net of
  returns only. Nothing in this pack speaks about profit.
- Customer signup dates are generated by a simple formula in the generator. They are plausible filler, not analysed
  anywhere. No query uses them except query 10's detail text.
- The checks assert expected values for this seed. They are regression checks. If the seed changes on purpose, the
  expected values must change with it, in the open.

- Fixed 2026-12-26 (testing cycle): query 10 groups by product, so a never-sold product with two price versions appears once. 74 checks pass.
## 13. File structure

```text
mini16-sql-data-modelling-star-schema/
├── README.md                 Project overview and query table
├── DOCUMENTATION.md          This full documentation
├── LICENSE                   Proprietary licence
├── .gitignore                Keeps data/demo.db out of the repo
├── run_queries.py            Builds the DB, runs queries, 74 checks
├── src/
│   └── generate_seed.py      Deterministic seed generator, seed 464
├── data/
│   ├── DESIGN.md             Modelling decisions and why
│   ├── README.md             Data dictionary
│   ├── schema.sql            Eight table definitions
│   ├── seed.sql              SAMPLE rows, generated
│   └── demo.db               Built locally, not in the repo
├── sql/
│   ├── 01_star_join_monthly_revenue_by_store.sql
│   ├── 02_drill_down_year_quarter_month.sql
│   ├── 03_slice_by_dimension_lahore_category.sql
│   ├── 04_rollup_grouping_sets_equivalent.sql
│   ├── 05_scd2_as_of_price_infinix.sql
│   ├── 06_conformed_dimensions_sales_vs_returns.sql
│   ├── 07_degenerate_dimension_receipts.sql
│   ├── 08_surrogate_vs_natural_key.sql
│   ├── 09_data_quality_checks.sql
│   └── 10_coverage_never_sold_never_bought.sql
└── outputs/
    ├── 01_star_join_monthly_revenue_by_store.csv
    ├── 02_drill_down_year_quarter_month.csv
    ├── 03_slice_by_dimension_lahore_category.csv
    ├── 04_rollup_grouping_sets_equivalent.csv
    ├── 05_scd2_as_of_price_infinix.csv
    ├── 06_conformed_dimensions_sales_vs_returns.csv
    ├── 07_degenerate_dimension_receipts.csv
    ├── 08_surrogate_vs_natural_key.csv
    ├── 09_data_quality_checks.csv
    ├── 10_coverage_never_sold_never_bought.csv
    └── SUMMARY.md            Headline answers and reconciliation
```

Every file listed above exists in the project, except `data/demo.db`, which is built locally by `run_queries.py` and
intentionally not shipped.

I am Muhammad Hashir. This pack is part of my Data Analyst portfolio. The shop is fictional. The star schema, the
grain statement, and the checks are the work I stand behind.