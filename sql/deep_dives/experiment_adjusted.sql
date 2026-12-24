-- The groups differ slightly in how many users had ordered before launch (z = 3.13).
-- Compare like with like: measure the lift separately for users who had and had not
-- ordered before, then combine the two using the same weights for both groups.
WITH per_user AS (
    SELECT x.experiment_group, x.customer_id,
           count(o.order_id) FILTER (WHERE NOT o.since_launch) > 0 AS ordered_before,
           count(o.order_id) FILTER (WHERE o.since_launch AND o.period = 'night') AS night_orders
    FROM experiment x LEFT JOIN orders_clean o USING (customer_id)
    GROUP BY ALL
),
strata AS (
    SELECT ordered_before,
           count(*) / sum(count(*)) OVER () AS weight,
           avg(night_orders) FILTER (WHERE experiment_group = 'free_delivery') AS free_delivery,
           avg(night_orders) FILTER (WHERE experiment_group = 'control') AS control
    FROM per_user GROUP BY ordered_before
)
SELECT round(sum(weight * free_delivery), 4) AS free_delivery,
       round(sum(weight * control), 4) AS control,
       round(100 * (sum(weight * free_delivery) / sum(weight * control) - 1), 2) AS adjusted_lift_pct
FROM strata;
