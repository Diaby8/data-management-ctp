"""CTP 4 - Exercise 3: pseudonymisation is not anonymisation.
Run from 04_CTP4:  python pseudo_kanon.py
"""
import hashlib, hmac, secrets
from pathlib import Path
import pandas as pd

c = pd.read_csv("../shopfast-kit/data/customers.csv", dtype=str).drop_duplicates()
c["email"] = c["email"].str.strip().str.lower()
c = c[c["email"].notna()].copy()


def sha(e):
    return hashlib.sha256(e.encode()).hexdigest()


# ---------- Part A ----------
# A1: the key is in a file outside Git
KEY_FILE = Path.home() / ".shopfast_hmac_key"
if not KEY_FILE.exists():
    KEY_FILE.write_text(secrets.token_hex(32))
SECRET = KEY_FILE.read_text().strip().encode()


def mac(e):
    return hmac.new(SECRET, e.encode(), hashlib.sha256).hexdigest()


c["email_sha256"] = c["email"].map(sha)
c["email_hmac"] = c["email"].map(mac)

leaked = pd.read_csv("../shopfast-kit/data/marketing_campaign_export.csv", dtype=str)["email"].dropna()
leaked = leaked.str.strip().str.lower()
attacker = set(leaked.map(sha))
print(f"Part A - {len(leaked)} leaked emails, {len(c)} customers")
print("  SHA-256:", c["email_sha256"].isin(attacker).sum())
print("  HMAC:", c["email_hmac"].isin(attacker).sum())            # A2: 0, the attacker doesn't have the key
print("  HMAC if the key is stolen:", c["email_hmac"].isin(set(leaked.map(mac))).sum())

# ---------- Part B ----------
COUNTRY = {"FR": "FR", "FRANCE": "FR", "FRA": "FR", "DE": "DE", "GERMANY": "DE", "ALLEMAGNE": "DE", "DEU": "DE",
           "ES": "ES", "SPAIN": "ES", "ESPAGNE": "ES", "BE": "BE", "BELGIUM": "BE", "BELGIQUE": "BE", "BEL": "BE"}
c["birth_year"] = c["birth_date"].str.extract(r"(\d{4})")[0].astype(float)
c["loyalty_tier"] = c["loyalty_tier"].str.strip().str.lower().replace("platinium", "platinum")
c["country"] = c["country"].str.strip().str.upper().map(COUNTRY)
c["department"] = c["postal_code"].str[:2]
c["decade"] = c["birth_year"] // 10 * 10


def k_people(qi):
    # people and not rows: the same person can have 2 accounts with the same email
    return c.groupby(qi, dropna=False)["email"].transform("nunique")


print("Part B")
for label, qi in [("start", ["postal_code", "birth_year", "loyalty_tier"]),
                  ("B1", ["department", "decade", "loyalty_tier"]),
                  ("B2", ["country", "decade", "loyalty_tier"])]:
    k = k_people(qi)
    print(f"  {label} {qi}: k=1 {(k == 1).sum()}, k<5 {(k < 5).sum()}, k<10 {(k < 10).sum()}")

# B3: remove the groups with k < 5 (k is the one of B2)
lost = c[k < 5]
print(f"  B3: {len(lost)} rows lost of {len(c)} ({len(lost) / len(c):.1%}), min k = {k[k >= 5].min()}")
print((lost["country"].value_counts() / c["country"].value_counts()).round(2).to_string())
