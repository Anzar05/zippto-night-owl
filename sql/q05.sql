SELECT hour_band,COUNT(*) AS orders,ROUND(100.0*AVG(on_time),4) AS on_time_pct
FROM orders WHERE since_launch=1 GROUP BY hour_band ORDER BY night DESC;
