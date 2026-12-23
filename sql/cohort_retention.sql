-- Monthly acquisition cohorts: share of each cohort that bought again N months later.
WITH first_order AS (
    SELECT customer_id, MIN(month) AS cohort FROM order_lines GROUP BY customer_id
),
activity AS (
    SELECT DISTINCT l.customer_id, f.cohort,
        (CAST(substr(l.month, 1, 4) AS INTEGER) - CAST(substr(f.cohort, 1, 4) AS INTEGER)) * 12
      + (CAST(substr(l.month, 6, 2) AS INTEGER) - CAST(substr(f.cohort, 6, 2) AS INTEGER))
            AS months_since
    FROM order_lines l JOIN first_order f USING (customer_id)
),
cohort_size AS (
    SELECT cohort, COUNT(*) AS size FROM activity WHERE months_since = 0 GROUP BY cohort
)
SELECT
    a.cohort,
    a.months_since,
    s.size                                         AS cohort_size,
    COUNT(*)                                       AS active_customers,
    ROUND(100.0 * COUNT(*) / s.size, 1)            AS retention_pct
FROM activity a JOIN cohort_size s USING (cohort)
WHERE a.cohort BETWEEN strftime('%Y-%m', :date_from) AND strftime('%Y-%m', :date_to)
  AND a.months_since <= :max_months
GROUP BY a.cohort, a.months_since
ORDER BY a.cohort, a.months_since;
