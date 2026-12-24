-- Q12. Night orders per assigned user in each experiment group, and the % lift.
-- The denominator is every assigned user, including those who never ordered at night.
WITH users AS (
    SELECT experiment_group, count(*) AS users FROM experiment GROUP BY experiment_group
),
night_orders AS (
    SELECT experiment_group, count(*) AS orders
    FROM order_economics
    WHERE period = 'night'
    GROUP BY experiment_group
),
rates AS (
    SELECT
        max(orders / users) FILTER (WHERE experiment_group = 'free_delivery') AS free_delivery,
        max(orders / users) FILTER (WHERE experiment_group = 'control')       AS control
    FROM users JOIN night_orders USING (experiment_group)
)
SELECT
    round(free_delivery, 4)                      AS free_delivery_per_user,
    round(control, 4)                            AS control_per_user,
    round(100 * (free_delivery / control - 1), 2) AS lift_pct
FROM rates;
