SELECT COUNT(*) AS all_orders, SUM(night) AS night_orders,
       ROUND(100.0*SUM(night)/COUNT(*),4) AS night_share_pct
FROM orders WHERE since_launch=1;
