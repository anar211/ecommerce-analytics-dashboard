-- Headline KPIs for a period.
WITH period AS (
    SELECT * FROM order_lines WHERE order_date BETWEEN :date_from AND :date_to
),
orders_in_period AS (
    SELECT status, customer_id FROM orders WHERE order_date BETWEEN :date_from AND :date_to
),
customer_orders AS (
    SELECT customer_id, COUNT(DISTINCT order_id) AS n FROM period GROUP BY customer_id
)
SELECT
    ROUND(SUM(revenue), 2)                                        AS revenue,
    ROUND(SUM(revenue - cost), 2)                                 AS gross_profit,
    ROUND(100.0 * SUM(revenue - cost) / NULLIF(SUM(revenue), 0), 1) AS gross_margin_pct,
    COUNT(DISTINCT order_id)                                      AS orders,
    COUNT(DISTINCT customer_id)                                   AS customers,
    ROUND(SUM(revenue) / NULLIF(COUNT(DISTINCT order_id), 0), 2)  AS avg_order_value,
    (SELECT ROUND(100.0 * SUM(status = 'returned') / COUNT(*), 1) FROM orders_in_period)
                                                                  AS return_rate_pct,
    (SELECT ROUND(100.0 * SUM(n > 1) / COUNT(*), 1) FROM customer_orders)
                                                                  AS repeat_customer_pct
FROM period;
