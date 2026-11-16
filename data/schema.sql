-- Mini #16 — SQL Data Modelling & Star Schema Pack
-- SAMPLE / DEMO data only. Fictional shop Noor Electronics, fictional
-- people, fictional sales. Never claimed as real client or real
-- business data.
-- Star schema: one fact (fact_sales) at grain "one product sold on one
-- sale line", four dimensions, plus a second fact (fact_returns) sharing
-- the conformed product and date dimensions, and a staging table with
-- deliberately dirty rows for the data-quality query.
-- SQLite 3.8.3+. Run: sqlite3 demo.db < data/schema.sql
-- then: sqlite3 demo.db < data/seed.sql
-- (or just run: python3 run_queries.py)

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_returns;
DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS stg_sales_raw;
DROP TABLE IF EXISTS dim_product_history;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_store;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_date;

-- One row per calendar day. date_key is YYYYMMDD (an integer surrogate
-- that still reads as a date); the fact joins on it, never on raw text.
CREATE TABLE dim_date (
    date_key      INTEGER PRIMARY KEY,  -- YYYYMMDD, e.g. 20260115
    full_date     TEXT NOT NULL,        -- ISO date YYYY-MM-DD
    year          INTEGER NOT NULL,
    quarter       INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month         INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name    TEXT NOT NULL,
    day_of_month  INTEGER NOT NULL,
    day_of_week   TEXT NOT NULL,
    is_weekend    INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

-- One row per customer. customer_key is the surrogate key the fact
-- uses; customer_code is the natural key from the source system.
CREATE TABLE dim_customer (
    customer_key  INTEGER PRIMARY KEY,
    customer_code TEXT NOT NULL UNIQUE,  -- CUST-001 .. CUST-030
    name          TEXT NOT NULL,
    city          TEXT NOT NULL,
    signup_date   TEXT NOT NULL
);

-- Current snapshot: exactly one row per product, holding today's price.
-- Type 1: a price correction here overwrites history (see DESIGN.md).
CREATE TABLE dim_product (
    product_key   INTEGER PRIMARY KEY,
    product_code  TEXT NOT NULL UNIQUE,  -- PRD-01 .. PRD-15
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,  -- Mobiles / Laptops / Audio / Accessories / Appliances
    current_price INTEGER NOT NULL CHECK (current_price > 0)  -- PKR
);

-- SCD Type 2 history: one row per price version. The fact joins to
-- THIS table (on product_key), so every sale keeps the price that was
-- valid on its sale date. valid_to '9999-12-31' + is_current = 1 marks
-- the open version. Only PRD-02 has two versions in this demo.
CREATE TABLE dim_product_history (
    product_key   INTEGER PRIMARY KEY,
    product_code  TEXT NOT NULL,  -- NOT unique here: one code, many versions
    name          TEXT NOT NULL,
    category      TEXT NOT NULL,
    unit_price    INTEGER NOT NULL CHECK (unit_price > 0),  -- PKR, price in force
    valid_from    TEXT NOT NULL,  -- ISO date, inclusive
    valid_to      TEXT NOT NULL,  -- ISO date, inclusive; '9999-12-31' = still current
    is_current    INTEGER NOT NULL CHECK (is_current IN (0, 1))
);

CREATE TABLE dim_store (
    store_key     INTEGER PRIMARY KEY,
    store_code    TEXT NOT NULL UNIQUE,  -- STR-01 .. STR-03
    store_name    TEXT NOT NULL,
    city          TEXT NOT NULL
);

-- GRAIN: one row = one product sold on one line of one receipt.
-- receipt_no is a DEGENERATE dimension: it lives on the fact because
-- it has no attributes of its own and no dimension table is needed.
-- unit_price is the price actually charged (the SCD2 as-of price);
-- line_amount is always quantity * unit_price (enforced below).
CREATE TABLE fact_sales (
    sale_key      INTEGER PRIMARY KEY,
    receipt_no    TEXT NOT NULL,  -- degenerate dimension, e.g. RCP-2026-0001
    date_key      INTEGER NOT NULL REFERENCES dim_date (date_key),
    customer_key  INTEGER NOT NULL REFERENCES dim_customer (customer_key),
    product_key   INTEGER NOT NULL REFERENCES dim_product_history (product_key),
    store_key     INTEGER NOT NULL REFERENCES dim_store (store_key),
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    unit_price    INTEGER NOT NULL CHECK (unit_price > 0),  -- PKR
    line_amount   INTEGER NOT NULL CHECK (line_amount = quantity * unit_price)
);

-- Second fact sharing the CONFORMED dimensions dim_date and
-- dim_product_history, so sales and returns join on the same keys.
-- sale_key ties a return back to the exact sale line it reverses.
CREATE TABLE fact_returns (
    return_key    INTEGER PRIMARY KEY,
    sale_key      INTEGER NOT NULL REFERENCES fact_sales (sale_key),
    date_key      INTEGER NOT NULL REFERENCES dim_date (date_key),
    product_key   INTEGER NOT NULL REFERENCES dim_product_history (product_key),
    quantity      INTEGER NOT NULL CHECK (quantity > 0),
    return_amount INTEGER NOT NULL CHECK (return_amount > 0),  -- PKR
    reason        TEXT NOT NULL
);

-- Raw staging as it arrives from the till: no foreign keys, no checks.
-- Three of its six rows are deliberately dirty (orphan product code,
-- null customer, negative quantity) for query 09 to catch.
CREATE TABLE stg_sales_raw (
    staging_id    INTEGER PRIMARY KEY,
    receipt_no    TEXT,
    sale_date     TEXT,
    customer_code TEXT,
    product_code  TEXT,
    quantity      INTEGER,
    unit_price    INTEGER,
    line_amount   INTEGER
);
