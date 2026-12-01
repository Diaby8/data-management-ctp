{% docs gross_revenue %}
**Gross revenue (EUR)** — total amount paid by the customer for an order, VAT included, shipping included, before refunds.
Owner: Head of Sales · Steward: Karim Benali · Status: approved (2026-11-10)
{% enddocs %}

{% docs net_revenue %}
**Net revenue (EUR)** - gross revenue minus refunds, excluding VAT. Shipping fees stay in.
Formula: (gross_revenue_eur - refunded_eur) / 1.20
Example: 120 paid, no refund = 100. 120 paid and 24 refunded = 80.
Owner: Paul Girard (Head of Finance) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}

{% docs active_customer %}
**Active customer** - account with at least one non-cancelled order in the last 12 months.
Rule: status <> 'cancelled' and order_date > D - interval 12 month and order_date <= D (D = report date), on fct_orders.
Example: on 2026-11-30, last order on 2026-03-26 = active, last order on 2025-09-23 = not active. Total: 1069.
Owner: Sara Martin (Head of Sales) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}

{% docs churned_customer %}
**Churned customer** - account that already had a non-cancelled order, but none in the last 12 months.
Rule: max(order_date) <= D - interval 12 month, on non-cancelled orders up to D.
Example: on 2026-11-30, last order on 2025-09-23 = churned. Total: 143. The 21 accounts with no order at all or only cancelled ones are not churned.
Owner: Sara Martin (Head of Sales) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}

{% docs customer %}
**Customer** - one account in the shop (one customer_id), even if it never bought anything.
Rule: count(distinct customer_id) in stg_customers.
Example: 1233 customers. A person with 2 accounts counts as 2.
Owner: Sara Martin (Head of Sales) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}

{% docs order %}
**Order** - a purchase made by one customer, identified by one order_id, whatever its status.
Rule: count(distinct order_id) in stg_orders.
Example: 5200 orders, 434 of them cancelled, so 4766 non-cancelled.
Owner: Sara Martin (Head of Sales) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}

{% docs recently_active_customer_6m %}
**Recently active customer (6 months)** - account with at least one non-cancelled order in the last 6 months. For Sales campaigns only.
Rule: same as active customer with 6 months.
Example: 764 on 2026-11-30.
Owner: Sara Martin (Head of Sales) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}

{% docs net_sales_incl_vat %}
**Net sales incl. VAT (EUR)** - what the customer paid minus refunds, VAT included. Used by the Sales team.
Formula: gross_revenue_eur - refunded_eur
Example: 120 paid and 24 refunded = 96.
Owner: Sara Martin (Head of Sales) · Steward: Karim Benali · Status: approved (2026-12-01)
{% enddocs %}
