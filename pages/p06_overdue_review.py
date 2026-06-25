"""Long Overdue Customer Review – >180 days with recent sales."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.charts import aging_heatmap, scatter_overdue, top_risky_bar
from credit_audit_portal.components.ui import format_inr, no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.risk_engine import get_overdue_with_sales
from credit_audit_portal.utils.state import get_merged_customer_view, has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Long Overdue Customer Review", "Customers overdue >180 days with recent sales activity")

    if not has_data():
        no_data_warning()
        return

    merged = get_merged_customer_view()
    overdue = get_overdue_with_sales(merged, st.session_state.sales_transactions)
    high_risk = overdue[overdue.get("Recent Sales Amount", 0).fillna(0) > 0] if not overdue.empty else overdue

    c1, c2, c3 = st.columns(3)
    c1.metric("Overdue >180 Days", len(overdue))
    c2.metric("High Risk (Recent Sales)", len(high_risk))
    c3.metric("Total Overdue Exposure", format_inr(overdue["Above 180 Days"].sum()) if not overdue.empty else "₹0")

    filter_risk = st.checkbox("Show only high-risk (recent sales)", value=False)
    display = high_risk if filter_risk else overdue

    st.markdown("#### Overdue Customer Register")
    render_aggrid(display, key="overdue", export_name="overdue_customers")

    st.markdown("#### Top 20 Risky Customers")
    if not high_risk.empty:
        top = high_risk.nlargest(20, "Recent Sales Amount")
        st.plotly_chart(top_risky_bar(top.assign(**{"Composite Risk Score": top["Recent Sales Amount"]})), use_container_width=True)

    v1, v2 = st.columns(2)
    with v1:
        st.plotly_chart(scatter_overdue(overdue), use_container_width=True)
    with v2:
        st.plotly_chart(aging_heatmap(overdue), use_container_width=True)
