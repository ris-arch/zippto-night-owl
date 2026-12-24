-- Raw orders -> orders_clean (delivered) and refunds_clean.
-- Input: raw_orders with every column loaded as text, plus the stores table.

-- 1. Set data types and put every timestamp in IST.
--    legacy_pos rows end in 'Z' (UTC), so add 5h30m. app rows are already IST.
CREATE OR REPLACE TABLE orders_typed AS
SELECT
    order_id,
    customer_id,
    store_id,
    source_system,
    status,
    CASE WHEN created_at LIKE '%Z'
         THEN CAST(replace(replace(created_at, 'T', ' '), 'Z', '') AS TIMESTAMP)
              + INTERVAL 330 MINUTE
         ELSE CAST(created_at AS TIMESTAMP)
    END                                AS created_ist,
    CAST(gmv AS DECIMAL(12, 2))          AS gmv,
    CAST(discount AS DECIMAL(12, 2))     AS discount,
    CAST(delivery_fee AS DECIMAL(12, 2)) AS delivery_fee,
    promo_code,
    CAST(promised_minutes AS DOUBLE)     AS promised_minutes,
    CAST(delivered_minutes AS DOUBLE)    AS delivered_minutes,
    is_test = 'True'                     AS is_test
FROM raw_orders;

-- 2. Keep one row per order_id. SELECT DISTINCT is not enough: most copies
--    differ in city spelling or in timestamp format (UTC copy vs IST copy).
CREATE OR REPLACE TABLE orders_dedup AS
SELECT *
FROM orders_typed
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;

-- 3. Real delivered orders. City comes from the store, which avoids having to
--    map 13 different spellings.
CREATE OR REPLACE TABLE orders_clean AS
SELECT
    o.* EXCLUDE (status, is_test),
    s.city,
    CAST(o.created_ist AS DATE)                    AS order_date,
    hour(o.created_ist)                            AS order_hour,
    CASE WHEN hour(o.created_ist) < 4 THEN 'night' ELSE 'day' END AS period,
    o.created_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch
FROM orders_dedup o
JOIN stores s USING (store_id)
WHERE o.status = 'DELIVERED' AND NOT o.is_test;

-- 4. Refund ids are the original order_id plus '-R'. A refund inherits the
--    city, period and launch flag of the order it reverses.
CREATE OR REPLACE TABLE refunds_clean AS
SELECT
    r.order_id                                     AS refund_id,
    o.order_id,
    -r.gmv                                         AS refund_gmv,
    r.created_ist                                  AS refunded_ist,
    o.city,
    o.period,
    o.since_launch
FROM orders_dedup r
JOIN orders_clean o ON o.order_id = regexp_replace(r.order_id, '-R$', '')
WHERE r.status = 'REFUNDED' AND NOT r.is_test;
