-- Margin per order from GMV down to contribution, by 4-hour band and city.
WITH orders AS (
    SELECT
        order_hour // 4 AS band,
        coalesce(city, 'All cities') AS city,
        count(*) AS orders, avg(gmv) AS gmv, avg(discount) AS discount, avg(delivery_fee) AS delivery_fee,
        avg(net_revenue) AS net_revenue, avg(rider_cost) AS rider, avg(packaging_cost) AS packaging,
        avg(contribution_before_store) AS before_store
    FROM order_economics
    GROUP BY GROUPING SETS ((order_hour // 4, city), (order_hour // 4))
),
store_costs AS (
    SELECT 0 AS band, coalesce(city, 'All cities') AS city, sum(store_cost) AS cost
    FROM store_nights
    GROUP BY ROLLUP (city)
)
SELECT
    printf('%02d-%02d', o.band * 4, o.band * 4 + 4) AS hour_band,
    o.city, orders,
    round(gmv, 2) AS gmv, round(discount, 2) AS discount, round(delivery_fee, 2) AS delivery_fee,
    round(net_revenue, 2) AS net_revenue, round(rider, 2) AS rider, round(packaging, 2) AS packaging,
    round(coalesce(cost, 0) / orders, 2) AS night_store,
    round(before_store - coalesce(cost, 0) / orders, 2) AS contribution
FROM orders o
LEFT JOIN store_costs s ON s.band = o.band AND s.city = o.city
ORDER BY hour_band, o.city = 'All cities', o.city;
