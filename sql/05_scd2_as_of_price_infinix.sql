-- 05 — SCD Type 2 as-of query: the Infinix Note 40 price change
-- Business question: how much Infinix revenue was earned at each
-- price the phone actually sold at?
-- The pattern to learn: the fact joins to dim_product_history on the
-- surrogate product_key, so each sale line keeps the price version
-- that was valid on its sale date (the as-of price). The third row
-- shows the trap: if you join the CURRENT dimension instead
-- (dim_product, price 48,500 for every line), the six pre-April lines
-- are repriced downwards and Infinix revenue is understated by
-- PKR 21,000 (6 lines x PKR 3,500). History is not a nice-to-have —
-- it changes the answer.
-- Finding: v1 (52,000, Jan-Mar): 6 lines, 6 units, PKR 312,000.
-- v2 (48,500, Apr-Jun): 10 lines, 12 units, PKR 582,000. As-of total
-- PKR 894,000 vs PKR 873,000 at the current price — a PKR 21,000 lie.
SELECT 'SCD2 v1 (as-of)' AS pricing_basis,
       h.valid_from, h.valid_to,
       COUNT(*) AS lines, SUM(f.quantity) AS qty_sold,
       SUM(f.line_amount) AS revenue_pkr
FROM fact_sales AS f
JOIN dim_product_history AS h ON h.product_key = f.product_key
WHERE h.product_code = 'PRD-02' AND h.is_current = 0
GROUP BY h.valid_from, h.valid_to
UNION ALL
SELECT 'SCD2 v2 (as-of)',
       h.valid_from, h.valid_to,
       COUNT(*), SUM(f.quantity), SUM(f.line_amount)
FROM fact_sales AS f
JOIN dim_product_history AS h ON h.product_key = f.product_key
WHERE h.product_code = 'PRD-02' AND h.is_current = 1
GROUP BY h.valid_from, h.valid_to
UNION ALL
SELECT 'Current price for all lines (WRONG)',
       NULL, NULL,
       COUNT(*), SUM(f.quantity), SUM(f.quantity) * 48500
FROM fact_sales AS f
JOIN dim_product_history AS h ON h.product_key = f.product_key
WHERE h.product_code = 'PRD-02';
