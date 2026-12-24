-- Every data problem, the rows it touched, and the row count before and after the fix.
WITH n AS (
    SELECT
        (SELECT count(*) FROM raw_orders)                                        AS raw_rows,
        (SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z')             AS utc_rows,
        (SELECT count(*) FROM raw_orders WHERE city NOT IN (SELECT city FROM stores)) AS city_rows,
        (SELECT count(*) FROM orders_dedup)                                      AS after_dedup,
        (SELECT count(*) FROM orders_dedup WHERE NOT is_test)                    AS after_test,
        (SELECT count(*) FROM orders_dedup WHERE NOT is_test AND status <> 'CANCELLED') AS after_cancel,
        (SELECT count(*) FROM orders_clean)                                      AS delivered
)
SELECT 1 AS step, 'UTC and IST mixed' AS issue, utc_rows AS rows_affected,
       'Added 5h30m to times ending in Z' AS fix, raw_rows AS rows_before, raw_rows AS rows_after FROM n
UNION ALL SELECT 2, 'City spellings', city_rows, 'Used the city of the store', raw_rows, raw_rows FROM n
UNION ALL SELECT 3, 'Duplicate rows', raw_rows - after_dedup, 'Kept one row per order ID', raw_rows, after_dedup FROM n
UNION ALL SELECT 4, 'Test orders', after_dedup - after_test, 'Removed', after_dedup, after_test FROM n
UNION ALL SELECT 5, 'Cancelled orders', after_test - after_cancel, 'Removed', after_test, after_cancel FROM n
UNION ALL SELECT 6, 'Refunds as negative rows', after_cancel - delivered,
       'Moved to their own table, linked to the order', after_cancel, delivered FROM n
ORDER BY step;
