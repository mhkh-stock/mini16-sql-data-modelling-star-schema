-- 01 — Monthly revenue by store (THE STAR JOIN)
-- Business question: how much did each store sell each month?
-- The pattern to learn: the fact table holds only keys and numbers.
-- Every readable label comes from a dimension, so the query is four
-- short joins (fact -> dim_date, dim_store) and one GROUP BY. That is
-- the whole star schema in one query: the fact answers "how much", the
-- dimensions answer "when" and "where". No dimension is ever joined to
-- another dimension — everything goes through the fact.
-- Finding: 18 rows (6 months x 3 stores, every cell has sales).
-- May 2026 is the biggest month (PKR 1,978,800); February the smallest
-- (PKR 419,400). The Islamabad F-7 store is the biggest in every month
-- except April, when Gulberg leads. All 18 cells sum to PKR 6,500,000.
SELECT substr(CAST(f.date_key AS TEXT), 1, 6) AS month_yyyymm,
       s.store_name,
       COUNT(*) AS lines,
       SUM(f.line_amount) AS revenue_pkr
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
JOIN dim_store AS s ON s.store_key = f.store_key
GROUP BY month_yyyymm, s.store_name
ORDER BY month_yyyymm, s.store_name;
