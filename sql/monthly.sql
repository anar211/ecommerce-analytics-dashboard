-- Monthly revenue split into new vs returning customers, with month-over-month growth.
WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date FROM order_lines GROUP BY customer_id
),
monthly AS (
    SELECT
        l.month,
        SUM(l.revenue)                                                       AS revenue,
        SUM(CASE WHEN strftime('%Y-%m', f.first_date) = l.month
                 THEN l.revenue ELSE 0 END)                                  AS new_customer_revenue,
        COUNT(DISTINCT l.order_id)                                           AS orders,
        COUNT(DISTINCT l.customer_id)                                        AS customers
    FROM order_lines l JOIN first_order f USING (customer_id)
    WHERE l.order_date BETWEEN :date_from AND :date_to
    GROUP BY l.month
)
SELECT
    month,
    ROUND(revenue, 2)                                                        AS revenue,
    ROUND(new_customer_revenue, 2)                                           AS new_customer_revenue,
    ROUND(revenue - new_customer_revenue, 2)                                 AS returning_customer_revenue,
    orders,
    customers,
    ROUND(100.0 * (revenue - LAG(revenue) OVER w) / LAG(revenue) OVER w, 1)  AS mom_growth_pct
FROM monthly
WINDOW w AS (ORDER BY month)
ORDER BY month;
