"""Export Center – Excel, CSV, PDF audit reports."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.ui import COMPANY_NAME, no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.ai_insights import generate_insights
from credit_audit_portal.utils.export_handler import (
    build_executive_report,
    df_to_csv_bytes,
    df_to_excel_bytes,
    generate_audit_pdf,
)
from credit_audit_portal.utils.risk_engine import (
    compute_risk_scores,
    get_credit_breaches,
    get_overdue_with_sales,
    get_suspicious_changes,
)
from credit_audit_portal.utils.state import get_merged_customer_view, has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Export Center", f"Generate audit reports and data exports — {COMPANY_NAME}")

    if not has_data():
        no_data_warning()
        return

    merged = get_merged_customer_view()
    insights = generate_insights(
        merged, st.session_state.ar_aging, st.session_state.sales_transactions,
        st.session_state.change_log, st.session_state.kyc_data,
    )
    breaches = get_credit_breaches(merged)
    suspicious = get_suspicious_changes(st.session_state.change_log)
    overdue = get_overdue_with_sales(merged, st.session_state.sales_transactions)
    risk_df = compute_risk_scores(merged, st.session_state.change_log, st.session_state.kyc_data)
    findings = risk_df[risk_df["Risk Category"].isin(["High Risk", "Critical"])].head(50)

    summary, actions = build_executive_report(insights["kpis"], findings)

    st.markdown("#### Executive Audit Report (PDF)")
    pdf_bytes = generate_audit_pdf(
        title="Credit Control Audit Report",
        summary_lines=summary,
        findings=findings,
        action_points=actions,
        company_name=COMPANY_NAME,
    )
    st.download_button(
        "Download Audit Report (PDF)",
        data=pdf_bytes,
        file_name="cap_ai_credit_audit_report.pdf",
        mime="application/pdf",
        type="primary",
    )

    st.markdown("#### Data Exports")
    exports = {
        "Customer Master (Merged)": merged,
        "Credit Breaches": breaches,
        "Suspicious Changes": suspicious,
        "Overdue Analysis": overdue,
        "Risk Scores": risk_df,
    }
    for name, df in exports.items():
        if df.empty:
            continue
        c1, c2 = st.columns(2)
        slug = name.lower().replace(" ", "_")
        with c1:
            st.download_button(f"{name} — Excel", df_to_excel_bytes(df, name), f"{slug}.xlsx", key=f"x_{slug}")
        with c2:
            st.download_button(f"{name} — CSV", df_to_csv_bytes(df), f"{slug}.csv", key=f"c_{slug}")

    st.markdown("#### Report Preview")
    st.markdown("**Executive Summary**")
    for line in summary:
        st.markdown(f"- {line}")
    st.markdown("**Management Action Points**")
    for i, point in enumerate(actions, 1):
        st.markdown(f"{i}. {point}")
