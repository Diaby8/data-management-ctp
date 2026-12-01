"""CTP 4 - Exercise 4: proof of the erasure (read only). Run before and after erase_10423.sql
python verify_erasure.py
"""
import os
import psycopg2
from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider

con = psycopg2.connect(host="localhost", port=int(os.environ.get("SHOPFAST_PG_PORT", "5432")), dbname="shopfast",
                       user="shopfast_admin", password="shopfast_admin")
cur = con.cursor()

IDS = "('10423', '11233')"
CHECKS = [  # (label, query)
    ("raw.customers: lines of the 2 accounts", f"select count(*) from raw.customers where customer_id in {IDS}"),
    ("raw.customers: ... with any identity left", f"""select count(*) from raw.customers where customer_id in {IDS}
        and coalesce(first_name, last_name, email, phone, birth_date, address, city, postal_code) is not null"""),
    ("raw.orders kept", f"select count(*) from raw.orders where customer_id in {IDS}"),
    ("raw.payments kept", f"""select count(*) from raw.payments where order_id in
        (select order_id from raw.orders where customer_id in {IDS})"""),
    ("raw.payments: card digits left", f"""select count(card_last4) from raw.payments where order_id in
        (select order_id from raw.orders where customer_id in {IDS})"""),
    ("raw.support_tickets linked to her", f"select count(*) from raw.support_tickets where customer_id in {IDS}"),
    ("raw.marketing_campaign_export", f"select count(*) from raw.marketing_campaign_export where customer_id in {IDS}"),
    ("analytics.customers", "select count(*) from analytics.customers where customer_id in (10423, 11233)"),
    ("analytics.orders linked to her", "select count(*) from analytics.orders where customer_id in (10423, 11233)"),
    ("v_customers_masked", "select count(*) from analytics.v_customers_masked where customer_id in (10423, 11233)"),
    ("v_ds_churn_features: her salted hash", """select count(*) from analytics.v_ds_churn_features f, governance.pseudo_salt s
        where customer_pseudo_id in (encode(sha256(convert_to('10423:' || s.salt, 'UTF8')), 'hex'),
                                     encode(sha256(convert_to('11233:' || s.salt, 'UTF8')), 'hex'))"""),
]
for label, q in CHECKS:
    cur.execute(q)
    print(f"{label:<45} {cur.fetchone()[0]}")

cur.execute("select to_regclass('governance.erasure_log')")
if cur.fetchone()[0]:
    cur.execute("""select table_name, action, rows_affected, what, legal_reason from governance.erasure_log order by log_id""")
    print("\ngovernance.erasure_log")
    for r in cur.fetchall():
        print("  {:<30} {:<10} {:>3}  {} ({})".format(*r))
    cur.execute("""select count(*) from governance.erasure_log l
                   where l::text ~ '@' or l::text ~ '10423|11233'""")
    print("log lines with personal data:", cur.fetchone()[0])

print("\nPresidio on tickets 30421 and 30422 (untuned entities, the widest net)")
nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy",
                                           "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}).create_engine()
analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])
cur.execute("select ticket_id, coalesce(message, ''), coalesce(agent_notes, '') from raw.support_tickets where ticket_id in ('30421', '30422')")
for tid, message, notes in cur.fetchall():
    found = [r.entity_type for text in (message, notes) for r in analyzer.analyze(
        text=text, language="en", score_threshold=0.4,
        entities=["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD", "DATE_TIME", "LOCATION"])]
    print(f"  ticket {tid}: {len(found)} finding(s) {found}")
con.close()
