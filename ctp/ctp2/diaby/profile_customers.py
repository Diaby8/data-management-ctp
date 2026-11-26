"""CTP 2 - Exercise 1: profile ShopFast data with pandas and write quality_scorecard.csv.
Run from the 02_CTP2 folder:  python profile_customers.py
Score of a rule = 100 * (1 - failing_rows / total_rows)
"""
import sys
from datetime import datetime, timedelta

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
KIT = "../shopfast-kit/data/"
TODAY = pd.Timestamp(datetime.now().date())
ADULT_LIMIT = TODAY - pd.DateOffset(years=18)
EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$"
ISO_DATE_RE = r"^\d{4}-\d{2}-\d{2}$"
COUNTRY_MAP = {"fr": "FR", "france": "FR", "fra": "FR",
               "de": "DE", "deu": "DE", "germany": "DE", "allemagne": "DE",
               "es": "ES", "spain": "ES", "espagne": "ES",
               "be": "BE", "bel": "BE", "belgium": "BE", "belgique": "BE"}

df = pd.read_csv(KIT + "customers.csv", dtype=str)   # dtype=str: keep the raw text (e.g. 01300)
orders = pd.read_csv(KIT + "orders.csv", dtype=str)
n, n_orders = len(df), len(orders)
print("Customers rows:", n, "| Orders rows:", n_orders)

# --- Completeness ---
print("\nEmpty values per column:\n", df.isna().sum())

# --- Uniqueness: customer_id ---
dup_id = df["customer_id"].duplicated(keep=False)
print("\nDuplicated customer_id rows:", dup_id.sum(), "| exact duplicate rows:", df.duplicated(keep=False).sum())

# TODO 1 (Uniqueness): normalised email registered more than once
email_norm = df["email"].str.strip().str.lower()
dup_email = email_norm.notna() & email_norm.duplicated(keep=False)
print("Rows sharing a normalised email:", dup_email.sum())

# TODO 2 (Validity): emails not matching the regex (blank emails are counted in Completeness, not here)
bad_email = df["email"].notna() & ~df["email"].fillna("").str.match(EMAIL_RE)
print("Invalid emails:", bad_email.sum(), df.loc[bad_email, "email"].head(5).tolist())

# TODO 3 (Consistency): spellings of country
print("\nCountry spellings:\n", df["country"].value_counts(dropna=False))
country_iso = df["country"].str.strip().str.lower().map(COUNTRY_MAP)
bad_country = df["country"].notna() & ~df["country"].isin(["FR", "DE", "ES", "BE"])
print("Distinct spellings:", df["country"].nunique(), "for", country_iso.nunique(), "countries")

# TODO 4 (Consistency): dates not in YYYY-MM-DD
bad_signup_fmt = ~df["signup_date"].str.match(ISO_DATE_RE)
bad_birth_fmt = ~df["birth_date"].str.match(ISO_DATE_RE)
print("signup_date not ISO:", bad_signup_fmt.sum(), "| birth_date not ISO:", bad_birth_fmt.sum())

# TODO 5 (Validity): loyalty_tier outside the reference list
bad_tier = ~df["loyalty_tier"].isin(["bronze", "silver", "gold", "platinum"])
print("loyalty_tier values outside the list:", df.loc[bad_tier, "loyalty_tier"].value_counts().to_dict())


# TODO 6 (Accuracy): birth dates in the future, before 1906, or customer under 18
def parse_any_date(s: pd.Series) -> pd.Series:
    """ISO 2024-03-25 | 25/03/2024 (day first) | 03-25-2024 (month first) | 2024/03/25."""
    out = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    for fmt in ("%d/%m/%Y", "%m-%d-%Y", "%Y/%m/%d"):
        out = out.fillna(pd.to_datetime(s, format=fmt, errors="coerce"))
    return out


birth = parse_any_date(df["birth_date"])
signup = parse_any_date(df["signup_date"])
bad_birth = birth.isna() | (birth < "1906-01-01") | (birth > ADULT_LIMIT)
print("Implausible birth dates:", bad_birth.sum(),
      "(before 1906:", (birth < "1906-01-01").sum(), "| future:", (birth > TODAY).sum(),
      "| under 18:", ((birth > ADULT_LIMIT) & (birth <= TODAY)).sum(), ")")
bad_signup = signup.isna() | (signup > TODAY) | (signup < birth)
print("Signup in the future or before birth:", bad_signup.sum())

# TODO 7 (Validity): French postal codes without 5 digits (country normalised first)
bad_fr_postal = (country_iso == "FR") & ~df["postal_code"].str.fullmatch(r"\d{5}")
print("French postal codes without 5 digits:", bad_fr_postal.sum())

