-- Zippto Night Owl (SQLite). Raw tables are loaded by run.py.

-- name: clean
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

-- name: Q1 delivered orders
SELECT COUNT(*) AS delivered_orders FROM f;

-- name: Q2 net GMV by city since launch
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM f WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- name: Q3 night share pct
SELECT ROUND(100.0*SUM(period='night')/COUNT(*),2) AS night_pct FROM f WHERE since_launch;

-- name: Q4 AOV
SELECT period, COUNT(*) AS orders, ROUND(AVG(gmv),2) AS aov FROM f WHERE since_launch GROUP BY period;

-- name: Q5 on-time pct
SELECT period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM f WHERE since_launch GROUP BY period;

-- name: Q6 contribution margin per order
SELECT period, COUNT(*) AS orders,
  ROUND(AVG(net_rev-var_cost),2) AS before_store_cost,
  ROUND((SUM(net_rev-var_cost) - CASE period WHEN 'night' THEN (SELECT SUM(cost) FROM night_store_cost) ELSE 0 END)/COUNT(*),2) AS cm_per_order,
  ROUND((SUM(net_rev-var_cost-refund) - CASE period WHEN 'night' THEN (SELECT SUM(cost) FROM night_store_cost) ELSE 0 END)/COUNT(*),2) AS cm_if_refunds_deducted
FROM f WHERE since_launch GROUP BY period;

-- name: Q7 night margin per order by city
SELECT city, COUNT(*) AS night_orders, ROUND((SUM(net_rev-var_cost)-s.cost)/COUNT(*),2) AS cm_per_night_order,
  ROUND(SUM(net_rev-var_cost)-s.cost) AS total_cm, s.stores, s.nights
FROM f JOIN night_store_cost s USING (city) WHERE since_launch AND period='night'
GROUP BY city ORDER BY cm_per_night_order;

-- name: Q8 night repeat rate
SELECT COUNT(*) AS night_customers, ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct
FROM (SELECT customer_id, COUNT(*) AS n FROM f WHERE since_launch AND period='night' GROUP BY 1);

-- name: Q9 refund rate
SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM f WHERE since_launch GROUP BY period;

-- name: Q10 duplicate rows removed
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS all_duplicate_rows,
  SUM(status<>'REFUNDED') - COUNT(DISTINCT CASE WHEN status<>'REFUNDED' THEN order_id END) AS excluding_refund_rows
FROM base;

-- name: Q11 raw UTC rows
SELECT COUNT(*) AS utc_rows FROM orders WHERE created_at LIKE '%Z';

-- name: Q12 experiment
WITH u AS (
  SELECT e.customer_id, e.experiment_group AS g,
         COUNT(f.order_id) AS night_orders
  FROM experiment e LEFT JOIN f ON f.customer_id=e.customer_id AND f.since_launch AND f.period='night'
  GROUP BY 1,2),
a AS (SELECT g, COUNT(*) AS users, SUM(night_orders) AS orders, AVG(night_orders) AS per_user FROM u GROUP BY g)
SELECT g, users, orders, ROUND(per_user,4) AS per_user,
  ROUND(100.0*(per_user/(SELECT per_user FROM a WHERE g='control')-1),2) AS lift_pct FROM a;

-- name: check all orders per user by group, before and after launch
SELECT e.experiment_group, f.since_launch, f.period, COUNT(*) AS orders,
  ROUND(1.0*COUNT(*)/(SELECT COUNT(*) FROM experiment x WHERE x.experiment_group=e.experiment_group),4) AS per_user,
  ROUND(AVG(fee),2) AS avg_fee,
  ROUND(SUM(net_rev-var_cost)/(SELECT COUNT(*) FROM experiment x WHERE x.experiment_group=e.experiment_group),2) AS margin_per_user_before_store_cost
FROM experiment e JOIN f USING (customer_id) GROUP BY 1,2,3;

-- name: check weekly night orders and margin
SELECT CAST((julianday(date(ts_ist))-julianday('2026-09-28'))/7 AS INT)+1 AS week, COUNT(*) AS night_orders,
  ROUND((SUM(net_rev-var_cost)-16*7*2300.0)/COUNT(*),2) AS cm_per_order
FROM f WHERE since_launch AND period='night' GROUP BY 1;

-- name: check night orders outside night stores or before launch
SELECT since_launch, upper(night_enabled) AS night_enabled, COUNT(*) FROM f JOIN stores USING(store_id) WHERE period='night' GROUP BY 1,2;
