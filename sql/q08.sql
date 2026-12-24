-- Q8. Of customers with at least one night order since launch, what % placed 2 or more?
WITH per_customer AS (
    SELECT customer_id, count(*) AS night_orders
    FROM orders_clean
    WHERE since_launch AND period = 'night'
    GROUP BY customer_id
)
SELECT
    count(*) AS night_customers,
    round(100.0 * count(*) FILTER (WHERE night_orders >= 2) / count(*), 2) AS repeat_rate_pct
FROM per_customer;