# Extra (Validity): phone in international E.164 format
bad_phone = df["phone"].notna() & ~df["phone"].fillna("").str.fullmatch(r"\+\d{8,15}")
print("Phones not in +<country><number> format:", bad_phone.sum())

# --- Orders (same rules as the GX suite in gx_orders.py) ---
o_date = pd.to_datetime(orders["order_date"], format="%Y-%m-%d", errors="coerce")
o_amount = pd.to_numeric(orders["total_amount_eur"], errors="coerce")
dup_order = orders["order_id"].duplicated(keep=False)
orphan = ~orders["customer_id"].isin(set(df["customer_id"]))
missing_date = orders["order_date"].isna()
future_order = o_date > TODAY
bad_status = ~orders["status"].isin(["pending", "shipped", "delivered", "cancelled", "returned"])
bad_amount = ~((o_amount > 0) & (o_amount <= 5000))
latest_valid = o_date[o_date <= TODAY].max()
stale = int((TODAY - latest_valid) > timedelta(days=1))
print(f"\nOrders: dup order_id={dup_order.sum()} orphans={orphan.sum()} missing date={missing_date.sum()} "
      f"future={future_order.sum()} bad status={bad_status.sum()} amount<=0 or >5000={bad_amount.sum()} "
      f"latest non-future order_date={latest_valid.date()}")

# --- Payments: the cents batch (Exercise 4) ---
pay_hist = pd.read_csv(KIT + "payments.csv", dtype=str)
pay_new = pd.read_csv("payments_batch_2.csv", dtype=str)
bad_cents = ~pay_new["amount"].str.fullmatch(r"\d+\.\d{1,2}")
print(f"payments_batch_2: {bad_cents.sum()}/{len(pay_new)} amounts without decimals "
      f"(median {pd.to_numeric(pay_new['amount']).median():.0f} vs history {pd.to_numeric(pay_hist['amount']).median():.2f})")

