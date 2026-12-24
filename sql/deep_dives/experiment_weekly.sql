-- Novelty check: does the free-delivery lift last, or fade as the weeks pass?
WITH weeks AS (SELECT unnest(range(1, 9)) AS week),
per_user AS (
    SELECT w.week, x.experiment_group, x.customer_id, count(e.order_id) AS orders
    FROM experiment x
    CROSS JOIN weeks w
    LEFT JOIN order_economics e
        ON e.customer_id = x.customer_id AND e.period = 'night'
        AND 1 + date_diff('day', DATE '2026-09-28', e.order_date) // 7 = w.week
    GROUP BY ALL
),
stats AS (
    SELECT week, experiment_group, avg(orders) AS mean, var_samp(orders) / count(*) AS var_mean
    FROM per_user GROUP BY ALL
)
SELECT
    week,
    round(f.mean, 4) AS free_delivery,
    round(c.mean, 4) AS control,
    round(100 * (f.mean / c.mean - 1), 1) AS lift_pct,
    round(100 * (f.mean - c.mean - 1.96 * sqrt(f.var_mean + c.var_mean)) / c.mean, 1) AS ci_low_pct,
    round(100 * (f.mean - c.mean + 1.96 * sqrt(f.var_mean + c.var_mean)) / c.mean, 1) AS ci_high_pct
FROM stats f JOIN stats c USING (week)
WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control'
ORDER BY week;
