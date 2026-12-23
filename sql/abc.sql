-- ABC analysis: products ranked by revenue; A = first 80% of revenue, B = next 15%, C = rest.
WITH product_revenue AS (
    SELECT product, category, SUM(revenue) AS revenue, SUM(revenue - cost) AS gross_profit,
           SUM(quantity) AS units
    FROM order_lines
    WHERE order_date BETWEEN :date_from AND :date_to
    GROUP BY product, category
),
ranked AS (
    SELECT *,
        100.0 * SUM(revenue) OVER (ORDER BY revenue DESC ROWS UNBOUNDED PRECEDING)
              / SUM(revenue) OVER ()                                   AS cumulative_share
    FROM product_revenue
)
SELECT
    product, category, units,
    ROUND(revenue, 2)                                       AS revenue,
    ROUND(100.0 * gross_profit / revenue, 1)                AS margin_pct,
    ROUND(cumulative_share, 1)                              AS cumulative_share_pct,
    CASE WHEN cumulative_share - 100.0 * revenue / SUM(revenue) OVER () < 80 THEN 'A'
         WHEN cumulative_share - 100.0 * revenue / SUM(revenue) OVER () < 95 THEN 'B'
         ELSE 'C' END                                       AS abc_class
FROM ranked
ORDER BY revenue DESC;
