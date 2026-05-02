{{ config(materialized='table') }}

-- Silver fact table for orders enriched with product margin economics and
-- a boolean flag indicating whether the order was subsequently returned.

with orders as (
    select * from {{ ref('stg_orders') }}
),

products as (
    select
        product_id,
        unit_cost as product_unit_cost
    from {{ ref('stg_products') }}
),

returned as (
    select
        order_id,
        refund_amount,
        returned_at
    from {{ ref('stg_returns') }}
)

select
    o.order_id,
    o.customer_id,
    o.product_id,
    o.quantity,
    o.unit_price,
    o.discount,
    o.total_amount,
    o.ordered_at,
    o.order_date,
    o.order_month,
    o.payment_method,
    round(p.product_unit_cost * o.quantity, 2) as total_cost,
    round(o.total_amount - p.product_unit_cost * o.quantity, 2) as gross_margin,
    (r.order_id is not null) as is_returned,
    coalesce(r.refund_amount, 0.0) as refund_amount,
    r.returned_at
from orders o
left join products p on p.product_id = o.product_id
left join returned r on r.order_id = o.order_id
