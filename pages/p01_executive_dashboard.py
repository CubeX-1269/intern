"""Executive Dashboard – KPIs, AI insights, visual analytics."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.charts import (
    donut_chart,
    exposure_treemap,
    risk_distribution,
    top_risky_bar,
)
from credit_audit_portal.components.ui import (
    COMPANY_NAME,
    PORTAL_TITLE,
    format_inr,
    glass_panel_end,
    glass_panel_start,
    insight_list,
    kpi_card,
    no_data_warning,
    page_header,
    render_header_bar,
)
from credit_audit_portal.utils.ai_insights import generate_insights
from credit_audit_portal.utils.risk_engine import compute_risk_scores, get_credit_breaches
from credit_audit_portal.utils.state import get_merged_customer_view, has_data
from credit_audit_portal.utils.validators import find_duplicate_codes, validate_gstin


def _missing_kyc_count(kyc_df, customers):
    if kyc_df.empty:
        return sum(1 for _, r in customers.iterrows() if not validate_gstin(r.get("GSTIN"))["valid"])
    from credit_audit_portal.utils.validators import compute_kyc_score
    missing = 0
    for _, row in customers.iterrows():
        code = row.get("Customer Code")
        if code in kyc_df["Customer Code"].values:
            krow = kyc_df[kyc_df["Customer Code"] == code].iloc[0]
            if not compute_kyc_score(krow)["complete"]:
                missing += 1
        else:
            missing += 1
    return missing


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Executive Dashboard", f"{COMPANY_NAME} — Credit & Audit Command Center")

    if not has_data():
        no_data_warning()
        return

    merged = get_merged_customer_view()
    cm = st.session_state.customer_master
    insights = generate_insights(
        merged, st.session_state.ar_aging, st.session_state.sales_transactions,
        st.session_state.change_log, st.session_state.kyc_data,
    )
    breaches = get_credit_breaches(merged)
    risk_df = insights["risk_scores"]
    active = len(cm[cm["Customer Status"].astype(str).str.lower() == "active"]) if "Customer Status" in cm.columns else len(cm)
    exposure = merged["Outstanding Amount"].sum() if "Outstanding Amount" in merged.columns else 0
    avg_limit = cm["Credit Limit"].mean() if "Credit Limit" in cm.columns else 0
    dup_codes = find_duplicate_codes(cm)
    invalid_gstin = sum(1 for g in cm.get("GSTIN", []) if not validate_gstin(g)["valid"])
    missing_kyc = _missing_kyc_count(st.session_state.kyc_data, cm)

    st.markdown("#### Credit KPIs")
    c1, c2, c3, c4 = st.columns(4)
    kpi_card("Total Customers", str(len(cm)), col=c1)
    kpi_card("Active Customers", str(active), tone="positive", col=c2)
    kpi_card("Total Credit Exposure", format_inr(exposure), col=c3)
    kpi_card("Avg Credit Limit", format_inr(avg_limit), col=c4)

    c5, c6, c7 = st.columns(3)
    kpi_card("Exceeding Limit", str(len(breaches)), delta="Requires review", tone="negative", col=c5)
    high_risk = len(risk_df[risk_df["Risk Category"].isin(["High Risk", "Critical"])]) if not risk_df.empty else 0
    kpi_card("High-Risk Customers", str(high_risk), tone="negative", col=c6)
    kpi_card("Overdue w/ Sales", str(insights["kpis"]["overdue_with_sales"]), tone="negative", col=c7)

    st.markdown("#### Audit KPIs")
    a1, a2, a3, a4, a5 = st.columns(5)
    kpi_card("Duplicate Codes", str(dup_codes["Customer Code"].nunique() if not dup_codes.empty else 0), tone="negative", col=a1)
    kpi_card("Invalid GSTINs", str(invalid_gstin), tone="negative", col=a2)
    kpi_card("Missing KYC", str(missing_kyc), tone="negative", col=a3)
    kpi_card("Unauthorized Changes", str(insights["kpis"]["suspicious_changes"]), tone="negative", col=a4)
    overdue_cnt = len(merged[merged.get("Above 180 Days", 0) > 0]) if "Above 180 Days" in merged.columns else 0
    kpi_card("Overdue Customers", str(overdue_cnt), tone="neutral", col=a5)

    col_l, col_r = st.columns([1, 1])
    with col_l:
        glass_panel_start("AI Insights — Observations")
        insight_list(insights["observations"] or ["No critical observations at this time."], "observation")
        glass_panel_end()
    with col_r:
        glass_panel_start("Executive Recommendations")
        insight_list(insights["recommendations"], "recommendation")
        glass_panel_end()

    st.markdown("---")
    v1, v2 = st.columns(2)
    with v1:
        st.plotly_chart(exposure_treemap(merged), use_container_width=True)
    with v2:
        if not risk_df.empty:
            st.plotly_chart(risk_distribution(risk_df), use_container_width=True)
        else:
            st.plotly_chart(donut_chart(["Low", "Medium", "High"], [1, 0, 0], "Risk Distribution"), use_container_width=True)

    if not risk_df.empty:
        st.plotly_chart(top_risky_bar(risk_df, 15), use_container_width=True)
