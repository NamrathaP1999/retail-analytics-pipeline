{{ config(materialized='table') }}

-- Customer LTV mart: lifetime order value, net of refunds, with the signup
-- month used as the cohort key for cohort-based dashboards.

with customers as (
    select * from {{ ref('dim_customers') }}
),

orders as (
    select * from {{ ref('fct_orders') }}
),

agg as (
    select
        customer_id,
        count(*) as lifetime_orders,
        sum(total_amount) as lifetime_gross_revenue,
        sum(case when is_returned then refund_amount else 0 end) as lifetime_refunded,
        sum(total_amount) - sum(case when is_returned then refund_amount else 0 end) as lifetime_net_revenue,
        min(ordered_at) as first_order_at,
        max(ordered_at) as last_order_at
    from orders
    group by customer_id
)

select
    c.customer_id,
    c.full_name,
    c.email,
    c.country_code,
    c.segment,
    c.signup_at,
    c.tenure_days,
    date_trunc('month', c.signup_at) as signup_cohort_month,
    coalesce(a.lifetime_orders, 0) as lifetime_orders,
    coalesce(a.lifetime_gross_revenue, 0) as lifetime_gross_revenue,
    coalesce(a.lifetime_refunded, 0) as lifetime_refunded,
    coalesce(a.lifetime_net_revenue, 0) as lifetime_net_revenue,
    round(
        coalesce(a.lifetime_net_revenue, 0) / nullif(coalesce(a.lifetime_orders, 0), 0),
        2
    ) as avg_order_value,
    a.first_order_at,
    a.last_order_at
from customers c
left join agg a using (customer_id)
