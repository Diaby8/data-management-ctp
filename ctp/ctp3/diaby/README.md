# CTP 3 - Catalog, Lineage & Glossary

| File | What it is |
|---|---|
| `_staging.yml`, `_marts.yml` | Docs, owners, PII tags and tests for the 7 models. |
| `exposures.yml` | The 3 exposures. |
| `impact_payments_cents.md` | Impact note for the payments team. |
| `assert_payments_amount_in_euros.sql` | The test proposed in the note, goes in `shopfast_dbt/tests/`. |
| `glossary_template.csv`, `glossary.md` | The 5 terms + 2 extra terms so Sales keeps its own view. |
| `data_dictionary_template.csv` | The 15 columns of stg_orders and stg_payments. |
| `data_dictionary_from_dbt.csv` | Output of `export_dictionary.py`. |

Output of `python check_governance.py` (7 problems before starting):

```
Models: 7 | documented columns: 58/58
GOVERNANCE CHECK: PASSED
```

`dbt build` gives 49 PASS and 3 WARN. The warnings are errors in the data: 11 orders without date, 14 orders with an unknown customer, 4 order lines with an unknown product.

## Sales vs Finance

| | Sales | Finance | Decision |
|---|---|---|---|
| Active = order in the last | 6 months | 12 months | 12 months |
| Cancelled orders | not mentioned | excluded | excluded |
| VAT in net revenue | kept | removed | removed |
| Shipping | not mentioned | kept | kept |

On 30 Nov 2026 the Sales rule gives 801 active customers, the company rule gives 1069.

## Dictionary vs dbt export (Ex 4)

Not in the export: type, nullable, example, allowed values (they are in the tests but the script doesn't read them), source system. The unit is only in the description. The export has domain and tier, our template doesn't.

## Problems found in the models

- fct_orders counts 298 orders with no payment (58187.13 EUR net)
- 20% VAT is used for every country
- last_order_date in dim_customers includes cancelled and future orders, so we can't use it alone for "active"
