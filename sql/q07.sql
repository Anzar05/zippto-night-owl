SELECT o.city, COUNT(*) AS night_orders,
       ROUND((SUM(cm)-(SELECT COALESCE(SUM(l.idle_cost),0) FROM store_nights l WHERE l.city=o.city))/COUNT(*),2) AS cm_per_night_order
FROM orders o WHERE since_launch=1 AND night=1 GROUP BY o.city
ORDER BY cm_per_night_order LIMIT 1;
