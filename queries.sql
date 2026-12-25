-- Run with: python src/answers.py   (DuckDB over data/clean/orders_clean.parquet)
-- Views: o = cleaned delivered orders (one row/order, IST), stores = store dim.
-- Constants: launch = 2026-09-28 IST; night = hour < 4 IST.

-- name: setup
CREATE OR REPLACE VIEW o AS SELECT * FROM read_parquet('data/clean/orders_clean.parquet');
CREATE OR REPLACE VIEW stores AS SELECT * FROM read_parquet('data/clean/stores.parquet');
-- total night store cost: night-enabled stores x every night since launch x Rs2300 (empty store-nights included)
CREATE OR REPLACE VIEW night_cost AS
SELECT (SELECT count(*) FROM stores WHERE night_enabled) AS n_stores,
       (SELECT count(DISTINCT date) FROM o WHERE post_launch) AS n_nights, 2300.0 AS per_store_night;

-- name: Q1_delivered_orders_after_cleaning
SELECT count(*) AS delivered_orders FROM o;

-- name: Q2_net_gmv_by_city_since_launch
SELECT rank() OVER (ORDER BY sum(gmv - refunded_gmv) DESC) AS rnk, city,
       round(sum(gmv - refunded_gmv), 2) AS net_gmv
FROM o WHERE post_launch GROUP BY city ORDER BY rnk;

-- name: Q3_night_share_of_orders
SELECT round(100.0 * avg(is_night::int), 2) AS night_share_pct, sum(is_night::int) AS night_orders, count(*) AS orders
FROM o WHERE post_launch;

-- name: Q4_aov_night_vs_day
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment, round(avg(gmv), 2) AS aov_gmv, count(*) AS orders
FROM o WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;

-- name: Q5_on_time_pct
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment, round(100.0 * avg(on_time::int), 2) AS on_time_pct
FROM o WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;

-- name: Q6_margin_per_order
-- net revenue = 22% x (GMV - discount) + delivery fee ; minus rider (by IST hour), packaging Rs7;
-- night store cost = full pool (incl. store-nights with no orders) / night orders
WITH seg AS (
  SELECT is_night, count(*) AS n, sum(net_revenue) AS rev, sum(rider_cost) AS rider, sum(packaging_cost) AS pack
  FROM o WHERE post_launch GROUP BY 1)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment, n AS orders,
       round(rev / n, 2) AS net_rev_per_order, round(rider / n, 2) AS rider_per_order, round(pack / n, 2) AS packaging_per_order,
       round(CASE WHEN is_night THEN (SELECT n_stores * n_nights * per_store_night FROM night_cost) / n ELSE 0 END, 2) AS store_cost_per_order,
       round((rev - rider - pack - CASE WHEN is_night THEN (SELECT n_stores * n_nights * per_store_night FROM night_cost) ELSE 0 END) / n, 2) AS contribution_margin_per_order
FROM seg ORDER BY is_night DESC;

-- name: Q7_night_margin_by_city
WITH c AS (
  SELECT city, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS pre_store
  FROM o WHERE post_launch AND is_night GROUP BY city)
SELECT c.city, n AS night_orders,
       round((pre_store - (SELECT count(*) FROM stores s WHERE s.city = c.city AND night_enabled) * (SELECT n_nights * per_store_night FROM night_cost)) / n, 2) AS night_margin_per_order
FROM c ORDER BY night_margin_per_order;

-- name: Q8_night_repeat_rate
WITH t AS (SELECT customer_id, count(*) AS n FROM o WHERE post_launch AND is_night GROUP BY 1)
SELECT round(100.0 * avg((n >= 2)::int), 2) AS night_repeat_pct, count(*) AS night_customers, sum((n >= 2)::int) AS repeaters FROM t;

-- name: Q9_refund_rate
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment,
       round(100.0 * sum(refunded_gmv) / sum(gmv), 2) AS refund_rate_pct
FROM o WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;

-- name: Q12_night_orders_per_assigned_user
WITH u AS (SELECT experiment_group, count(*) AS users FROM read_csv_auto('data/raw/experiment_assignment.csv') GROUP BY 1),
     n AS (SELECT experiment_group, count(*) AS night_orders FROM o WHERE post_launch AND is_night GROUP BY 1)
SELECT u.experiment_group, u.users, n.night_orders, round(n.night_orders::double / u.users, 4) AS night_orders_per_user
FROM u JOIN n USING (experiment_group) ORDER BY 1;
