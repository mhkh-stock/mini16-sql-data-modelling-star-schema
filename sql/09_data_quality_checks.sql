-- 09 — Data-quality checks as SQL
-- Business question: is the star schema actually clean — and does the
-- same check catch dirty rows when they exist?
-- The pattern to learn: every quality rule is a query that returns the
-- number of rows breaking it. Zero is the pass mark. The fact table
-- must pass all ten of its checks; the staging table is the control
-- group — three of its six rows are deliberately dirty (orphan product
-- code PRD-99, a null customer, a negative quantity), so the same
-- style of check must find exactly those three violations and nothing
-- else. A check that never fires on dirty data is not a check.
-- Finding: 16 rows. All 10 fact checks pass (0 violations). The
-- staging checks find exactly 3 violations: 1 orphan product, 1 null
-- customer, 1 negative quantity. Staging amounts are internally
-- consistent (even the negative row: -2 x 9,500 = -19,000), so the
-- amount check passes — the dirt is in the keys and the sign, not the
-- arithmetic.
SELECT 'fact: orphan product_key' AS check_name, 'fact_sales' AS table_checked,
       COUNT(*) AS violations,
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM fact_sales AS f
LEFT JOIN dim_product_history AS h ON h.product_key = f.product_key
WHERE h.product_key IS NULL
UNION ALL
SELECT 'fact: orphan customer_key', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales AS f
LEFT JOIN dim_customer AS c ON c.customer_key = f.customer_key
WHERE c.customer_key IS NULL
UNION ALL
SELECT 'fact: orphan date_key', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales AS f
LEFT JOIN dim_date AS d ON d.date_key = f.date_key
WHERE d.date_key IS NULL
UNION ALL
SELECT 'fact: orphan store_key', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales AS f
LEFT JOIN dim_store AS s ON s.store_key = f.store_key
WHERE s.store_key IS NULL
UNION ALL
SELECT 'fact: null key in any of the four FK columns', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales
WHERE date_key IS NULL OR customer_key IS NULL
   OR product_key IS NULL OR store_key IS NULL
UNION ALL
SELECT 'fact: negative quantity or amount', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales
WHERE quantity <= 0 OR unit_price <= 0 OR line_amount <= 0
UNION ALL
SELECT 'fact: line_amount != quantity * unit_price', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales
WHERE line_amount != quantity * unit_price
UNION ALL
SELECT 'fact: unit_price != SCD2 as-of price', 'fact_sales', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_sales AS f
JOIN dim_product_history AS h ON h.product_key = f.product_key
WHERE f.unit_price != h.unit_price
UNION ALL
SELECT 'returns: orphan sale_key', 'fact_returns', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_returns AS fr
LEFT JOIN fact_sales AS f ON f.sale_key = fr.sale_key
WHERE f.sale_key IS NULL
UNION ALL
SELECT 'returns: return_amount exceeds original line_amount', 'fact_returns', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_returns AS fr
JOIN fact_sales AS f ON f.sale_key = fr.sale_key
WHERE fr.return_amount > f.line_amount
UNION ALL
SELECT 'staging: orphan product_code', 'stg_sales_raw', COUNT(*),
       CASE WHEN COUNT(*) = 1 THEN 'PASS (violation caught)' ELSE 'FAIL' END
FROM stg_sales_raw AS s
LEFT JOIN dim_product AS p ON p.product_code = s.product_code
WHERE s.product_code IS NOT NULL AND p.product_code IS NULL
UNION ALL
SELECT 'staging: null customer_code', 'stg_sales_raw', COUNT(*),
       CASE WHEN COUNT(*) = 1 THEN 'PASS (violation caught)' ELSE 'FAIL' END
FROM stg_sales_raw
WHERE customer_code IS NULL
UNION ALL
SELECT 'staging: negative quantity or amount', 'stg_sales_raw', COUNT(*),
       CASE WHEN COUNT(*) = 1 THEN 'PASS (violation caught)' ELSE 'FAIL' END
FROM stg_sales_raw
WHERE quantity <= 0 OR line_amount <= 0
UNION ALL
SELECT 'staging: line_amount != quantity * unit_price', 'stg_sales_raw', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_sales_raw
WHERE line_amount != quantity * unit_price
UNION ALL
SELECT 'staging: duplicate receipt_no', 'stg_sales_raw', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (SELECT receipt_no FROM stg_sales_raw
      GROUP BY receipt_no HAVING COUNT(*) > 1)
UNION ALL
SELECT 'history: overlapping price versions per product', 'dim_product_history', COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM dim_product_history AS a
JOIN dim_product_history AS b
  ON b.product_code = a.product_code
 AND b.product_key > a.product_key
 AND a.valid_from <= b.valid_to
 AND b.valid_from <= a.valid_to;
