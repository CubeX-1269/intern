"""KYC & GSTIN Validation module."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.charts import donut_chart, kyc_compliance_bar
from credit_audit_portal.components.ui import no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.validators import (
    KYC_REQUIRED,
    compute_kyc_score,
    find_duplicate_gstins,
    validate_gstin,
    validate_gstin_series,
)
from credit_audit_portal.utils.state import has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("KYC & GSTIN Validation", "Tax ID validation and KYC document completeness")

    if not has_data():
        no_data_warning()
        return

    cm = st.session_state.customer_master.copy()
    kyc_df = st.session_state.kyc_data

    gstin_results = validate_gstin_series(cm["GSTIN"])
    cm["GSTIN Status"] = gstin_results["issue"]
    cm["GSTIN Valid"] = gstin_results["valid"]

    invalid = cm[~cm["GSTIN Valid"]]
    dup_gstin = find_duplicate_gstins(cm)

    scores = []
    for _, row in cm.iterrows():
        code = row["Customer Code"]
        if not kyc_df.empty and code in kyc_df["Customer Code"].values:
            krow = kyc_df[kyc_df["Customer Code"] == code].iloc[0]
            result = compute_kyc_score(krow)
        else:
            result = {"score": 0, "missing": KYC_REQUIRED, "complete": False}
        scores.append({"Customer Code": code, "Customer Name": row.get("Customer Name"), "KYC Score": result["score"], "Missing Docs": ", ".join(result["missing"]) or "None"})
    score_df = pd.DataFrame(scores)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Invalid GSTIN", len(invalid))
    c2.metric("Duplicate GSTIN", dup_gstin["GSTIN"].nunique() if not dup_gstin.empty else 0)
    c3.metric("Incomplete KYC", len(score_df[score_df["KYC Score"] < 100]))
    c4.metric("Avg KYC Score", f"{score_df['KYC Score'].mean():.1f}%")

    tab1, tab2, tab3 = st.tabs(["GSTIN Issues", "KYC Gaps", "Compliance Dashboard"])
    with tab1:
        render_aggrid(invalid, key="gstin_invalid", export_name="invalid_gstin")
        st.markdown("#### Duplicate GSTIN Records")
        render_aggrid(dup_gstin, key="gstin_dup", export_name="duplicate_gstin")
    with tab2:
        gaps = score_df[score_df["KYC Score"] < 100]
        render_aggrid(gaps, key="kyc_gaps", export_name="kyc_gaps")
    with tab3:
        v1, v2 = st.columns(2)
        with v1:
            valid_cnt = len(cm[cm["GSTIN Valid"]])
            st.plotly_chart(donut_chart(["Valid", "Invalid"], [valid_cnt, len(invalid)], "GSTIN Compliance"), use_container_width=True)
        with v2:
            st.plotly_chart(kyc_compliance_bar(score_df), use_container_width=True)
