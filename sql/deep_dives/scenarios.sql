-- What would the same 8 weeks have earned under different choices?
-- "Fee for all" scales the control group up to all assigned users in the city.
-- "2 stores" halves the night store cost and assumes some orders are lost.
WITH users AS (
    SELECT c.city, count(*) AS users,
           count(*) FILTER (WHERE x.experiment_group = 'control') AS control_users
    FROM customers c JOIN experiment x USING (customer_id)
    GROUP BY c.city
),
contribution AS (
    SELECT city, sum(contribution_before_store) AS actual,
           sum(contribution_before_store) FILTER (WHERE experiment_group = 'control') AS control
    FROM order_economics WHERE period = 'night' GROUP BY city
),
costs AS (
    SELECT city, sum(store_cost) AS cost FROM store_nights GROUP BY city
),
base AS (
    SELECT city, cost, actual, control * users / control_users AS with_fee
    FROM users JOIN contribution USING (city) JOIN costs USING (city)
)
SELECT
    coalesce(city, 'All cities')              AS city,
    round(sum(actual - cost))                 AS as_run,
    round(sum(with_fee - cost))               AS fee_for_all,
    round(sum(with_fee - cost / 2))           AS fee_2_stores_keep_100pct,
    round(sum(0.8 * with_fee - cost / 2))     AS fee_2_stores_keep_80pct,
    round(sum(0.6 * with_fee - cost / 2))     AS fee_2_stores_keep_60pct
FROM base
GROUP BY ROLLUP (city)
ORDER BY city = 'All cities', as_run DESC;
