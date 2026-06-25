"""Composite Risk Scoring Engine."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.charts import gauge_chart, risk_distribution, risk_matrix_heatmap, top_risky_bar
from credit_audit_portal.components.ui import no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.risk_engine import compute_risk_scores
from credit_audit_portal.utils.state import get_merged_customer_view, has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Risk Scoring Engine", "Composite risk scores — Credit Breach 30% | Overdue 25% | GSTIN 15% | KYC 15% | Changes 15%")

    if not has_data():
        no_data_warning()
        return

    merged = get_merged_customer_view()
    risk_df = compute_risk_scores(merged, st.session_state.change_log, st.session_state.kyc_data)

    category = st.multiselect("Risk Category", ["Low Risk", "Medium Risk", "High Risk", "Critical"], default=["Low Risk", "Medium Risk", "High Risk", "Critical"])
    filtered = risk_df[risk_df["Risk Category"].isin(category)] if category else risk_df

    avg = filtered["Composite Risk Score"].mean() if not filtered.empty else 0
    c1, c2 = st.columns([1, 2])
    with c1:
        st.plotly_chart(gauge_chart(avg, "Portfolio Risk Score"), use_container_width=True)
    with c2:
        st.plotly_chart(risk_distribution(risk_df), use_container_width=True)

    st.markdown("#### Customer Risk Register")
    render_aggrid(filtered.sort_values("Composite Risk Score", ascending=False), key="risk_scores", export_name="risk_scores")

    v1, v2 = st.columns(2)
    with v1:
        st.plotly_chart(risk_matrix_heatmap(filtered), use_container_width=True)
    with v2:
        st.plotly_chart(top_risky_bar(filtered, 20), use_container_width=True)
