"""Global Search Center."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.ui import no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.risk_engine import compute_risk_scores
from credit_audit_portal.utils.state import get_merged_customer_view, has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Search Center", "Global customer search with advanced filters")

    if not has_data():
        no_data_warning()
        return

    merged = get_merged_customer_view()
    risk_df = compute_risk_scores(merged, st.session_state.change_log, st.session_state.kyc_data)
    df = merged.merge(risk_df[["Customer Code", "Risk Category", "Composite Risk Score"]], on="Customer Code", how="left")

    q = st.text_input("Search by Customer Code, Name, or GSTIN", placeholder="Type to search...")
    col1, col2, col3 = st.columns(3)
    with col1:
        regions = st.multiselect("Region", sorted(df["Region"].dropna().unique()) if "Region" in df.columns else [])
    with col2:
        salespeople = st.multiselect("Salesperson", sorted(df["Salesperson"].dropna().unique()) if "Salesperson" in df.columns else [])
    with col3:
        risks = st.multiselect("Risk Category", ["Low Risk", "Medium Risk", "High Risk", "Critical"])

    lim = st.slider("Credit Limit Range (₹)", 0, int(df["Credit Limit"].max()) if "Credit Limit" in df.columns else 10000000, (0, int(df["Credit Limit"].max()) if "Credit Limit" in df.columns else 10000000))

    result = df.copy()
    if q:
        mask = (
            result["Customer Code"].astype(str).str.contains(q, case=False, na=False)
            | result["Customer Name"].astype(str).str.contains(q, case=False, na=False)
            | result.get("GSTIN", pd.Series(dtype=str)).astype(str).str.contains(q, case=False, na=False)
        )
        result = result[mask]
    if regions:
        result = result[result["Region"].isin(regions)]
    if salespeople:
        result = result[result["Salesperson"].isin(salespeople)]
    if risks:
        result = result[result["Risk Category"].isin(risks)]
    if "Credit Limit" in result.columns:
        result = result[(result["Credit Limit"] >= lim[0]) & (result["Credit Limit"] <= lim[1])]

    st.caption(f"{len(result)} records found")
    render_aggrid(result, key="search_results", export_name="search_results", height=500)
