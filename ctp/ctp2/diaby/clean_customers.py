"""CTP 2 - Exercise 2: Python mirror of openrefine_customers_recipe.json, step by step.
Produces customers_clean.csv from the ORIGINAL customers.csv. The OpenRefine recipe is the reference;
this script exists to check the result (and the GX-style rules at the end) without opening OpenRefine.
Run from the 02_CTP2 folder:  python clean_customers.py
"""
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_csv("../shopfast-kit/data/customers.csv", dtype=str, keep_default_na=False)
print("Original rows:", len(df))

# 1. Exact duplicate rows: sort by customer_id, blank down, remove blank rows
df = df.sort_values("customer_id", kind="stable").reset_index(drop=True)
df = df[df["customer_id"] != df["customer_id"].shift()].reset_index(drop=True)
print("After removing duplicate rows:", len(df))


# 2. Names: trim + collapse spaces + titlecase (OpenRefine toTitlecase = capitalise each space-separated word)
def name(v: str) -> str:
    v = re.sub(r"\s+", " ", v.strip())
    if v in (v.upper(), v.lower()):
        v = " ".join(w[:1].upper() + w[1:].lower() for w in v.split(" "))
    return v


df["first_name"] = df["first_name"].map(name)
df["last_name"] = df["last_name"].map(name)

# 3. Email
df["email"] = df["email"].str.strip().str.lower()

# 4. Country -> ISO-2 (same mapping as the mass edit)
COUNTRY = {"France": "FR", "fr": "FR", "france": "FR", "FRA": "FR", "DEU": "DE", "Allemagne": "DE", "Germany": "DE",
           "Spain": "ES", "Espagne": "ES", "es": "ES", "Belgium": "BE", "BEL": "BE", "Belgique": "BE"}
df["country"] = df["country"].str.strip().replace(COUNTRY)


# 5. Dates -> YYYY-MM-DD
def iso(v: str) -> str:
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", v):          # 25/03/2024 (day first)
        d, m, y = v.split("/"); return f"{y}-{m}-{d}"
    if re.fullmatch(r"\d{2}-\d{2}-\d{4}", v):          # 03-25-2024 (month first)
        m, d, y = v.split("-"); return f"{y}-{m}-{d}"
    if re.fullmatch(r"\d{4}/\d{2}/\d{2}", v):          # 2024/03/25
        return v.replace("/", "-")
    return v


df["signup_date"] = df["signup_date"].map(iso)
df["birth_date"] = df["birth_date"].map(iso)

# 6. Loyalty tier
df["loyalty_tier"] = df["loyalty_tier"].str.strip().str.lower().str.replace("platinium", "platinum")

# 7. French postal codes with 4 digits -> leading 0
fr4 = (df["country"] == "FR") & (df["postal_code"].str.len() == 4)
df.loc[fr4, "postal_code"] = "0" + df.loc[fr4, "postal_code"]


# 8. Phones -> +33612345678
def phone(v: str) -> str:
    if not v:
        return v
    v = re.sub(r"[^0-9+]", "", v)
    if v.startswith("0033"):
        return "+33" + v[4:]
    if v.startswith("0") and len(v) == 10:
        return "+33" + v[1:]
    return v


df["phone"] = df["phone"].map(phone)

# 9. Flag duplicate emails (flag, do not delete)
dup = (df["email"] != "") & df["email"].duplicated(keep=False)
df.insert(4, "is_duplicate_email", dup.map({True: "true", False: "false"}))

df.to_csv("customers_clean.csv", index=False, encoding="utf-8")
print("customers_clean.csv written:", df.shape)

# --- Checks on the clean file ---
checks = {
    "customer_id unique": df["customer_id"].is_unique,
    "country only FR/DE/ES/BE or blank": df["country"].isin(["FR", "DE", "ES", "BE", ""]).all(),
    "dates ISO": df["signup_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}").all() and df["birth_date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}").all(),
    "loyalty tier in list": df["loyalty_tier"].isin(["bronze", "silver", "gold", "platinum"]).all(),
    "FR postal codes 5 digits": df.loc[df["country"] == "FR", "postal_code"].str.fullmatch(r"\d{5}").all(),
    "phones +<digits> or blank": df["phone"].str.fullmatch(r"(\+\d{8,15})?").all(),
}
for k, v in checks.items():
    print(f"{'OK ' if v else 'KO '} {k}")
print("Rows flagged is_duplicate_email:", (df["is_duplicate_email"] == "true").sum())
print("Remaining (not auto-fixable, for the Steward): blank emails", (df["email"] == "").sum(),
      "| invalid emails", (~df["email"].str.match(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$") & (df["email"] != "")).sum(),
      "| blank country", (df["country"] == "").sum())
