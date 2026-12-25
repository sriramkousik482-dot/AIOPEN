### Q1_delivered_orders_after_cleaning
```sql
SELECT count(*) AS delivered_orders FROM o;
```
|   delivered_orders |
|-------------------:|
|             316981 |

### Q2_net_gmv_by_city_since_launch
```sql
SELECT rank() OVER (ORDER BY sum(gmv - refunded_gmv) DESC) AS rnk, city,
       round(sum(gmv - refunded_gmv), 2) AS net_gmv
FROM o WHERE post_launch GROUP BY city ORDER BY rnk;
```
|   rnk | city      |     net_gmv |
|------:|:----------|------------:|
|     1 | Bengaluru | 3.21238e+07 |
|     2 | Mumbai    | 2.9164e+07  |
|     3 | Gurugram  | 1.70174e+07 |
|     4 | Hyderabad | 1.68159e+07 |

### Q3_night_share_of_orders
```sql
SELECT round(100.0 * avg(is_night::int), 2) AS night_share_pct, sum(is_night::int) AS night_orders, count(*) AS orders
FROM o WHERE post_launch;
```
|   night_share_pct |   night_orders |   orders |
|------------------:|---------------:|---------:|
|             16.89 |          29343 |   173726 |

### Q4_aov_night_vs_day
```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment, round(avg(gmv), 2) AS aov_gmv, count(*) AS orders
FROM o WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;
```
| segment   |   aov_gmv |   orders |
|:----------|----------:|---------:|
| night     |    475.08 |    29343 |
| day       |    575.3  |   144383 |

### Q5_on_time_pct
```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment, round(100.0 * avg(on_time::int), 2) AS on_time_pct
FROM o WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;
```
| segment   |   on_time_pct |
|:----------|--------------:|
| night     |         80.31 |
| day       |         66.58 |

### Q6_margin_per_order
```sql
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
```
| segment   |   orders |   net_rev_per_order |   rider_per_order |   packaging_per_order |   store_cost_per_order |   contribution_margin_per_order |
|:----------|---------:|--------------------:|------------------:|----------------------:|-----------------------:|--------------------------------:|
| night     |    29343 |              113.71 |             58    |                     7 |                  70.23 |                          -21.52 |
| day       |   144383 |              138.99 |             34.81 |                     7 |                   0    |                           97.17 |

### Q7_night_margin_by_city
```sql
WITH c AS (
  SELECT city, count(*) AS n, sum(net_revenue - rider_cost - packaging_cost) AS pre_store
  FROM o WHERE post_launch AND is_night GROUP BY city)
SELECT c.city, n AS night_orders,
       round((pre_store - (SELECT count(*) FROM stores s WHERE s.city = c.city AND night_enabled) * (SELECT n_nights * per_store_night FROM night_cost)) / n, 2) AS night_margin_per_order
FROM c ORDER BY night_margin_per_order;
```
| city      |   night_orders |   night_margin_per_order |
|:----------|---------------:|-------------------------:|
| Hyderabad |           5061 |                   -52.14 |
| Gurugram  |           5239 |                   -50.65 |
| Mumbai    |           8973 |                    -9.41 |
| Bengaluru |          10070 |                    -1.77 |

### Q8_night_repeat_rate
```sql
WITH t AS (SELECT customer_id, count(*) AS n FROM o WHERE post_launch AND is_night GROUP BY 1)
SELECT round(100.0 * avg((n >= 2)::int), 2) AS night_repeat_pct, count(*) AS night_customers, sum((n >= 2)::int) AS repeaters FROM t;
```
|   night_repeat_pct |   night_customers |   repeaters |
|-------------------:|------------------:|------------:|
|              85.72 |              8968 |        7687 |

### Q9_refund_rate
```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS segment,
       round(100.0 * sum(refunded_gmv) / sum(gmv), 2) AS refund_rate_pct
FROM o WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;
```
| segment   |   refund_rate_pct |
|:----------|------------------:|
| night     |              2.72 |
| day       |              1.81 |

### Q12_night_orders_per_assigned_user
```sql
WITH u AS (SELECT experiment_group, count(*) AS users FROM read_csv_auto('data/raw/experiment_assignment.csv') GROUP BY 1),
     n AS (SELECT experiment_group, count(*) AS night_orders FROM o WHERE post_launch AND is_night GROUP BY 1)
SELECT u.experiment_group, u.users, n.night_orders, round(n.night_orders::double / u.users, 4) AS night_orders_per_user
FROM u JOIN n USING (experiment_group) ORDER BY 1;
```
| experiment_group   |   users |   night_orders |   night_orders_per_user |
|:-------------------|--------:|---------------:|------------------------:|
| control            |   20902 |          13589 |                  0.6501 |
| free_delivery      |   21098 |          15754 |                  0.7467 |

### Q10_duplicates_removed
```python
raw.order_id.duplicated().sum()  # after tz-normalisation every dup is a true copy
```
3702

### Q11_raw_utc_rows
```python
raw.created_at.str.endswith('Z').sum()  # == source_system='legacy_pos'
```
102224
