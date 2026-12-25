# Zippto Night Owl: answer table

Amounts in INR. Cleaning SQL first, then each answer with its query.

## Cleaning
```sql
CREATE TABLE base AS
SELECT *,
  CASE WHEN created_at LIKE '%Z'
       THEN datetime(replace(replace(created_at,'T',' '),'Z',''), '+330 minutes')
       ELSE created_at END AS ts_ist,
  CASE WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
       WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
       WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
       WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city_clean
FROM orders;

-- one row per order_id (refund rows have their own id, ending -R); test orders removed
CREATE TABLE dedup AS
SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY source_system) AS rn FROM base)
WHERE rn = 1 AND upper(is_test) = 'FALSE';

CREATE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -SUM(CAST(gmv AS REAL)) AS refund
FROM dedup WHERE status = 'REFUNDED' GROUP BY 1;

CREATE TABLE f AS
SELECT d.order_id, d.customer_id, d.store_id, d.city_clean AS city, d.ts_ist,
  CAST(d.gmv AS REAL) AS gmv, CAST(d.discount AS REAL) AS discount,
  CAST(d.delivery_fee AS REAL) AS fee,
  CAST(d.delivered_minutes AS REAL) <= CAST(d.promised_minutes AS REAL) AS on_time,
  COALESCE(r.refund,0) AS refund,
  CASE WHEN CAST(strftime('%H',d.ts_ist) AS INT) < 4 THEN 'night' ELSE 'day' END AS period,
  d.ts_ist >= '2026-09-28 00:00:00' AS since_launch,
  0.22*(d.gmv-d.discount) + d.delivery_fee AS net_rev,
  CAST(h.rider_cost_per_order AS REAL) + 7.0 AS var_cost
FROM dedup d
LEFT JOIN refunds r USING (order_id)
JOIN rider_cost h ON CAST(h.hour AS INT) = CAST(strftime('%H',d.ts_ist) AS INT)
WHERE d.status = 'DELIVERED';

-- night fixed cost: every night-enabled store, every night since launch
CREATE TABLE night_store_cost AS
WITH nights AS (SELECT COUNT(DISTINCT date(ts_ist)) AS n FROM f WHERE since_launch)
SELECT city, COUNT(*) * n * 2300.0 AS cost, COUNT(*) AS stores, n AS nights
FROM stores, nights WHERE upper(night_enabled)='TRUE' GROUP BY city;
```

## Q1 delivered orders
| delivered_orders |
|---|
| 316981 |

```sql
SELECT COUNT(*) AS delivered_orders FROM f;
```

## Q2 net GMV by city since launch
| city | net_gmv |
|---|---|
| Bengaluru | 32123771.74 |
| Mumbai | 29164027.49 |
| Gurugram | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM f WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```

## Q3 night share pct
| night_pct |
|---|
| 16.89 |

```sql
SELECT ROUND(100.0*SUM(period='night')/COUNT(*),2) AS night_pct FROM f WHERE since_launch;
```

## Q4 AOV
| period | orders | aov |
|---|---|---|
| day | 144383 | 575.3 |
| night | 29343 | 475.08 |

```sql
SELECT period, COUNT(*) AS orders, ROUND(AVG(gmv),2) AS aov FROM f WHERE since_launch GROUP BY period;
```

## Q5 on-time pct
| period | on_time_pct |
|---|---|
| day | 66.58 |
| night | 80.31 |

```sql
SELECT period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM f WHERE since_launch GROUP BY period;
```

## Q6 contribution margin per order
| period | orders | before_store_cost | cm_per_order | cm_if_refunds_deducted |
|---|---|---|---|---|
| day | 144383 | 97.17 | 97.17 | 86.76 |
| night | 29343 | 48.71 | -21.52 | -34.44 |

```sql
SELECT period, COUNT(*) AS orders,
  ROUND(AVG(net_rev-var_cost),2) AS before_store_cost,
  ROUND((SUM(net_rev-var_cost) - CASE period WHEN 'night' THEN (SELECT SUM(cost) FROM night_store_cost) ELSE 0 END)/COUNT(*),2) AS cm_per_order,
  ROUND((SUM(net_rev-var_cost-refund) - CASE period WHEN 'night' THEN (SELECT SUM(cost) FROM night_store_cost) ELSE 0 END)/COUNT(*),2) AS cm_if_refunds_deducted
FROM f WHERE since_launch GROUP BY period;
```

## Q7 night margin per order by city
| city | night_orders | cm_per_night_order | total_cm | stores | nights |
|---|---|---|---|---|---|
| Hyderabad | 5061 | -52.14 | -263896.0 | 4 | 56 |
| Gurugram | 5239 | -50.65 | -265380.0 | 4 | 56 |
| Mumbai | 8973 | -9.41 | -84422.0 | 4 | 56 |
| Bengaluru | 10070 | -1.77 | -17816.0 | 4 | 56 |

```sql
SELECT city, COUNT(*) AS night_orders, ROUND((SUM(net_rev-var_cost)-s.cost)/COUNT(*),2) AS cm_per_night_order,
  ROUND(SUM(net_rev-var_cost)-s.cost) AS total_cm, s.stores, s.nights
