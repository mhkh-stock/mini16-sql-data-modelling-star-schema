-- 06 — Conformed dimensions: gross vs returns vs net, by product
-- Business question: after returns, which products actually made money?
-- The pattern to learn: fact_sales and fact_returns are two different
-- facts that share the SAME dimensions (dim_product_history and
-- dim_date) — those are conformed dimensions. Because both facts join
-- to the same product key, gross and returns can be added side by side
-- in one query without any mapping table. If each fact had its own
-- product list, this join would be impossible.
-- Finding: 15 rows (every product, even the unsold one). Gross
-- PKR 6,500,000, returns PKR 60,000, net PKR 6,440,000. Only three
-- products were ever returned — and Wireless Earbuds Pro is the
-- warning: PKR 30,000 of its PKR 45,000 gross came back (66.67%).
-- The 43" Smart TV is the top net earner at PKR 1,176,000.
SELECT p.name AS product,
       COALESCE(s.gross_pkr, 0) AS gross_pkr,
       COALESCE(r.returns_pkr, 0) AS returns_pkr,
       COALESCE(s.gross_pkr, 0) - COALESCE(r.returns_pkr, 0) AS net_pkr,
       CASE WHEN COALESCE(s.gross_pkr, 0) = 0 THEN NULL
            ELSE ROUND(100.0 * COALESCE(r.returns_pkr, 0)
                       / s.gross_pkr, 2)
       END AS return_rate_pct
FROM dim_product AS p
LEFT JOIN (
    SELECT h.product_code, SUM(f.line_amount) AS gross_pkr
    FROM fact_sales AS f
    JOIN dim_product_history AS h ON h.product_key = f.product_key
    GROUP BY h.product_code
) AS s ON s.product_code = p.product_code
LEFT JOIN (
    SELECT h.product_code, SUM(fr.return_amount) AS returns_pkr
    FROM fact_returns AS fr
    JOIN dim_product_history AS h ON h.product_key = fr.product_key
    GROUP BY h.product_code
) AS r ON r.product_code = p.product_code
ORDER BY gross_pkr DESC;
