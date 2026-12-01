-- CTP 4 - Exercise 4: erasure request DSAR-2026-014 (customer 10423)
-- docker exec -i shopfast-db psql -U shopfast_admin -d shopfast -v ON_ERROR_STOP=1 < erase_10423.sql
-- Run it again after a restore or after 00_setup_analytics.sql
\set ON_ERROR_STOP on
BEGIN;

-- Log, without personal data
CREATE SCHEMA IF NOT EXISTS governance;
CREATE TABLE IF NOT EXISTS governance.erasure_log (
    log_id        int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id    text        NOT NULL,
    executed_at   timestamptz NOT NULL DEFAULT now(),
    executed_by   text        NOT NULL DEFAULT current_user,
    table_name    text        NOT NULL,
    action        text        NOT NULL CHECK (action IN ('DELETE', 'ANONYMISE', 'KEEP')),
    what          text        NOT NULL,
    legal_reason  text        NOT NULL,
    rows_affected int         NOT NULL
);

-- 1. All her accounts: same email, same phone, or same name + birth date
CREATE TEMP TABLE er_person ON COMMIT DROP AS
SELECT DISTINCT c.*, (c.customer_id = '10423') AS is_requested
FROM raw.customers c, raw.customers p
WHERE p.customer_id = '10423'
  AND (c.customer_id = p.customer_id
       OR c.customer_id = '11233'   -- needed for a second run, the email is empty then
       OR lower(trim(c.email)) = lower(trim(p.email))
       OR regexp_replace(c.phone, '\D', '', 'g') = NULLIF(regexp_replace(p.phone, '\D', '', 'g'), '')
       OR (lower(trim(c.first_name)) = lower(trim(p.first_name))
           AND lower(trim(c.last_name)) = lower(trim(p.last_name))
           AND c.birth_date = p.birth_date));

CREATE TEMP TABLE er_orders ON COMMIT DROP AS
SELECT DISTINCT order_id FROM raw.orders WHERE customer_id IN (SELECT customer_id FROM er_person);

-- what we look for at the end (step 8)
CREATE TEMP TABLE er_traces ON COMMIT DROP AS
SELECT DISTINCT v FROM (
    SELECT lower(trim(email))                                AS v FROM er_person
    UNION ALL SELECT lower(trim(phone))                           FROM er_person
    UNION ALL SELECT lower(trim(address))                         FROM er_person
    UNION ALL SELECT lower(trim(first_name) || ' ' || trim(last_name)) FROM er_person
) t WHERE v <> '';

