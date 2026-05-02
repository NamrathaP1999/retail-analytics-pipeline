{{ config(materialized='table') }}

-- Return rate and refund loss by product category, useful for merchandising
-- and operations teams tracking quality issues.

with orders as (
    select
        o.order_id,
        o.quantity,
        o.total_amount,
        o.is_returned,
        o.refund_amount,
        p.category
    from {{ ref('fct_orders') }} o
    inner join {{ ref('dim_products') }} p using (product_id)
)

select
    category,
    count(*) as orders_count,
    sum(case when is_returned then 1 else 0 end) as returned_orders,
    round(
        cast(sum(case when is_returned then 1 else 0 end) as float) / nullif(count(*), 0),
        4
    ) as return_rate,
    sum(total_amount) as gross_revenue,
    sum(case when is_returned then refund_amount else 0 end) as refund_loss,
    round(
        sum(case when is_returned then refund_amount else 0 end)
        / nullif(sum(total_amount), 0),
        4
    ) as refund_loss_pct
from orders
group by category
order by return_rate desc
