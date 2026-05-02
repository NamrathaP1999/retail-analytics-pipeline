{{ config(materialized='table') }}

-- Daily and monthly revenue rollup with gross margin and active-customer counts.
-- Excludes returned orders from the "net" amounts.

with orders as (
    select * from {{ ref('fct_orders') }}
)

select
    order_date,
    order_month,
    count(*) as orders_count,
    count(distinct customer_id) as active_customers,
    sum(total_amount) as gross_revenue,
    sum(case when is_returned then refund_amount else 0 end) as refunded_amount,
    sum(total_amount) - sum(case when is_returned then refund_amount else 0 end) as net_revenue,
    sum(gross_margin) as gross_margin,
    round(
        (sum(total_amount) - sum(case when is_returned then refund_amount else 0 end))
        / nullif(count(*), 0),
        2
    ) as avg_order_value
from orders
group by order_date, order_month
