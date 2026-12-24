-- Is night demand growing? Orders per store-night, by week since launch.
SELECT
    1 + date_diff('day', DATE '2026-09-28', night_date) // 7 AS week_since_launch,
    city,
    round(avg(orders), 1) AS orders_per_store_night
FROM store_nights
GROUP BY ALL
ORDER BY week_since_launch, city;
