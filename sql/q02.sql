SELECT RANK() OVER(ORDER BY SUM(net_gmv) DESC) AS rank, city,
       ROUND(SUM(net_gmv),2) AS net_gmv_inr
FROM orders WHERE since_launch=1 GROUP BY city ORDER BY rank;