-- 2. raw.customers: both accounts have orders, so we empty the line but keep the number
WITH x AS (
    UPDATE raw.customers SET first_name = NULL, last_name = NULL, email = NULL, phone = NULL, birth_date = NULL,
           address = NULL, city = NULL, postal_code = NULL, country = NULL, signup_date = NULL,
           marketing_consent = 'false', loyalty_tier = NULL
    WHERE customer_id IN (SELECT customer_id FROM er_person WHERE is_requested)
    RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.customers', 'ANONYMISE', 'requested account: identity, contact and profile emptied',
       'GDPR art. 17.1', count(*) FROM x;

WITH x AS (
    UPDATE raw.customers SET first_name = NULL, last_name = NULL, email = NULL, phone = NULL, birth_date = NULL,
           address = NULL, city = NULL, postal_code = NULL, country = NULL, signup_date = NULL,
           marketing_consent = 'false', loyalty_tier = NULL
    WHERE customer_id IN (SELECT customer_id FROM er_person WHERE NOT is_requested)
    RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.customers', 'ANONYMISE', 'duplicate account: identity, contact and profile emptied',
       'GDPR art. 17.1', count(*) FROM x;

-- 3. Orders: kept for accounting
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.orders', 'KEEP', 'orders (number, date, amount)',
       'GDPR art. 17.3.b + Code de commerce L123-22: 10 years', count(*)
FROM raw.orders WHERE order_id IN (SELECT order_id FROM er_orders);

INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.order_items', 'KEEP', 'order lines (product, quantity, price)',
       'GDPR art. 17.3.b + Code de commerce L123-22: 10 years', count(*)
FROM raw.order_items WHERE order_id IN (SELECT order_id FROM er_orders);

-- 4. Payments: kept without card_last4
WITH x AS (
    UPDATE raw.payments SET card_last4 = NULL
    WHERE order_id IN (SELECT order_id FROM er_orders) AND card_last4 IS NOT NULL
    RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.payments', 'ANONYMISE', 'card digits removed',
       'GDPR art. 17.1 - not needed for accounting', count(*) FROM x;

INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.payments', 'KEEP', 'payments (date, method, amount, status)',
       'GDPR art. 17.3.b + Code de commerce L123-22: 10 years', count(*)
FROM raw.payments WHERE order_id IN (SELECT order_id FROM er_orders);

-- 5. Support tickets
WITH x AS (
    UPDATE raw.support_tickets SET customer_id = NULL, message = '[ERASED]', agent_notes = '[ERASED]'
    WHERE customer_id IN (SELECT customer_id FROM er_person)
       OR EXISTS (SELECT 1 FROM er_person p WHERE p.email <> '' AND lower(message) LIKE '%' || lower(trim(p.email)) || '%')
    RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.support_tickets', 'ANONYMISE', 'message, agent notes and customer link removed',
       'GDPR art. 17.1', count(*) FROM x;

-- 6. Marketing list
WITH x AS (
    DELETE FROM raw.marketing_campaign_export
    WHERE customer_id IN (SELECT customer_id FROM er_person)
       OR lower(trim(email)) IN (SELECT lower(trim(email)) FROM er_person WHERE email <> '')
    RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'raw.marketing_campaign_export', 'DELETE', 'line of the marketing list',
       'GDPR art. 17.1.b/c and 21.2 - consent withdrawn, objection', count(*) FROM x;

-- 7. Analytics: not needed for accounting
WITH x AS (
    DELETE FROM analytics.customers WHERE customer_id::text IN (SELECT customer_id FROM er_person) RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'analytics.customers', 'DELETE', 'both accounts (also removed from the 3 views)', 'GDPR art. 17.1', count(*) FROM x;

WITH x AS (
    UPDATE analytics.orders SET customer_id = NULL
    WHERE customer_id::text IN (SELECT customer_id FROM er_person) RETURNING 1)
INSERT INTO governance.erasure_log (request_id, table_name, action, what, legal_reason, rows_affected)
SELECT 'DSAR-2026-014', 'analytics.orders', 'ANONYMISE', 'customer link removed, amounts kept for the statistics',
       'GDPR art. 17.1', count(*) FROM x;

-- 8. Check: an exception cancels the whole transaction
DO $$
DECLARE t record; v record; n int; ids text[];
BEGIN
    SELECT array_agg(customer_id) INTO ids FROM er_person;
    FOR t IN SELECT schemaname, tablename FROM pg_tables WHERE schemaname IN ('raw', 'analytics', 'governance') LOOP
        FOR v IN SELECT er_traces.v FROM er_traces LOOP
            EXECUTE format('SELECT count(*) FROM %I.%I x WHERE position(%L in lower(x::text)) > 0',
                           t.schemaname, t.tablename, v.v) INTO n;
            IF n > 0 THEN RAISE EXCEPTION 'Erasure cancelled: % trace(s) left in %.%', n, t.schemaname, t.tablename; END IF;
        END LOOP;
    END LOOP;
    SELECT count(*) INTO n FROM governance.erasure_log l, unnest(ids) i WHERE position(i in l::text) > 0;
    IF n > 0 THEN RAISE EXCEPTION 'Erasure cancelled: customer number in the log'; END IF;
    SELECT count(*) INTO n FROM raw.orders WHERE order_id IN (SELECT order_id FROM er_orders);
    IF n = 0 THEN RAISE EXCEPTION 'Erasure cancelled: orders lost'; END IF;
END $$;

COMMIT;

-- Remove the old versions of the lines from the disk
VACUUM FULL raw.customers;
VACUUM FULL raw.payments;
VACUUM FULL raw.support_tickets;
VACUUM FULL raw.marketing_campaign_export;
VACUUM FULL analytics.customers;
VACUUM FULL analytics.orders;
