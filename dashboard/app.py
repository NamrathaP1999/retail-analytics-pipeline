"""Retail analytics Streamlit dashboard.

Reads the gold marts from DuckDB and renders a multi-page KPI experience
covering revenue, product performance, customer LTV cohorts, and returns.

Run it:

.. code-block:: bash

    streamlit run dashboard/app.py
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

DEFAULT_DUCKDB_PATH = Path("data/warehouse.duckdb")


@st.cache_resource(show_spinner=False)
def connect(database_path: Path) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(database_path), read_only=True)


@st.cache_data(ttl=300, show_spinner=False)
def query(_con: duckdb.DuckDBPyConnection, sql: str) -> pd.DataFrame:
    return _con.execute(sql).fetchdf()


def format_currency(value: float) -> str:
    return f"${value:,.2f}"


def format_percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def kpi_header(con: duckdb.DuckDBPyConnection) -> None:
    daily = query(
        con,
        """
        select
            sum(gross_revenue) as gross_revenue,
            sum(net_revenue) as net_revenue,
            sum(refunded_amount) as refunded_amount,
            sum(orders_count) as orders_count,
            sum(gross_margin) as gross_margin
        from gold.fct_daily_revenue
        """,
    ).iloc[0]

    customers_count = query(
        con, "select count(*) as c from gold.mart_customer_ltv"
    ).iloc[0]["c"]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Gross revenue", format_currency(daily["gross_revenue"]))
    col2.metric("Net revenue", format_currency(daily["net_revenue"]))
    col3.metric("Gross margin", format_currency(daily["gross_margin"]))
    col4.metric("Total orders", f"{int(daily['orders_count']):,}")
    col5.metric("Customers", f"{int(customers_count):,}")


def revenue_section(con: duckdb.DuckDBPyConnection) -> None:
    st.subheader("Revenue over time")
    df = query(
        con,
        """
        select
            order_date,
            gross_revenue,
            net_revenue,
            refunded_amount,
            orders_count,
            active_customers,
            gross_margin,
            avg_order_value
        from gold.fct_daily_revenue
        order by order_date
        """,
    )

    if df.empty:
        st.info("No revenue data yet. Run `make pipeline` to populate the warehouse.")
        return

    df["order_date"] = pd.to_datetime(df["order_date"])

    fig = px.line(
        df,
        x="order_date",
        y=["gross_revenue", "net_revenue"],
        labels={"value": "USD", "order_date": "Date", "variable": "Metric"},
        title="Daily gross vs. net revenue",
    )
    st.plotly_chart(fig, use_container_width=True)

    monthly = (
        df.groupby(pd.Grouper(key="order_date", freq="MS"))
        .agg(
            orders_count=("orders_count", "sum"),
            active_customers=("active_customers", "sum"),
            avg_order_value=("avg_order_value", "mean"),
        )
        .reset_index()
    )
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(
            monthly,
            x="order_date",
            y="orders_count",
            title="Monthly orders",
            labels={"order_date": "Month", "orders_count": "Orders"},
        )
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.line(
            monthly,
            x="order_date",
            y="avg_order_value",
            markers=True,
            title="Average order value (monthly mean)",
            labels={"order_date": "Month", "avg_order_value": "USD"},
        )
        st.plotly_chart(fig, use_container_width=True)


def product_section(con: duckdb.DuckDBPyConnection) -> None:
    st.subheader("Product leaderboard")
    df = query(
        con,
        """
        select
            product_name,
            category,
            units_sold,
            net_revenue,
            effective_margin_pct,
            return_rate
        from gold.mart_product_leaderboard
        order by net_revenue desc
        limit 20
        """,
    )
    if df.empty:
        st.info("No product data yet.")
        return

    fig = px.bar(
        df,
        x="net_revenue",
        y="product_name",
        color="category",
        orientation="h",
        title="Top 20 products by net revenue",
        labels={"net_revenue": "Net revenue (USD)", "product_name": "Product"},
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

    display = df.copy()
    display["net_revenue"] = display["net_revenue"].map(format_currency)
    display["effective_margin_pct"] = display["effective_margin_pct"].map(format_percent)
    display["return_rate"] = display["return_rate"].map(format_percent)
    st.dataframe(display, use_container_width=True, hide_index=True)


def customer_section(con: duckdb.DuckDBPyConnection) -> None:
    st.subheader("Customer lifetime value")
    df = query(
        con,
        """
        select
            signup_cohort_month,
            count(*) as customers,
            round(avg(lifetime_net_revenue), 2) as avg_ltv,
            round(sum(lifetime_net_revenue), 2) as total_ltv
        from gold.mart_customer_ltv
        group by signup_cohort_month
        order by signup_cohort_month
        """,
    )
    if df.empty:
        st.info("No customer data yet.")
        return

    df["signup_cohort_month"] = pd.to_datetime(df["signup_cohort_month"])
    fig = px.area(
        df,
        x="signup_cohort_month",
        y="total_ltv",
        title="Total lifetime net revenue by signup cohort",
        labels={"signup_cohort_month": "Cohort month", "total_ltv": "Total LTV (USD)"},
    )
    st.plotly_chart(fig, use_container_width=True)

    segment = query(
        con,
        """
        select
            segment,
            count(*) as customers,
            round(avg(lifetime_net_revenue), 2) as avg_ltv
        from gold.mart_customer_ltv
        group by segment
        order by avg_ltv desc
        """,
    )
    st.caption("LTV by segment")
    st.dataframe(segment, use_container_width=True, hide_index=True)


def returns_section(con: duckdb.DuckDBPyConnection) -> None:
    st.subheader("Return rate by category")
    df = query(
        con,
        """
        select
            category,
            orders_count,
            returned_orders,
            return_rate,
            gross_revenue,
            refund_loss,
            refund_loss_pct
        from gold.mart_return_rate_by_category
        order by return_rate desc
        """,
    )
    if df.empty:
        st.info("No return data yet.")
        return

    fig = px.bar(
        df,
        x="category",
        y="return_rate",
        color="refund_loss_pct",
        title="Return rate and refund loss by category",
        labels={"return_rate": "Return rate", "category": "Category"},
    )
    st.plotly_chart(fig, use_container_width=True)

    display = df.copy()
    display["return_rate"] = display["return_rate"].map(format_percent)
    display["refund_loss_pct"] = display["refund_loss_pct"].map(format_percent)
    display["gross_revenue"] = display["gross_revenue"].map(format_currency)
    display["refund_loss"] = display["refund_loss"].map(format_currency)
    st.dataframe(display, use_container_width=True, hide_index=True)


def main() -> None:
    st.set_page_config(
        page_title="Retail Analytics Pipeline",
        page_icon=None,
        layout="wide",
    )
    st.title("Retail Analytics Pipeline")
    st.caption("DuckDB + dbt + Streamlit | powered by the gold marts")

    database_path = Path(os.environ.get("DBT_DUCKDB_PATH", DEFAULT_DUCKDB_PATH))

    if not database_path.exists():
        st.warning(
            f"Warehouse not found at `{database_path}`. "
            "Run `make pipeline` first to generate data, ingest it, and build the dbt models."
        )
        return

    con = connect(database_path)

    try:
        kpi_header(con)
        st.divider()
        tab_revenue, tab_products, tab_customers, tab_returns = st.tabs(
            ["Revenue", "Products", "Customers", "Returns"]
        )
        with tab_revenue:
            revenue_section(con)
        with tab_products:
            product_section(con)
        with tab_customers:
            customer_section(con)
        with tab_returns:
            returns_section(con)
    except duckdb.CatalogException as exc:
        st.error(
            "Could not read the gold marts. Did you run `dbt build` after ingestion?\n\n"
            f"Detail: {exc}"
        )


if __name__ == "__main__":
    main()
