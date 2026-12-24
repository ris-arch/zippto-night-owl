-- How the refund choices change Q6 and Q9.
WITH by_order AS (
    SELECT period, sum(refund_gmv) AS refunds FROM refunds_clean WHERE since_launch GROUP BY period
),
by_refund_time AS (
    SELECT CASE WHEN hour(refunded_ist) < 4 THEN 'night' ELSE 'day' END AS period,
           sum(refund_gmv) AS refunds
    FROM refunds_clean
    WHERE refunded_ist >= TIMESTAMP '2026-09-28'
    GROUP BY ALL
),
orders AS (
    SELECT period, count(*) AS orders, sum(gmv) AS gmv,
           sum(contribution_before_store)
             - CASE WHEN period = 'night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END AS contribution
    FROM order_economics GROUP BY period
)
SELECT
    period,
    round(100 * a.refunds / gmv, 2)                    AS refund_pct_by_order_time,
    round(100 * b.refunds / gmv, 2)                    AS refund_pct_by_refund_time,
    round(contribution / orders, 2)                    AS contribution_per_order,
    round((contribution - gross_margin_on_goods * a.refunds) / orders, 2)
                                                       AS contribution_after_refunded_margin
FROM orders JOIN by_order a USING (period) JOIN by_refund_time b USING (period)
CROSS JOIN cost_sheet
ORDER BY period DESC;
