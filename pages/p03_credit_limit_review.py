"""Credit Limit Review – breaches and override approvals."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.charts import aging_heatmap, exposure_treemap, gauge_chart
from credit_audit_portal.components.ui import format_inr, no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.risk_engine import get_credit_breaches, get_override_approvals
from credit_audit_portal.utils.state import get_merged_customer_view, has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Credit Limit Review", "Credit limit breaches, override approvals & exposure analysis")

    if not has_data():
        no_data_warning()
        return

    merged = get_merged_customer_view()
    breaches = get_credit_breaches(merged)
    overrides = get_override_approvals(breaches, st.session_state.sales_transactions)

    c1, c2, c3 = st.columns(3)
    with c1:
        avg_score = overrides["Override Risk Score"].mean() if not overrides.empty else 0
        st.plotly_chart(gauge_chart(avg_score, "Avg Override Risk"), use_container_width=True)
    with c2:
        st.metric("Credit Breaches", len(breaches))
    with c3:
        st.metric("Override Cases", len(overrides))

    sev = st.multiselect("Filter Severity", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])
    display = breaches[breaches["Severity"].isin(sev)] if not breaches.empty and sev else breaches

    st.markdown("#### Credit Limit Breaches")
    render_aggrid(display, key="breaches", export_name="credit_breaches")

    st.markdown("#### Override Approval Exceptions")
    render_aggrid(overrides, key="overrides", export_name="override_exceptions")

    v1, v2 = st.columns(2)
    with v1:
        st.plotly_chart(aging_heatmap(merged), use_container_width=True)
    with v2:
        st.plotly_chart(exposure_treemap(merged), use_container_width=True)
