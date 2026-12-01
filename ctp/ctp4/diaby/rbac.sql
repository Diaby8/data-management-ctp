-- CTP 4 - Exercise 2: ShopFast access policy (run as shopfast_admin after 00_setup_analytics.sql)
-- docker exec -i shopfast-db psql -U shopfast_admin -d shopfast -v ON_ERROR_STOP=1 < rbac.sql
-- Check:  python test_access.py
BEGIN;

-- 1. Group roles = jobs, not people
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'analyst')      THEN CREATE ROLE analyst NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'marketing')    THEN CREATE ROLE marketing NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'data_science') THEN CREATE ROLE data_science NOLOGIN; END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'support_fr')   THEN CREATE ROLE support_fr NOLOGIN; END IF;
END $$;
GRANT analyst TO ana; GRANT marketing TO mkt; GRANT data_science TO ds; GRANT support_fr TO sup_fr;

-- 2. raw is for the admin only
REVOKE ALL ON SCHEMA raw FROM PUBLIC, analyst, marketing, data_science, support_fr;
REVOKE ALL ON ALL TABLES IN SCHEMA raw FROM PUBLIC, analyst, marketing, data_science, support_fr;
REVOKE ALL ON ALL TABLES IN SCHEMA analytics FROM PUBLIC, analyst, marketing, data_science, support_fr;
GRANT USAGE ON SCHEMA analytics TO analyst, marketing, data_science, support_fr;

-- The salt is in a table and not in this file, because this file goes to Git
CREATE SCHEMA IF NOT EXISTS governance;
REVOKE ALL ON SCHEMA governance FROM PUBLIC;
CREATE TABLE IF NOT EXISTS governance.pseudo_salt (salt text NOT NULL);
INSERT INTO governance.pseudo_salt
SELECT gen_random_uuid()::text || gen_random_uuid()::text
WHERE NOT EXISTS (SELECT 1 FROM governance.pseudo_salt);

-- 3. Analysts: masked customers + orders
DROP VIEW IF EXISTS analytics.v_customers_masked;
CREATE VIEW analytics.v_customers_masked AS
SELECT customer_id,
       left(first_name, 1) || '.'                      AS first_initial,
       regexp_replace(email, '^(.)[^@]*', '\1***')     AS email_masked,
       country_code,
       loyalty_tier,
       (birth_year / 10 * 10)::text || 's'             AS birth_decade
FROM analytics.customers;
GRANT SELECT ON analytics.v_customers_masked TO analyst;
GRANT SELECT ON analytics.orders TO analyst;

-- 4. Marketing: consented customers only, one line per email (some people have 2 accounts)
DROP VIEW IF EXISTS analytics.v_marketing_audience;
CREATE VIEW analytics.v_marketing_audience AS
SELECT email,
       (array_agg(first_name   ORDER BY customer_id DESC))[1] AS first_name,
       (array_agg(country_code ORDER BY customer_id DESC))[1] AS country_code,
       (array_agg(loyalty_tier ORDER BY customer_id DESC))[1] AS loyalty_tier
FROM analytics.customers
WHERE email IS NOT NULL
GROUP BY email
HAVING bool_and(coalesce(has_marketing_consent, false));
GRANT SELECT ON analytics.v_marketing_audience TO marketing;

-- 5. Data science: salted hash, 12 months of orders (DATA-482), no cancelled or future orders
DROP VIEW IF EXISTS analytics.v_ds_churn_features;
CREATE VIEW analytics.v_ds_churn_features AS
SELECT encode(sha256(convert_to(c.customer_id::text || ':' || s.salt, 'UTF8')), 'hex') AS customer_pseudo_id,
       c.country_code,
       c.loyalty_tier,
       (c.birth_year / 10 * 10)::text || 's'     AS birth_decade,
       count(o.order_id)                         AS nb_orders,
       coalesce(sum(o.total_amount_eur), 0)      AS total_spent_eur,
       round(avg(o.total_amount_eur), 2)         AS avg_basket_eur,
       current_date - max(o.order_date)          AS days_since_last_order
FROM analytics.customers c
CROSS JOIN governance.pseudo_salt s
LEFT JOIN analytics.orders o ON o.customer_id = c.customer_id
     AND o.status <> 'cancelled' AND o.order_date <= current_date
     AND o.order_date > current_date - interval '12 months'
GROUP BY c.customer_id, s.salt, c.country_code, c.loyalty_tier, c.birth_year;
GRANT SELECT ON analytics.v_ds_churn_features TO data_science;

-- 6. Support France: 5 columns, French customers only
GRANT SELECT (customer_id, first_name, last_name, phone, country_code) ON analytics.customers TO support_fr;
ALTER TABLE analytics.customers ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS p_support_fr ON analytics.customers;
CREATE POLICY p_support_fr ON analytics.customers FOR SELECT TO support_fr USING (country_code = 'FR');

COMMIT;
