-- 10 — Coverage: what never sold, who never bought
-- Business question: which products earned nothing, and which
-- customers never came back?
-- The pattern to learn: dimensions do more than label facts — they
-- define the UNIVERSE. A LEFT JOIN from a dimension to the fact, with
-- a WHERE ... IS NULL, finds the members of that universe with no
-- facts at all. You cannot ask "what never sold" from the fact alone,
-- because the fact only contains what did sell. Coverage questions
-- always start from the dimension.
-- Finding: 3 rows. One product never sold (Ceiling Fan Inverter,
-- PKR 14,500 — the only Appliances product with zero lines) and two
-- customers never bought (Imran Qureshi, Quetta; Laiba Tariq,
-- Lahore). 28 of 30 customers bought; 14 of 15 products sold.
SELECT 'never sold product' AS kind,
       p.name AS name,
       'list price PKR ' || CAST(p.current_price AS TEXT) AS detail
FROM dim_product AS p
LEFT JOIN dim_product_history AS h ON h.product_code = p.product_code
LEFT JOIN fact_sales AS f ON f.product_key = h.product_key
GROUP BY p.product_code, p.name, p.current_price
HAVING COUNT(f.sale_key) = 0
UNION ALL
SELECT 'never bought customer',
       c.name,
       c.city || ', signed up ' || c.signup_date
FROM dim_customer AS c
LEFT JOIN fact_sales AS f ON f.customer_key = c.customer_key
WHERE f.sale_key IS NULL
ORDER BY kind, name;
