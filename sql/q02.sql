-- Q2. What is the net GMV (GMV minus refunds) by city since launch?
WITH sales AS (
    SELECT city, sum(gmv) AS gmv FROM orders_clean WHERE since_launch GROUP BY city
),
refunds AS (
    SELECT city, sum(refund_gmv) AS refunds FROM refunds_clean WHERE since_launch GROUP BY city
)
SELECT
    rank() OVER (ORDER BY gmv - refunds DESC) AS city_rank,
    city,
    gmv - refunds                             AS net_gmv
FROM sales JOIN refunds USING (city)
ORDER BY city_rank;
