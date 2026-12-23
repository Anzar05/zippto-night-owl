WITH agg AS (
 SELECT city,hour_band,night,COUNT(*) AS orders,SUM(gmv) AS gmv,SUM(discount) AS discounts,
        SUM(delivery_fee) AS fees,SUM(net_revenue) AS revenue,SUM(rider_cost) AS rider,
        SUM(packaging_cost) AS packaging,SUM(store_cost) AS allocated_store,SUM(cm) AS cm,
        SUM(refund) AS refunds
 FROM orders WHERE since_launch=1 GROUP BY city,hour_band,night
), adjusted AS (
 SELECT *,CASE WHEN night=1 THEN (SELECT COALESCE(SUM(idle_cost),0) FROM store_nights WHERE city=agg.city) ELSE 0 END AS idle
 FROM agg
)
SELECT city,hour_band,orders,ROUND(gmv,2) AS gmv,ROUND(discounts,2) AS discounts,
       ROUND(fees,2) AS fees,ROUND(revenue,2) AS net_revenue,
       ROUND(rider,2) AS rider,ROUND(packaging,2) AS packaging,ROUND(allocated_store+idle,2) AS store,
       ROUND(cm-idle,2) AS total_cm,ROUND((cm-idle)/orders,2) AS cm_per_order,
       ROUND(refunds,2) AS refunds
FROM adjusted ORDER BY city,night DESC;
