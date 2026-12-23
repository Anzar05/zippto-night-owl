SELECT hour_band, ROUND(SUM(refund),2) AS refund_gmv, ROUND(SUM(gmv),2) AS gross_gmv,
       ROUND(100.0*SUM(refund)/SUM(gmv),4) AS refund_pct
FROM orders WHERE since_launch=1 GROUP BY hour_band ORDER BY night DESC;
