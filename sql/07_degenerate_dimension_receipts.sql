-- 07 — Degenerate dimension: receipts live on the fact
-- Business question: what does each receipt look like — how many
-- lines, how many different products, how much money?
-- The pattern to learn: receipt_no is a DEGENERATE dimension. It has
-- no attributes of its own (no receipt table, no receipt description),
-- so it lives directly on the fact instead of getting a dimension
-- table. Grouping by it still works exactly like grouping by any
-- dimension: it turns 120 sale lines back into the 68 receipts the
-- customers actually walked out with.
-- Finding: 68 receipts from 120 lines. 29 receipts have 1 line, 27
-- have 2, 11 have 3, and 1 has 4. The biggest receipt is
-- RCP-2026-0068 at PKR 493,000 (4 lines, May 2026). Receipt totals
-- sum back to PKR 6,500,000.
SELECT f.receipt_no,
       MIN(d.full_date) AS sale_date,
       s.store_name,
       c.name AS customer,
       COUNT(*) AS lines,
       COUNT(DISTINCT f.product_key) AS distinct_products,
       SUM(f.line_amount) AS receipt_total_pkr
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_store AS s ON s.store_key = f.store_key
JOIN dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY f.receipt_no, s.store_name, c.name
ORDER BY receipt_total_pkr DESC;
