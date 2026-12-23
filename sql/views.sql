-- Line-level fact used by every report: revenue and cost per order line.
-- Only delivered orders count as revenue; returns and cancellations are excluded.
CREATE TEMP VIEW IF NOT EXISTS order_lines AS
SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    strftime('%Y-%m', o.order_date)       AS month,
    o.device,
    c.acquisition_channel                  AS channel,
    c.region,
    p.category,
    p.name                                 AS product,
    oi.product_id,
    oi.quantity,
    oi.quantity * oi.unit_price            AS revenue,
    oi.quantity * p.cost                   AS cost
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
JOIN customers c    ON c.customer_id = o.customer_id
WHERE o.status = 'delivered';
