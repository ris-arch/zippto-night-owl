-- Experiment results per assigned user, including users with zero orders.
-- Night contribution is before store cost, which does not depend on the group.
WITH per_user AS (
    SELECT
        x.experiment_group,
        x.customer_id,
        count(*) FILTER (WHERE e.period = 'night') AS night_orders,
        count(*) FILTER (WHERE e.period = 'day')   AS day_orders,
        coalesce(sum(e.contribution_before_store) FILTER (WHERE e.period = 'night'), 0) AS night_contribution
    FROM experiment x
    LEFT JOIN order_economics e USING (customer_id)
    GROUP BY ALL
),
long AS (
    UNPIVOT (SELECT experiment_group, customer_id,
                    CAST(night_orders AS DOUBLE)       AS night_orders,
                    CAST(day_orders AS DOUBLE)         AS day_orders,
                    CAST(night_contribution AS DOUBLE) AS night_contribution
             FROM per_user)
    ON night_orders, day_orders, night_contribution
    INTO NAME metric VALUE value
),
stats AS (
    SELECT
        metric,
        avg(value) FILTER (WHERE experiment_group = 'free_delivery') AS free_delivery,
        avg(value) FILTER (WHERE experiment_group = 'control')       AS control,
        sqrt(var_samp(value) FILTER (WHERE experiment_group = 'free_delivery')
                 / count(*) FILTER (WHERE experiment_group = 'free_delivery')
           + var_samp(value) FILTER (WHERE experiment_group = 'control')
                 / count(*) FILTER (WHERE experiment_group = 'control')) AS std_error
    FROM long
    GROUP BY metric
)
SELECT
    metric,
    round(free_delivery, 4)                                 AS free_delivery,
    round(control, 4)                                       AS control,
    round(free_delivery - control, 4)                       AS difference,
    round(free_delivery - control - 1.96 * std_error, 4)    AS ci_low,
    round(free_delivery - control + 1.96 * std_error, 4)    AS ci_high
FROM stats
ORDER BY metric DESC;
