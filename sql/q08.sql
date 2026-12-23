WITH customers AS (
 SELECT customer_id,COUNT(*) AS num_orders FROM orders
 WHERE since_launch=1 AND night=1 GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers, SUM(num_orders>=2) AS repeat_customers,
       ROUND(100.0*AVG(num_orders>=2),4) AS repeat_pct FROM customers;
