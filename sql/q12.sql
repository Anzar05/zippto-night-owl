WITH counts AS (
 SELECT u.experiment_group, COUNT(DISTINCT u.customer_id) AS assigned_users, COUNT(o.order_id) AS night_orders
 FROM users u LEFT JOIN orders o ON o.customer_id=u.customer_id AND o.since_launch=1 AND o.night=1
 GROUP BY u.experiment_group
), rates AS (
 SELECT *,1.0*night_orders/assigned_users AS rate FROM counts
)
SELECT experiment_group,assigned_users,night_orders,ROUND(rate,6) AS orders_per_user,
 CASE WHEN experiment_group='free_delivery' THEN ROUND(100*(rate/(SELECT rate FROM rates WHERE experiment_group='control')-1),4) END AS lift_pct
FROM rates ORDER BY experiment_group DESC;
