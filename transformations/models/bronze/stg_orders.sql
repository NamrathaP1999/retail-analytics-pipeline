{{ config(materialized='view') }}

select
    order_id,
    customer_id,
    product_id,
    quantity,
    unit_price,
    discount,
    total_amount,
    ordered_at,
    payment_method,
    date_trunc('day', ordered_at) as order_date,
    date_trunc('month', ordered_at) as order_month
from {{ source('bronze', 'orders') }}
