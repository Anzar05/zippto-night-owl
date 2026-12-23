SELECT hour_band, COUNT(*) AS orders, ROUND(SUM(net_revenue),2) AS net_revenue,
       ROUND(SUM(rider_cost),2) AS rider_cost, ROUND(SUM(packaging_cost),2) AS packaging_cost,
       ROUND(SUM(store_cost)+CASE WHEN night=1 THEN (SELECT COALESCE(SUM(idle_cost),0) FROM store_nights) ELSE 0 END,2) AS store_cost,
       ROUND((SUM(cm)-CASE WHEN night=1 THEN (SELECT COALESCE(SUM(idle_cost),0) FROM store_nights) ELSE 0 END)/COUNT(*),2) AS cm_per_order,
       ROUND((SUM(cm_refund_sensitivity)-CASE WHEN night=1 THEN (SELECT COALESCE(SUM(idle_cost),0) FROM store_nights) ELSE 0 END)/COUNT(*),2) AS cm_refund_adjusted
FROM orders WHERE since_launch=1 GROUP BY hour_band,night ORDER BY night DESC;
