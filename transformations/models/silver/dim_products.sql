{{ config(materialized='table') }}

select
    product_id,
    product_name,
    category,
    unit_cost,
    unit_price,
    unit_margin,
    case
        when unit_price > 0 then round(unit_margin / unit_price, 4)
        else 0
    end as margin_pct,
    is_active
from {{ ref('stg_products') }}
