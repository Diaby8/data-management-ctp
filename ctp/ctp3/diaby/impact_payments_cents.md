1. What breaks: stg_payments, fct_orders and dim_customers, then the Sales dashboard, the Finance report and the churn model (`dbt ls --select source:shopfast_raw.payments+`).
2. Effect: refunds are multiplied by 100, so on our data net revenue goes from 889,648.68 to -12,163,102.78 EUR. Gross revenue doesn't move because it comes from orders, and a batch with only captured payments (like payments_batch_2) changes nothing on the dashboard, so nobody sees it.
3. Who to warn: Paul Girard (Finance, payments), Sara Martin (Sales), the Data Science team (churn model) and Karim Benali (steward).
4. Test to add: amount <= 2000 and always a decimal point in the raw file (`tests/assert_payments_amount_in_euros.sql`). It passes on the 4902 payments and fails with payments_batch_2. The test currency = EUR is not enough.
5. Who approves: Paul Girard, after Sara and Data Science agree. It is a breaking change, so add a column amount_cents, let everyone migrate, then remove amount.
