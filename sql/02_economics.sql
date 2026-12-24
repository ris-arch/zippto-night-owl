-- Money made or lost on every order since launch.
-- net revenue  = 22% of (GMV - discount) + delivery fee
-- contribution = net revenue - rider cost - packaging (before night store cost)
CREATE OR REPLACE TABLE order_economics AS
SELECT
    o.*,
    e.experiment_group,
    c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    r.rider_cost_per_order                                          AS rider_cost,
    c.packaging_cost_per_order                                      AS packaging_cost,
    c.gross_margin_on_goods * (o.gmv - o.discount) + o.delivery_fee
        - r.rider_cost_per_order - c.packaging_cost_per_order       AS contribution_before_store
FROM orders_clean o
JOIN rider_costs r ON r.hour = o.order_hour
JOIN experiment e USING (customer_id)
CROSS JOIN cost_sheet c
WHERE o.since_launch;

-- One row per night-enabled store per night, whether or not it had orders.
-- Starting from the calendar means empty store-nights would still be charged.
CREATE OR REPLACE TABLE store_nights AS
WITH nights AS (
    SELECT CAST(d AS DATE) AS night_date
    FROM generate_series(
        TIMESTAMP '2026-09-28',
        (SELECT CAST(max(order_date) AS TIMESTAMP) FROM orders_clean),
        INTERVAL 1 DAY
    ) AS t(d)
),
night_orders AS (
    SELECT store_id, order_date, count(*) AS orders
    FROM orders_clean
    WHERE since_launch AND period = 'night'
    GROUP BY ALL
)
SELECT
    s.store_id,
    s.city,
    n.night_date,
    coalesce(o.orders, 0)                    AS orders,
    c.night_store_cost_per_store_per_night_inr AS store_cost
FROM stores s
CROSS JOIN nights n
CROSS JOIN cost_sheet c
LEFT JOIN night_orders o ON o.store_id = s.store_id AND o.order_date = n.night_date
WHERE s.night_enabled;
