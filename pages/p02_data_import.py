"""Data Import Center – Excel/CSV upload and templates."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from credit_audit_portal.components.ui import page_header, render_header_bar, PORTAL_TITLE, COMPANY_NAME
from credit_audit_portal.utils.export_handler import df_to_excel_bytes
from credit_audit_portal.utils.import_handler import import_dataset, load_demo_data, read_uploaded_file
from credit_audit_portal.utils.state import TEMPLATES_DIR, append_import_log, has_data

TEMPLATES = TEMPLATES_DIR


def _template_download(name: str, label: str):
    path = TEMPLATES / name
    if path.exists():
        st.download_button(label, data=path.read_bytes(), file_name=name, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.caption(f"{label} — run: python credit_audit_portal/scripts/generate_templates.py")


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Excel Import Center", f"Import customer master, aging, sales & change log data — {COMPANY_NAME}")

    st.info("Supported formats: **XLSX**, **XLS**, **CSV** — drag and drop files below.")

    if st.button("Load Demo Datasets", type="primary"):
        load_demo_data()
        st.success("Demo datasets loaded. Navigate to Executive Dashboard to explore.")
        st.rerun()

    st.markdown("#### Download Sample Templates")
    t1, t2, t3, t4 = st.columns(4)
    with t1:
        _template_download("customer_master_template.xlsx", "Customer Master")
    with t2:
        _template_download("ar_aging_template.xlsx", "AR Aging")
    with t3:
        _template_download("sales_transactions_template.xlsx", "Sales Transactions")
    with t4:
        _template_download("change_log_template.xlsx", "Change Log")

    datasets = {
        "Customer Master": "customer_master",
        "Accounts Receivable Aging": "ar_aging",
        "Sales Transactions": "sales_transactions",
        "Change Log": "change_log",
    }

    for label, key in datasets.items():
        st.markdown(f"#### {label}")
        uploaded = st.file_uploader(
            f"Upload {label}",
            type=["xlsx", "xls", "csv"],
            key=f"upload_{key}",
            help=f"Drag and drop {label} file here",
        )
        if uploaded:
            df = read_uploaded_file(uploaded)
            if df is not None and not df.empty:
                st.dataframe(df.head(5), use_container_width=True)
                if st.button(f"Import {label}", key=f"import_{key}"):
                    if import_dataset(df, key):
                        st.success(f"{label} imported successfully ({len(df)} rows).")
                        st.rerun()

    if has_data():
        st.success(f"Customer master loaded: {len(st.session_state.customer_master)} records.")

    if st.session_state.import_log:
        st.markdown("#### Import Log")
        for entry in reversed(st.session_state.import_log[-20:]):
            icon = "ℹ️" if entry["level"] == "info" else ("⚠️" if entry["level"] == "warning" else "❌")
            st.caption(f"{icon} [{entry['time']}] {entry['message']}")
