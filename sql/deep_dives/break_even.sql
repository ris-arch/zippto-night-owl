-- How many orders does a store need each night to cover its Rs 2,300 cost?
-- "with_fee" uses only control users, who paid the Rs 25 delivery fee. Their orders are
-- scaled up to all assigned users, because charging the fee also loses some orders.
WITH users AS (
    SELECT coalesce(city, 'All cities') AS city,
           count(*) / count(*) FILTER (WHERE experiment_group = 'control') AS scale_up
    FROM customers JOIN experiment USING (customer_id)
    GROUP BY ROLLUP (city)
),
orders AS (
    SELECT
        coalesce(city, 'All cities')          AS city,
        avg(contribution_before_store)        AS contribution_now,
        avg(contribution_before_store) FILTER (WHERE experiment_group = 'control') AS contribution_with_fee,
        count(*) FILTER (WHERE experiment_group = 'control') AS control_orders
    FROM order_economics
    WHERE period = 'night'
    GROUP BY ROLLUP (city)
),
nights AS (
    SELECT coalesce(city, 'All cities') AS city, avg(orders) AS orders_per_store_night,
           count(*) AS store_nights,
           avg(store_cost) AS store_cost
    FROM store_nights
    GROUP BY ROLLUP (city)
)
SELECT
    city,
    round(orders_per_store_night, 1)              AS orders_per_store_night,
    round(contribution_now, 2)                    AS contribution_now,
    round(store_cost / contribution_now, 1)       AS break_even_now,
    round(control_orders * scale_up / store_nights, 1) AS orders_with_fee,
    round(contribution_with_fee, 2)               AS contribution_with_fee,
    round(store_cost / contribution_with_fee, 1)  AS break_even_with_fee
FROM orders JOIN nights USING (city) JOIN users USING (city)
ORDER BY city = 'All cities', orders_per_store_night DESC;
