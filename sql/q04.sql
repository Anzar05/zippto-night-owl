SELECT hour_band,COUNT(*) AS orders,ROUND(AVG(gmv),2) AS aov_inr
FROM orders WHERE since_launch=1 GROUP BY hour_band ORDER BY night DESC;
