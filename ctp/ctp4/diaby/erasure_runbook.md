# Erasure runbook - request DSAR-2026-014 (customer 10423)

**Deadline:** one month from receipt (GDPR art. 12.3): email of 1 Dec 2026 -> 1 Jan 2027.
Problem: ticket 30421 (2 Oct 2026) already asked to delete everything, so the real deadline was 2 Nov 2026. We are 29 days late. We found no trace that this ticket was sent to the DPO.

**Owner of the decision:** Sara Martin (Head of Sales, owner of customers in CTP 3)   **DPO informed on:** 1 Dec 2026 (email sent to privacy@shopfast.example)   **Executed by (custodian):** diaby   **Steward:** Karim Benali

## 1. Identify the person (all accounts!)
| System / table | How we searched | IDs found |
|---|---|---|
| raw.customers | same email, same phone, or same name + birth date (case ignored) | 10423 and 11233 |
| raw.orders | customer_id | 7 orders (10423) + 2 orders (11233) |
| raw.support_tickets | customer_id + email in the text | 30421, 30422 |
| raw.marketing_campaign_export | customer_id + email | 1 line (10423) |

Not the same person: tickets 30008 and 30268 (same first name), customers 10388 and 10538 (same last name).

## 2. Inventory of her data (use lineage from CTP 3 + your inventory from the CM 2 lab)
| Where | What | Action: DELETE / ANONYMISE / KEEP | Legal reason if kept | Rows |
|---|---|---|---|---|
| raw.customers | identity, contact, consent, tier | ANONYMISE (line emptied, both accounts) | the number stays because the orders use it | 2 |
| raw.orders | number, date, amount | KEEP | accounting, 10 years (Code de commerce L123-22, GDPR art. 17.3.b) | 9 |
| raw.order_items | products, prices | KEEP | same | 15 |
| raw.payments | date, method, amount | KEEP | same | 9 |
| raw.payments | card_last4 | ANONYMISE | | 5 of the 9 |
| raw.support_tickets | message, agent_notes, customer_id | ANONYMISE | | 2 |
| raw.marketing_campaign_export | email, first name, tier | DELETE | | 1 |
| analytics.customers and its 3 views | identity, birth year | DELETE | | 2 |
| analytics.orders | customer_id | ANONYMISE (not needed for accounting) | | 9 |
| dbt DuckDB file | dim_customers 2, fct_orders 9 | DELETE, **to do** | | 11 |
| CSV files of the kit (2 folders + zip) | everything | DELETE, **to do** (the kit is still needed for the next labs) | | all |
| customers_clean.csv from CTP 2 (laptop, zip) | both accounts | DELETE, **to do** | | 2 per copy |
| customers_clean.csv on GitHub (public repo!) | both accounts + all other customers | DELETE with the history, **to do** (file asked for CTP 2, kept until it is graded; fake data) | | 2 |
| pii_findings and precision_sample (CTP 4) | text of the findings | DELETE, **to do** (not in Git) | | |
| Backups and logs | no backup in the kit | VACUUM FULL done, run the script again after a restore | | |

The orders we keep are pseudonymised, not anonymous: they still have the customer number. Only the admin can read raw.

## 3. Execution (SQL file name, date, who)
`erase_10423.sql`, 1 Dec 2026, diaby with shopfast_admin. One transaction, 10 lines in governance.erasure_log (no name, email or customer number in it).
Before COMMIT the script looks for her email, phone, address and name in all the tables and cancels everything if it finds one. We tested it without the marketing DELETE: "Erasure cancelled: 1 trace(s) left in raw.marketing_campaign_export".

## 4. Verification (queries proving nothing is left, Presidio re-scan)
`verify_erasure.py`, outputs in `verify_before_output.txt` and `verify_erasure_output.txt`.

| Check | Before | After |
|---|---|---|
| customers with identity | 2 | 0 |
| card digits | 5 | 0 |
| tickets linked to her | 2 | 0 |
| marketing list | 1 | 0 |
| analytics.customers | 2 | 0 |
| analytics.orders linked to her | 9 | 0 |
| orders / payments kept | 9 / 9 | 9 / 9 |
| Presidio findings on her 2 tickets | 8 | 0 |

Still to do before 1 Jan 2027:
- remove customers_clean.csv from GitHub as soon as CTP 2 is graded, the DPO checks if it is a breach to notify (art. 33, 72 h)
- clean the CSV files and rebuild the DuckDB file (after the last lab)
- ask marketing to remove her from the email tool
- order 700159 is still "shipped" since 15 Oct: check that she received it
- order 702773 (4 Mar 2025) is older than account 11233 (20 Jun 2025): data error, tell the steward

## 5. Answer to the customer (5 lines: what was deleted, what is kept and why, until when)

Dear Camille,

1. You already asked us on 2 October (ticket 30421) and we did not answer in time. We are sorry. You can complain to the CNIL (www.cnil.fr).
2. Deleted on 1 December 2026 in our database, for your two accounts: name, email, phone, birth date, address, card digits, your two messages and your line in the marketing list.
3. Kept: your 9 orders and their payments, without your name. The law asks us to keep them 10 years, until 31 December 2035 (orders of 2025) and 31 December 2036 (orders of 2026).
4. Not finished: copies in work files, in a code repository that was public, and in our email tool. We will delete them before 1 January 2027 and write to you when it is done.
5. Your marketing consent is withdrawn. If you still receive an email, or if you did not receive order 700159, write to privacy@shopfast.example.
