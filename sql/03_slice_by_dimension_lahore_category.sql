-- 03 — Slice by dimension: one store, revenue by category
-- Business question: what does the Lahore (Gulberg) store actually
-- sell — which categories carry it?
-- The pattern to learn: a slice is a filter on a dimension attribute
-- (here store_name = 'Noor Electronics — Gulberg') with the fact
-- unchanged. Slicing never rewrites the measure; it only narrows the
-- rows the measure is computed over. The same query slices any other
-- store by changing one literal.
-- Finding: 5 rows, summing to the Gulberg total PKR 1,541,900.
-- Mobiles dominate (PKR 668,500, 43.36%); Accessories are tiny
-- (PKR 65,400, 4.24%). The category order at Gulberg does NOT match
-- the whole-shop order: Appliances (PKR 338,000) out-sell Laptops
-- (PKR 263,000) at Gulberg, the reverse of the whole shop — a slice
-- can differ from the whole, which is exactly why you slice.
SELECT h.category,
       COUNT(*) AS lines,
       SUM(f.line_amount) AS revenue_pkr,
       ROUND(100.0 * SUM(f.line_amount)
             / (SELECT SUM(line_amount) FROM fact_sales AS f2
                JOIN dim_store AS s2 ON s2.store_key = f2.store_key
                WHERE s2.store_name = 'Noor Electronics — Gulberg'), 2)
             AS share_of_store_pct
FROM fact_sales AS f
JOIN dim_store AS s ON s.store_key = f.store_key
JOIN dim_product_history AS h ON h.product_key = f.product_key
WHERE s.store_name = 'Noor Electronics — Gulberg'
GROUP BY h.category
ORDER BY revenue_pkr DESC;
