-- Marketing efficiency by acquisition channel:
-- CAC = spend / new customers; ROMI uses gross profit from the customers each channel acquired.
WITH spend AS (
    SELECT channel, SUM(spend) AS spend
    FROM marketing_spend
    WHERE month BETWEEN strftime('%Y-%m', :date_from) AND strftime('%Y-%m', :date_to)
    GROUP BY channel
),
acquired AS (
    SELECT acquisition_channel AS channel, customer_id
    FROM customers
    WHERE first_order_date BETWEEN :date_from AND :date_to
),
value AS (
    SELECT a.channel,
           COUNT(DISTINCT a.customer_id)          AS new_customers,
           SUM(l.revenue)                         AS revenue,
           SUM(l.revenue - l.cost)                AS gross_profit,
           COUNT(DISTINCT l.order_id)             AS orders
    FROM acquired a LEFT JOIN order_lines l ON l.customer_id = a.customer_id
    GROUP BY a.channel
)
SELECT
    v.channel,
    ROUND(s.spend, 2)                                             AS spend,
    v.new_customers,
    ROUND(s.spend / v.new_customers, 2)                           AS cac,
    ROUND(v.gross_profit / v.new_customers, 2)                    AS gross_profit_per_customer,
    ROUND(1.0 * v.orders / v.new_customers, 2)                    AS orders_per_customer,
    ROUND(100.0 * (v.gross_profit - s.spend) / s.spend, 1)        AS romi_pct
FROM value v JOIN spend s USING (channel)
ORDER BY romi_pct DESC;
