{{ config(materialized='view') }}

select
    return_id,
    order_id,
    returned_at,
    reason,
    refund_amount,
    date_trunc('day', returned_at) as return_date
from {{ source('bronze', 'returns') }}
