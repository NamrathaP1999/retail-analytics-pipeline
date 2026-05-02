{{ config(materialized='table') }}

-- Silver customer dimension: one row per customer with derived tenure fields.

select
    customer_id,
    full_name,
    email,
    country_code,
    segment,
    signup_at,
    cast(signup_at as date) as signup_date,
    date_diff('day', signup_at, current_timestamp)::int as tenure_days
from {{ ref('stg_customers') }}
