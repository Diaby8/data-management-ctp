# CTP 4 - Privacy, Security & Access Control

| File | What it is |
|---|---|
| `classification_matrix.csv` | The 16 columns. |
| `support_tickets_redacted.csv`, `precision_note.md` | Redacted tickets and the precision note. Made by `presidio_scan.py`. |
| `rbac.sql`, `test_access_output.txt` | Access policy, ALL TESTS PASS. |
| `pseudo_kanon.py`, `kanon_note.md` | Hash attack, k-anonymity, the 3 lines. |
| `erase_10423.sql`, `erasure_runbook.md` | Erasure of 10423 and 11233 (same person). |
| `verify_erasure.py`, `verify_*_output.txt` | Proof before / after. |
| `ropa.csv` | The 2 RoPA lines. |
| `retention_policy.md` | Retention policy. |

Run from a folder next to `shopfast-kit/`. My database is on port 5433 (`SHOPFAST_PG_PORT=5433`). The outputs are after the erasure, so ana sees 1231 customers and not 1233.

customer_id is removed from the redacted tickets: with customers_clean.csv (CTP 2) in the same repo it would give the names back.

## Ex 2 - What can ana still see about Camille?

Before the erasure: C., c***@orange.fr, FR, gold, 1990s, and all the orders (9 on the two accounts, 2068.03 EUR). The two accounts are the only ones with these values, so it is easy to see that it is the same person. It is pseudonymised, not anonymous.

## Debrief

- DATA-482: the view for data science stops it. No email, a salted hash, 12 months of orders only, no access to raw.
- This week: remove the customer CSV from the public repo (for us: after the CTP 2 grade), and send the "delete my data" tickets to the DPO.
