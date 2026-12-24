-- Was the split fair? Before launch the two groups should look the same.
-- A z-score between -1.96 and 1.96 is what chance alone would normally give.
WITH per_user AS (
    SELECT x.experiment_group, x.customer_id,
           count(o.order_id) AS orders, CAST(coalesce(sum(o.gmv), 0) AS DOUBLE) AS gmv,
           CAST(count(o.order_id) > 0 AS INT) AS ordered
    FROM experiment x
    LEFT JOIN orders_clean o ON o.customer_id = x.customer_id AND NOT o.since_launch
    GROUP BY ALL
),
long AS (
    SELECT experiment_group, '2. Orders per user before launch' AS check_name, orders AS value FROM per_user
    UNION ALL SELECT experiment_group, '3. GMV per user before launch', gmv FROM per_user
    UNION ALL SELECT experiment_group, '4. Share of users who ordered before launch', ordered FROM per_user
),
stats AS (
    SELECT check_name, experiment_group, avg(value) AS mean, var_samp(value) / count(*) AS var_mean
    FROM long GROUP BY ALL
),
sizes AS (
    SELECT count(*) FILTER (WHERE experiment_group = 'free_delivery') AS f,
           count(*) FILTER (WHERE experiment_group = 'control') AS c
    FROM experiment
)
SELECT '1. Users in each group' AS check_name, f AS free_delivery, c AS control,
       round((f - c) / sqrt(f + c), 2) AS z_score
FROM sizes
UNION ALL
SELECT f.check_name, round(f.mean, 4), round(c.mean, 4),
       round((f.mean - c.mean) / sqrt(f.var_mean + c.var_mean), 2)
FROM stats f JOIN stats c USING (check_name)
WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control'
ORDER BY check_name;
