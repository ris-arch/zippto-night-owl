-- Q7. Which city has the most negative contribution margin per night order?
WITH orders AS (
    SELECT city, count(*) AS orders, sum(contribution_before_store) AS contribution
    FROM order_economics
    WHERE period = 'night'
    GROUP BY city
),
costs AS (
    SELECT city, sum(store_cost) AS cost FROM store_nights GROUP BY city
)
SELECT city, round((contribution - cost) / orders, 2) AS contribution_per_night_order
FROM orders JOIN costs USING (city)
ORDER BY contribution_per_night_order;
