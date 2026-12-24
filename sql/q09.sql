-- Q9. What is the refund rate (refunded GMV as % of GMV), night and day, since launch?
-- A refund counts in the period of the order it reverses, not when it was processed.
WITH sales AS (
    SELECT period, sum(gmv) AS gmv FROM orders_clean WHERE since_launch GROUP BY period
),
refunds AS (
    SELECT period, sum(refund_gmv) AS refunds FROM refunds_clean WHERE since_launch GROUP BY period
)
SELECT period, round(100.0 * refunds / gmv, 2) AS refund_rate_pct
FROM sales JOIN refunds USING (period)
ORDER BY period DESC;
