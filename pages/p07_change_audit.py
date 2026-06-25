"""Credit Master Change Audit Trail."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.charts import change_timeline, change_trend, user_leaderboard
from credit_audit_portal.components.ui import no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.risk_engine import get_suspicious_changes
from credit_audit_portal.utils.state import has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Credit Master Change Audit", "Suspicious credit limit and credit days modifications")

    cl = st.session_state.change_log
    if cl.empty:
        no_data_warning("Import Change Log data or load demo datasets.")
        return

    suspicious = get_suspicious_changes(cl)
    user_filter = st.multiselect("Filter by User", sorted(cl["User"].unique()), default=sorted(cl["User"].unique()))
    filtered = cl[cl["User"].isin(user_filter)]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Changes", len(filtered))
    c2.metric("Suspicious Flags", len(suspicious))
    c3.metric("Unique Users", filtered["User"].nunique())

    tab1, tab2 = st.tabs(["Suspicious Changes", "Full Change Log"])
    with tab1:
        render_aggrid(suspicious, key="suspicious", export_name="suspicious_changes")
    with tab2:
        render_aggrid(filtered, key="changelog", export_name="change_log")

    v1, v2, v3 = st.columns(3)
    with v1:
        st.plotly_chart(change_timeline(filtered), use_container_width=True)
    with v2:
        st.plotly_chart(user_leaderboard(filtered), use_container_width=True)
    with v3:
        st.plotly_chart(change_trend(filtered), use_container_width=True)
