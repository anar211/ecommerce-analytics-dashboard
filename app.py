"""Streamlit dashboard: `streamlit run app.py`"""
from __future__ import annotations

from datetime import date

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics.data import ensure_dataset
from analytics.queries import Analytics

st.set_page_config(page_title="E-commerce Analytics", page_icon="🛒", layout="wide")
ACCENT = "#4C6EF5"


@st.cache_resource
def get_analytics() -> Analytics:
    return Analytics(ensure_dataset("data/shop.db"))


a = get_analytics()
lo, hi = (date.fromisoformat(d) for d in a.date_range())

with st.sidebar:
    st.title("🛒 E-commerce Analytics")
    st.caption("Synthetic demo data · SQL + Python")
    period = st.date_input("Period", (date(hi.year, 1, 1), hi), min_value=lo, max_value=hi)
    if len(period) != 2:
        st.stop()
    d_from, d_to = (d.isoformat() for d in period)
    st.markdown("**SQL behind every chart** lives in [`sql/`](sql/).")

k = a.kpis(d_from, d_to)
cols = st.columns(6)
cols[0].metric("Revenue", f"{k['revenue']:,.0f}")
cols[1].metric("Gross margin", f"{k['gross_margin_pct']}%")
cols[2].metric("Orders", f"{k['orders']:,.0f}")
cols[3].metric("Avg order value", f"{k['avg_order_value']:,.2f}")
cols[4].metric("Repeat customers", f"{k['repeat_customer_pct']}%")
cols[5].metric("Return rate", f"{k['return_rate_pct']}%")

tab_sales, tab_customers, tab_products, tab_marketing = st.tabs(
    ["📈 Sales", "👥 Customers", "📦 Products", "📣 Marketing"])

with tab_sales:
    m = a.monthly(d_from, d_to)
    fig = go.Figure()
    fig.add_bar(x=m.month, y=m.new_customer_revenue, name="New customers", marker_color="#91A7FF")
    fig.add_bar(x=m.month, y=m.returning_customer_revenue, name="Returning customers",
                marker_color=ACCENT)
    fig.update_layout(barmode="stack", title="Monthly revenue: new vs returning customers",
                      legend=dict(orientation="h", y=1.1), height=420)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(m, hide_index=True, width="stretch")

with tab_customers:
    left, right = st.columns([3, 2])
    with left:
        coh = a.cohorts(str(lo), d_to, max_months=12)
        fig = px.imshow(coh, text_auto=".0f", aspect="auto", color_continuous_scale="Blues",
                        labels=dict(x="Months since first order", y="Cohort", color="%"),
                        title="Cohort retention, % of customers who ordered again")
        fig.update_layout(height=520)
        st.plotly_chart(fig, width="stretch")
    with right:
        rfm = a.rfm(d_to)
        fig = px.treemap(rfm, path=["segment"], values="total_revenue", color="avg_recency_days",
                         color_continuous_scale="RdYlGn_r", title="RFM segments by revenue")
        fig.update_layout(height=520)
        st.plotly_chart(fig, width="stretch")
    st.dataframe(rfm, hide_index=True, width="stretch")

with tab_products:
    abc = a.abc(d_from, d_to)
    fig = px.bar(abc, x="product", y="revenue", color="abc_class",
                 color_discrete_map={"A": ACCENT, "B": "#91A7FF", "C": "#DBE4FF"},
                 title="ABC analysis: products by revenue")
    fig.add_scatter(x=abc["product"], y=abc["cumulative_share_pct"], yaxis="y2",
                    name="Cumulative %", mode="lines+markers", line=dict(color="#E8590C"))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="%"),
                      height=460)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(abc, hide_index=True, width="stretch")

with tab_marketing:
    ch = a.channels(d_from, d_to)
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.bar(ch, x="channel", y="cac", title="Customer acquisition cost (CAC)",
                           color_discrete_sequence=[ACCENT]), width="stretch")
    c2.plotly_chart(px.bar(ch, x="channel", y="romi_pct", title="ROMI, %",
                           color_discrete_sequence=["#12B886"]), width="stretch")
    st.dataframe(ch, hide_index=True, width="stretch")
    st.caption("ROMI = (gross profit from customers acquired in the period − spend) / spend.")
