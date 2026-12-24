-- What the UTC mistake would do to the midnight window if it were not fixed.
SELECT
    count(*) FILTER (WHERE hour(stamped) < 4)                       AS night_orders_if_ignored,
    count(*) FILTER (WHERE period = 'night')                        AS night_orders_fixed,
    count(*) FILTER (WHERE (hour(stamped) < 4) <> (period = 'night')) AS orders_in_wrong_period
FROM (
    SELECT period, since_launch,
           CASE WHEN source_system = 'legacy_pos' THEN created_ist - INTERVAL 330 MINUTE
                ELSE created_ist END AS stamped
    FROM orders_clean
)
WHERE since_launch;
