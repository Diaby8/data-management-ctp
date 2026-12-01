-- cents incident: fails if an amount is too big or has no decimals in the raw file
-- history: min 13.70, max 1400.79, and every amount has a decimal point
select cast(payment_id as varchar) as payment_id, cast(amount as varchar) as amount
from {{ ref('stg_payments') }}
where amount > 2000

union all

select payment_id, amount
from {{ source('shopfast_raw', 'payments') }}
where amount is null or not regexp_full_match(amount, '[0-9]+\.[0-9]{1,2}')
