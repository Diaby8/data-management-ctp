# ShopFast - Data Retention Policy (draft)

**Version:** 0.1 · **Owner:** Sara Martin (Head of Sales) · **Approved by DPO on:** not yet (draft) · **Review:** every 12 months

## 1. Purpose and scope
GDPR art. 5.1.e: we keep personal data only as long as we need it. Covers PostgreSQL (raw, analytics), the dbt DuckDB file, CSV files and exports, the email tool, logs and backups.

## 2. Retention schedule
| Data category | Example tables | Retention period | Starts from | Legal or business reason | Action at the end (delete / anonymise / archive) |
|---|---|---|---|---|---|
| Customer account | raw.customers | 3 years | last order or login | CNIL recommendation (inactive customers) | anonymise |
| Orders & invoices | raw.orders, raw.payments | 10 years, card_last4 13 months | end of the accounting year (card: payment date) | Code de commerce L123-22 (card: time to dispute a payment) | archive after 3 years, then delete. card_last4: empty |
| Support tickets | raw.support_tickets | 2 years, IBAN and card numbers redacted at once | ticket closed | legal guarantee of 2 years | anonymise (text and customer_id) |
| Marketing lists | raw.marketing_campaign_export | 3 years, 30 days for an export file | last contact (file: creation) | consent, CNIL recommendation | delete, at once if consent is withdrawn |
| Analytics aggregates | marts | no limit if k >= 10 | | anonymous data only | remove the small groups |
| Logs & backups | access logs, pg_dump, governance.erasure_log | logs 12 months, backups 30 days, erasure log 5 years | creation | security, recovery, proof | delete. After a restore, run the erasures again |

## 3. Legal hold
Deletion stops in case of dispute, audit or police request. The DPO and Legal decide together, not the person who runs the purge. Each hold is recorded in a table `governance.legal_hold` (to create): number, tables, reason, who decided, start date, review date. The purge job reads it first. A hold is reviewed every 3 months.

## 4. Roles (RACI)
| Step | Owner | DPO | Custodian | Steward |
|---|---|---|---|---|
| Define the periods | A | C | C | R |
| Approve | R | A | I | I |
| Run the purge (monthly) | A | I | R | I |
| Check the purge | I | A | | R |

The one who runs the purge doesn't check it.

## 5. Evidence
- governance.erasure_log: request, date, user, table, action, reason, rows. No personal data.
- every month, a query counts the rows that are too old. Expected: 0, or a legal hold.
- test_access.py after each change of rights, and one restore test per year.
