-- 08 — Surrogate key vs natural key: why the fact uses product_key
-- Business question: could the fact have joined on the natural product
-- code (PRD-02) instead of the surrogate key?
-- The pattern to learn: a natural key identifies the PRODUCT, a
-- surrogate key identifies one VERSION of the product. dim_product_
-- history holds two rows for PRD-02 (one per price), so joining the
-- fact on product_code alone matches every Infinix sale line twice —
-- 16 lines become 32 rows and Infinix revenue doubles. Joining on the
-- surrogate product_key matches each line exactly once. That is the
-- whole reason surrogate keys exist in a star schema: they stay stable
-- while the business key accumulates history. (The "natural code"
-- count below is simulated honestly: fact -> history by key to recover
-- the line's code, then history again by code — the join a
-- code-only fact would have to do.)
-- Finding: 15 rows. Via surrogate keys the fact has 120 lines; via
-- the natural code it would have 136 — 16 phantom rows, all Infinix.
-- Every other product has one version, so only PRD-02 differs, which
-- is exactly why the bug is easy to miss: the join looks right on 14
-- of 15 products.
SELECT p.product_code,
       p.name AS product,
       (SELECT COUNT(*) FROM dim_product_history AS h
         WHERE h.product_code = p.product_code) AS versions,
       (SELECT COUNT(*) FROM fact_sales AS f
         JOIN dim_product_history AS h ON h.product_key = f.product_key
         WHERE h.product_code = p.product_code) AS lines_via_surrogate_key,
       (SELECT COUNT(*) FROM fact_sales AS f
         JOIN dim_product_history AS h1 ON h1.product_key = f.product_key
         JOIN dim_product_history AS h2 ON h2.product_code = h1.product_code
         WHERE h1.product_code = p.product_code) AS rows_if_joined_on_natural_code,
       (SELECT COUNT(*) FROM fact_sales AS f
         JOIN dim_product_history AS h1 ON h1.product_key = f.product_key
         JOIN dim_product_history AS h2 ON h2.product_code = h1.product_code
         WHERE h1.product_code = p.product_code)
       - (SELECT COUNT(*) FROM fact_sales AS f
         JOIN dim_product_history AS h ON h.product_key = f.product_key
         WHERE h.product_code = p.product_code) AS phantom_rows
FROM dim_product AS p
ORDER BY phantom_rows DESC, p.product_code;
