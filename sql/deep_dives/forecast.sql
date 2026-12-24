-- Bonus: night demand for the next 4 weeks if nothing changes.
-- Forecast = last week's orders. On weeks 5 to 8 this beat a 2-week average, a 4-week
-- average and a straight-line trend. The range is the biggest miss in that same test.
WITH weekly AS (
    SELECT 1 + date_diff('day', DATE '2026-09-28', night_date) // 7 AS week,
           coalesce(city, 'All cities') AS city,
           sum(orders) AS orders, count(*) AS store_nights
    FROM store_nights
    GROUP BY GROUPING SETS ((1 + date_diff('day', DATE '2026-09-28', night_date) // 7, city),
                            (1 + date_diff('day', DATE '2026-09-28', night_date) // 7))
),
backtest AS (
    SELECT a.city = 'All cities' AS is_total, max(abs(b.orders - a.orders) / b.orders) AS worst_miss
    FROM weekly a JOIN weekly b ON b.city = a.city AND b.week > a.week
    WHERE a.week >= 4
    GROUP BY ALL
)
SELECT
    strftime(DATE '2026-11-23' + CAST(7 * (h.ahead - 1) AS INT), '%Y-%m-%d') AS week_starting,
    w.city,
    CAST(w.orders AS INT)                          AS forecast_orders,
    CAST(round(w.orders * (1 - worst_miss)) AS INT) AS low,
    CAST(round(w.orders * (1 + worst_miss)) AS INT) AS high,
    round(w.orders / w.store_nights, 1)            AS orders_per_store_night
FROM weekly w
JOIN backtest b ON b.is_total = (w.city = 'All cities')
CROSS JOIN (SELECT unnest(range(1, 5)) AS ahead) h
WHERE w.week = 8
ORDER BY week_starting, w.city = 'All cities', w.city;
