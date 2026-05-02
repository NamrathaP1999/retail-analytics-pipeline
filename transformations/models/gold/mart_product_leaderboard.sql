{{ config(materialized='table') }}

-- Per-product leaderboard: net revenue, units sold, returns, and margin.

with orders as (
    select * from {{ ref('fct_orders') }}
),

products as (
    select * from {{ ref('dim_products') }}
),

agg as (
    select
        product_id,
        count(*) as orders_count,
        sum(quantity) as units_sold,
        sum(total_amount) as gross_revenue,
        sum(case when is_returned then refund_amount else 0 end) as refunded_amount,
        sum(case when is_returned then 1 else 0 end) as returned_orders,
        sum(gross_margin) as total_gross_margin
    from orders
    group by product_id
)

select
    p.product_id,
    p.product_name,
    p.category,
    a.orders_count,
    a.units_sold,
    a.gross_revenue,
    a.refunded_amount,
    a.gross_revenue - a.refunded_amount as net_revenue,
    a.total_gross_margin,
    round(a.total_gross_margin / nullif(a.gross_revenue, 0), 4) as effective_margin_pct,
    a.returned_orders,
    round(cast(a.returned_orders as float) / nullif(a.orders_count, 0), 4) as return_rate,
    p.unit_price,
    p.unit_cost,
    p.is_active
from agg a
inner join products p using (product_id)
order by net_revenue desc
