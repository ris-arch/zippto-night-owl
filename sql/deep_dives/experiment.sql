-- Free delivery vs control: every metric with its 95% confidence interval.
-- Each metric is a ratio, total(top) / total(bottom), built from one row per assigned
-- user. Customers were randomised, not orders, so the error is measured per customer.
WITH per_user AS (
    SELECT
        x.experiment_group,
        count(*) FILTER (WHERE e.period = 'night') AS night_orders,
        count(*) FILTER (WHERE e.period = 'day')   AS day_orders,
        CAST(coalesce(sum(e.gmv) FILTER (WHERE e.period = 'night'), 0) AS DOUBLE) AS gmv,
        CAST(coalesce(sum(e.contribution_before_store) FILTER (WHERE e.period = 'night'), 0) AS DOUBLE) AS margin
    FROM experiment x
    LEFT JOIN order_economics e USING (customer_id)
    GROUP BY x.experiment_group, x.customer_id
),
long AS (
    SELECT experiment_group AS grp, 'conversion' AS metric,
           CAST(night_orders > 0 AS INT)::DOUBLE AS top, 1.0::DOUBLE AS bottom FROM per_user
    UNION ALL SELECT experiment_group, 'frequency', night_orders, CAST(night_orders > 0 AS INT) FROM per_user
    UNION ALL SELECT experiment_group, 'night_orders', night_orders, 1 FROM per_user
    UNION ALL SELECT experiment_group, 'aov', gmv, night_orders FROM per_user
    UNION ALL SELECT experiment_group, 'margin_per_order', margin, night_orders FROM per_user
    UNION ALL SELECT experiment_group, 'margin_per_user', margin, 1 FROM per_user
    UNION ALL SELECT experiment_group, 'day_orders', day_orders, 1 FROM per_user
),
ratios AS (
    SELECT grp, metric, sum(top) / sum(bottom) AS ratio, avg(bottom) AS mean_bottom
    FROM long GROUP BY ALL
),
stats AS (
    SELECT grp, metric, any_value(ratio) AS ratio,
           var_samp(top - ratio * bottom) / count(*) / any_value(mean_bottom) ** 2 AS variance
    FROM long JOIN ratios USING (grp, metric)
    GROUP BY ALL
),
result AS (
    SELECT f.metric, f.ratio AS free_delivery, c.ratio AS control,
           f.ratio - c.ratio AS difference, sqrt(f.variance + c.variance) AS std_error
    FROM stats f JOIN stats c USING (metric)
    WHERE f.grp = 'free_delivery' AND c.grp = 'control'
)
SELECT
    metric,
    round(free_delivery, 4) AS free_delivery,
    round(control, 4) AS control,
    round(difference, 4) AS difference,
    round(100 * difference / control, 2) AS change_pct,
    round(difference - 1.96 * std_error, 4) AS ci_low,
    round(difference + 1.96 * std_error, 4) AS ci_high,
    abs(difference) > 1.96 * std_error AS significant
FROM result
ORDER BY list_position(['conversion', 'frequency', 'night_orders', 'aov', 'margin_per_order',
                        'margin_per_user', 'day_orders'], metric);
