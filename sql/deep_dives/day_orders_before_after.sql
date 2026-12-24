-- Did night orders replace day orders? Day orders in the 8 weeks before and after launch.
-- This is a simple before/after comparison, so it cannot prove cause.
SELECT
    CASE WHEN since_launch THEN 'after launch' ELSE 'before launch' END AS phase,
    count(*)                                      AS day_orders,
    count(DISTINCT customer_id)                   AS day_customers,
    round(count(*) / count(DISTINCT customer_id), 2) AS orders_per_day_customer
FROM orders_clean
WHERE period = 'day'
GROUP BY ALL
ORDER BY phase DESC;