# --- Scorecard ---
C = "customers.csv"
O = "orders.csv"
rules = [
    # dimension, rule, dataset.column, how measured, failing, total, severity, who, why
    ("Completeness", "Every customer has an email", f"{C}.email", "email is null/empty",
     df["email"].isna().sum(), n, "medium", "Owner",
     "No email = no order confirmation or GDPR request answer. Owner makes the field mandatory in the signup form."),
    ("Completeness", "Every customer has a country", f"{C}.country", "country is null/empty",
     df["country"].isna().sum(), n, "medium", "Steward",
     "Needed for VAT and shipping. Steward back-fills from address/phone prefix and asks the Owner to make it mandatory."),
    ("Uniqueness", "customer_id is unique", f"{C}.customer_id", "rows whose customer_id appears more than once (all are exact duplicate rows)",
     dup_id.sum(), n, "high", "Custodian",
     "A duplicated primary key doubles joins and revenue per customer. Exact copies = load bug: Custodian dedupes and adds a PK constraint."),
    ("Uniqueness", "One account per person", f"{C}.email", "rows sharing the same trim+lower-cased email",
     dup_email.sum(), n, "medium", "Steward",
     "Same person twice = wrong loyalty totals and double marketing. Merging accounts is a business call: flag (is_duplicate_email), Steward reviews."),
    ("Validity", "Email looks like an email", f"{C}.email", r"non-empty email not matching ^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$",
     bad_email.sum(), n, "medium", "Owner",
     "Bounces and failed GDPR contact. Typos (@@, missing domain) must be blocked at the source form, which the Owner controls."),
    ("Validity", "Loyalty tier is in the reference list", f"{C}.loyalty_tier", "value not in {bronze, silver, gold, platinum}",
     bad_tier.sum(), n, "medium", "Custodian",
     "Tier drives discounts (money) but variants (GOLD, Platinium) are recoverable: Custodian normalises in the transform and logs it."),
    ("Validity", "French postal codes have 5 digits", f"{C}.postal_code", "country (normalised) = FR and postal_code not \\d{5}",
     bad_fr_postal.sum(), int((country_iso == "FR").sum()), "medium", "Custodian",
     "Lost leading zero (Excel/number parsing) = failed deliveries. Custodian reads the column as text and pads with 0."),
    ("Validity", "Phone is in international format", f"{C}.phone", r"non-empty phone not matching ^\+\d{8,15}$",
     bad_phone.sum(), n, "low", "Custodian",
     "Only blocks SMS/calls, not money or law. Custodian standardises to +33612345678 in the transform."),
    ("Consistency", "Country is an ISO-2 code", f"{C}.country", "non-empty value not in {FR, DE, ES, BE}",
     bad_country.sum(), n, "medium", "Custodian",
     f"{df['country'].nunique()} spellings for 4 countries break every country report and VAT split. Custodian maps them; Steward owns the reference list."),
    ("Consistency", "signup_date is YYYY-MM-DD", f"{C}.signup_date", "value not matching ^\\d{4}-\\d{2}-\\d{2}$",
     bad_signup_fmt.sum(), n, "medium", "Custodian",
     "Mixed DD/MM and MM-DD formats get silently mis-parsed (03-04 = 3 April or 4 March?). Custodian converts to ISO."),
    ("Consistency", "birth_date is YYYY-MM-DD", f"{C}.birth_date", "value not matching ^\\d{4}-\\d{2}-\\d{2}$",
     bad_birth_fmt.sum(), n, "medium", "Custodian",
     "Same mixed-format risk as signup_date. Custodian converts to ISO."),
    ("Accuracy", "Birth date is plausible (1906 to today - 18 years)", f"{C}.birth_date", "parsed date < 1906-01-01 or > today - 18 years",
     bad_birth.sum(), n, "high", "Steward",
     "1899-01-01 placeholders and birth dates in 2031: age drives legal checks (minors, consent), so a wrong age is a legal risk. Steward verifies with the customer; Owner fixes the form default."),
    ("Accuracy", "Signup date is not in the future and after birth", f"{C}.signup_date", "parsed signup_date > today or < birth_date",
     bad_signup.sum(), n, "low", "Steward",
     "Only distorts cohort charts. Steward investigates the rows."),
    ("Uniqueness", "order_id is unique", f"{O}.order_id", "rows whose order_id appears more than once",
     dup_order.sum(), n_orders, "high", "Custodian",
     "Critical: duplicated orders double revenue and invoices. Stop the load, keep yesterday's data, Custodian fixes the extract."),
    ("Consistency", "Every order belongs to a known customer", f"{O}.customer_id", "customer_id not found in customers.customer_id (foreign key)",
     orphan.sum(), n_orders, "high", "Steward",
     "Orphan orders cannot be invoiced or attributed. Load but quarantine; Steward finds the missing customers."),
    ("Completeness", "Every order has an order_date", f"{O}.order_date", "order_date is null",
     missing_date.sum(), n_orders, "high", "Custodian",
     "An order without a date falls out of every monthly revenue and VAT period. Custodian fixes the app export."),
    ("Accuracy", "No order dated in the future", f"{O}.order_date", "order_date > today",
     future_order.sum(), n_orders, "high", "Custodian",
     "Orders dated 2027 inflate future revenue: clock/timezone bug in the export. Custodian quarantines and fixes."),
    ("Validity", "Order status is in the allowed list", f"{O}.status", "status not in {pending, shipped, delivered, cancelled, returned}",
     bad_status.sum(), n_orders, "medium", "Custodian",
     "SHIPPED / Delivered / canceled are recoverable spellings: load, fix in transform, log it."),
    ("Accuracy", "Order amount is positive and plausible", f"{O}.total_amount_eur", "total_amount_eur <= 0 or > 5000",
     bad_amount.sum(), n_orders, "high", "Steward",
     "Zero/negative totals (refunds stored as orders?) are money errors. Steward checks with Finance; Owner decides how refunds are recorded."),
    ("Timeliness", "Orders loaded within 24 h", f"{O}.order_date", f"today ({TODAY.date()}) - latest non-future order_date ({latest_valid.date()}) > 1 day; table-level rule (1 batch)",
     stale, 1, "medium", "Custodian",
     "A stale extract makes yesterday's dashboard wrong. Custodian schedules/monitors the load."),
    ("Accuracy", "Payment amount is in euros with decimals", "payments_batch_2.csv.amount", r"amount text not matching ^\d+\.\d{1,2}$ (history: 0 failures)",
     bad_cents.sum(), len(pay_new), "high", "Owner",
     "The cents incident: every amount 100x too big. Critical - stop the load. The payments Owner must sign a data contract fixing the unit."),
]
card = pd.DataFrame(rules, columns=["dimension", "rule_in_plain_words", "column", "how_you_measured_it", "failing_rows",
                                    "total_rows", "severity_high_medium_low", "who_should_fix_owner_steward_custodian",
                                    "justification"])
card["failing_rows"] = card["failing_rows"].astype(int)
card.insert(6, "score_pct", (100 * (1 - card["failing_rows"] / card["total_rows"])).round(1))
card.to_csv("quality_scorecard.csv", index=False, encoding="utf-8")
print(f"\nquality_scorecard.csv written: {len(card)} rules over {card['dimension'].nunique()} dimensions")
print(card[["dimension", "rule_in_plain_words", "failing_rows", "total_rows", "score_pct", "severity_high_medium_low"]].to_string(index=False))
