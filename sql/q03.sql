-- Q3. What share of orders since launch are night orders (%)?
SELECT round(100.0 * count(*) FILTER (WHERE period = 'night') / count(*), 2) AS night_share_pct
FROM orders_clean
WHERE since_launch;
