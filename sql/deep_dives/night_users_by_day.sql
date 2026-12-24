-- Bonus: do night users order more during the day too?
-- Compares each customer's own day orders in the 8 weeks before and after launch.
WITH per_user AS (
    SELECT c.customer_id,
           coalesce(bool_or(o.period = 'night'), false) AS night_user,
           count(*) FILTER (WHERE o.period = 'day' AND NOT o.since_launch) AS before_launch,
           count(*) FILTER (WHERE o.period = 'day' AND o.since_launch)     AS after_launch
    FROM customers c LEFT JOIN orders_clean o USING (customer_id)
    GROUP BY c.customer_id
)
SELECT
    CASE WHEN night_user THEN 'Night users' ELSE 'Everyone else' END AS customers,
    count(*) AS users,
    round(avg(before_launch), 3) AS day_orders_before,
    round(avg(after_launch), 3)  AS day_orders_after,
    round(avg(after_launch - before_launch), 3) AS change,
    round(avg(after_launch - before_launch) - 1.96 * stddev(after_launch - before_launch) / sqrt(count(*)), 3) AS ci_low,
    round(avg(after_launch - before_launch) + 1.96 * stddev(after_launch - before_launch) / sqrt(count(*)), 3) AS ci_high
FROM per_user
GROUP BY night_user
ORDER BY night_user DESC;
