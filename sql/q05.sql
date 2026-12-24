-- Q5. What is the on-time % for night and for day orders since launch?
SELECT
    period,
    round(100.0 * count(*) FILTER (WHERE delivered_minutes <= promised_minutes) / count(*), 2) AS on_time_pct
FROM orders_clean
WHERE since_launch
GROUP BY period
ORDER BY period DESC;
