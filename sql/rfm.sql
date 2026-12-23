-- RFM segmentation: Recency, Frequency, Monetary scored 1-5 with NTILE, then named segments.
WITH base AS (
    SELECT
        customer_id,
        julianday(:as_of) - julianday(MAX(order_date))  AS recency_days,
        COUNT(DISTINCT order_id)                         AS frequency,
        SUM(revenue)                                     AS monetary
    FROM order_lines
    WHERE order_date <= :as_of
    GROUP BY customer_id
),
scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC)           AS r,
        NTILE(5) OVER (ORDER BY frequency, monetary)         AS f,
        NTILE(5) OVER (ORDER BY monetary)                    AS m
    FROM base
),
segmented AS (
    SELECT *,
        CASE
            WHEN r >= 4 AND f >= 4                 THEN 'Champions'
            WHEN r >= 3 AND f >= 3                 THEN 'Loyal'
            WHEN r >= 4 AND f <= 2                 THEN 'New / Promising'
            WHEN r = 3 AND f <= 2                  THEN 'Need attention'
            WHEN r <= 2 AND f >= 3                 THEN 'At risk'
            ELSE                                        'Hibernating'
        END AS segment
    FROM scored
)
SELECT
    segment,
    COUNT(*)                                    AS customers,
    ROUND(AVG(recency_days), 0)                 AS avg_recency_days,
    ROUND(AVG(frequency), 2)                    AS avg_orders,
    ROUND(AVG(monetary), 2)                     AS avg_revenue,
    ROUND(SUM(monetary), 2)                     AS total_revenue,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1) AS revenue_share_pct
FROM segmented
GROUP BY segment
ORDER BY total_revenue DESC;
