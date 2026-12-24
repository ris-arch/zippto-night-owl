-- Q6. What is the contribution margin per order, night and day, since launch?
-- Night orders also carry the cost of keeping 16 stores open every night.
WITH store_cost AS (
    SELECT 'night' AS period, sum(store_cost) AS cost FROM store_nights
)
SELECT
    e.period,
    round((sum(e.contribution_before_store) - coalesce(any_value(s.cost), 0)) / count(*), 2)
        AS contribution_per_order
FROM order_economics e
LEFT JOIN store_cost s ON s.period = e.period
GROUP BY e.period
ORDER BY e.period DESC;