FROM f JOIN night_store_cost s USING (city) WHERE since_launch AND period='night'
GROUP BY city ORDER BY cm_per_night_order;
```

## Q8 night repeat rate
| night_customers | repeat_pct |
|---|---|
| 8968 | 85.72 |

```sql
SELECT COUNT(*) AS night_customers, ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct
FROM (SELECT customer_id, COUNT(*) AS n FROM f WHERE since_launch AND period='night' GROUP BY 1);
```

## Q9 refund rate
| period | refund_rate_pct |
|---|---|
| day | 1.81 |
| night | 2.719 |

```sql
SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM f WHERE since_launch GROUP BY period;
```

## Q10 duplicate rows removed
| all_duplicate_rows | excluding_refund_rows |
|---|---|
| 3702 | 3579 |

```sql
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS all_duplicate_rows,
  SUM(status<>'REFUNDED') - COUNT(DISTINCT CASE WHEN status<>'REFUNDED' THEN order_id END) AS excluding_refund_rows
FROM base;
```

## Q11 raw UTC rows
| utc_rows |
|---|
| 102224 |

```sql
SELECT COUNT(*) AS utc_rows FROM orders WHERE created_at LIKE '%Z';
```

## Q12 experiment
| g | users | orders | per_user | lift_pct |
|---|---|---|---|---|
| control | 20902 | 13589 | 0.6501 | 0.0 |
| free_delivery | 21098 | 15754 | 0.7467 | 14.85 |

```sql
WITH u AS (
  SELECT e.customer_id, e.experiment_group AS g,
         COUNT(f.order_id) AS night_orders
  FROM experiment e LEFT JOIN f ON f.customer_id=e.customer_id AND f.since_launch AND f.period='night'
  GROUP BY 1,2),
a AS (SELECT g, COUNT(*) AS users, SUM(night_orders) AS orders, AVG(night_orders) AS per_user FROM u GROUP BY g)
SELECT g, users, orders, ROUND(per_user,4) AS per_user,
  ROUND(100.0*(per_user/(SELECT per_user FROM a WHERE g='control')-1),2) AS lift_pct FROM a;
```

## check all orders per user by group, before and after launch
| experiment_group | since_launch | period | orders | per_user | avg_fee | margin_per_user_before_store_cost |
|---|---|---|---|---|---|---|
| control | 0 | day | 71362 | 3.4141 | 15.0 | 333.57 |
| control | 1 | day | 71512 | 3.4213 | 15.0 | 331.54 |
| control | 1 | night | 13589 | 0.6501 | 25.0 | 40.3 |
| free_delivery | 0 | day | 71893 | 3.4076 | 15.0 | 331.4 |
| free_delivery | 1 | day | 72871 | 3.4539 | 15.0 | 336.55 |
| free_delivery | 1 | night | 15754 | 0.7467 | 0.0 | 27.82 |

```sql
SELECT e.experiment_group, f.since_launch, f.period, COUNT(*) AS orders,
  ROUND(1.0*COUNT(*)/(SELECT COUNT(*) FROM experiment x WHERE x.experiment_group=e.experiment_group),4) AS per_user,
  ROUND(AVG(fee),2) AS avg_fee,
  ROUND(SUM(net_rev-var_cost)/(SELECT COUNT(*) FROM experiment x WHERE x.experiment_group=e.experiment_group),2) AS margin_per_user_before_store_cost
FROM experiment e JOIN f USING (customer_id) GROUP BY 1,2,3;
```

## check weekly night orders and margin
| week | night_orders | cm_per_order |
|---|---|---|
| 1 | 3946 | -18.96 |
| 2 | 3766 | -19.09 |
| 3 | 3791 | -19.42 |
| 4 | 3560 | -23.82 |
| 5 | 3538 | -23.72 |
| 6 | 3637 | -21.4 |
| 7 | 3567 | -23.6 |
| 8 | 3538 | -22.73 |

```sql
SELECT CAST((julianday(date(ts_ist))-julianday('2026-09-28'))/7 AS INT)+1 AS week, COUNT(*) AS night_orders,
  ROUND((SUM(net_rev-var_cost)-16*7*2300.0)/COUNT(*),2) AS cm_per_order
FROM f WHERE since_launch AND period='night' GROUP BY 1;
```

## check night orders outside night stores or before launch
| since_launch | night_enabled | COUNT(*) |
|---|---|---|
| 1 | TRUE | 29343 |

```sql
SELECT since_launch, upper(night_enabled) AS night_enabled, COUNT(*) FROM f JOIN stores USING(store_id) WHERE period='night' GROUP BY 1,2;
```
