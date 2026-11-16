-- 04 — Rollup: store x category, with subtotals and a grand total
-- (GROUPING SETS, BUILT BY HAND — SQLite has no GROUPING SETS).
-- Business question: revenue by store and category, plus every
-- subtotal, in one result.
-- The pattern to learn: a rollup answers four questions at once —
-- each cell, each store total, each category total, and the grand
-- total. In databases with GROUPING SETS that is one GROUP BY:
--   GROUP BY GROUPING SETS ((store, category), (store), (category), ())
-- SQLite does not support that syntax, so the same four groupings are
-- stacked with UNION ALL and the level column says which grouping a
-- row came from. The numbers are identical either way; only the
-- spelling differs.
-- Finding: 24 rows (15 cells + 3 store totals + 5 category totals +
-- 1 grand total). Every subtotal reconciles: store totals sum to
-- PKR 6,500,000, category totals sum to PKR 6,500,000, and the 15
-- cells sum to PKR 6,500,000.
SELECT s.store_name, h.category, SUM(f.line_amount) AS revenue_pkr,
       'store x category' AS level, 0 AS sort_key
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
JOIN dim_product_history AS h ON h.product_key = f.product_key
GROUP BY s.store_name, h.category
UNION ALL
SELECT s.store_name, 'ALL CATEGORIES', SUM(f.line_amount),
       'store total', 1
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY s.store_name
UNION ALL
SELECT 'ALL STORES', h.category, SUM(f.line_amount),
       'category total', 2
FROM fact_sales AS f
JOIN dim_product_history AS h ON h.product_key = f.product_key
GROUP BY h.category
UNION ALL
SELECT 'ALL STORES', 'ALL CATEGORIES', SUM(line_amount),
       'grand total', 3
FROM fact_sales
ORDER BY sort_key, store_name, revenue_pkr DESC;
