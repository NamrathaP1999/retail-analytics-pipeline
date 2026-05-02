{{ config(materialized='view') }}

select
    product_id,
    name as product_name,
    category,
    unit_cost,
    unit_price,
    unit_price - unit_cost as unit_margin,
    is_active
from {{ source('bronze', 'products') }}
