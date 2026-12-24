-- Q4. What is the average order value of night and day orders since launch?
SELECT period, round(avg(gmv), 2) AS avg_order_value
FROM orders_clean
WHERE since_launch
GROUP BY period
ORDER BY period DESC;
