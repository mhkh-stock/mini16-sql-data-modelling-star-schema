-- 02 — Drill down: year -> quarter -> month
-- Business question: how does revenue build up from the year total
-- down to each month?
-- The pattern to learn: a drill-down is the same aggregation at three
-- grains. The year row, the quarter rows and the month rows all come
-- from the same fact, so they must reconcile: months sum to quarters,
-- quarters sum to the year. The level column says which grain a row
-- belongs to, and sort_key keeps the levels in reading order.
-- Finding: 9 rows. Year PKR 6,500,000 = Q1 PKR 2,430,200 + Q2
-- PKR 4,069,800. Q2 is 67% bigger than Q1, and May alone
-- (PKR 1,978,800) beats January and February combined (PKR 1,287,800).
SELECT 'YEAR' AS level, 1 AS sort_key,
       CAST(d.year AS TEXT) AS label,
       COUNT(*) AS lines,
       SUM(f.line_amount) AS revenue_pkr
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
GROUP BY d.year
UNION ALL
SELECT 'QUARTER', 2,
       CAST(d.year AS TEXT) || '-Q' || CAST(d.quarter AS TEXT),
       COUNT(*), SUM(f.line_amount)
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
GROUP BY d.year, d.quarter
UNION ALL
SELECT 'MONTH', 3,
       substr(CAST(f.date_key AS TEXT), 1, 6),
       COUNT(*), SUM(f.line_amount)
FROM fact_sales AS f
JOIN dim_date AS d ON d.date_key = f.date_key
GROUP BY substr(CAST(f.date_key AS TEXT), 1, 6)
ORDER BY sort_key, label;
