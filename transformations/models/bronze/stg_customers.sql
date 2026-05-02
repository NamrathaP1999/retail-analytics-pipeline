-- Bronze staging: pass-through view over the raw customers table.
-- Renames snake_case columns into the conventions used by silver and gold.

{{ config(materialized='view') }}

select
    customer_id,
    full_name,
    lower(email) as email,
    country_code,
    signup_at,
    segment
from {{ source('bronze', 'customers') }}
