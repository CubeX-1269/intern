"""Session state management for Credit Audit Portal."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import streamlit as st

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
LOGO_PATH = ASSETS_DIR / "logo.png"
LOGO_FALLBACK = ASSETS_DIR / "company_logo.png"
DEFAULT_LOGO = ASSETS_DIR / "default_logo.svg"
LOGS_DIR = ROOT / "logs"
TEMPLATES_DIR = ROOT / "templates"

COLUMN_SCHEMAS = {
    "customer_master": [
        "Customer Code", "Customer Name", "GSTIN", "PAN", "Credit Limit",
        "Credit Days", "Region", "Salesperson", "Customer Status", "Created Date",
    ],
    "ar_aging": [
        "Customer Code", "Outstanding Amount", "0-30 Days", "31-60 Days",
        "61-90 Days", "91-180 Days", "Above 180 Days",
    ],
    "sales_transactions": [
        "Invoice No", "Customer Code", "Invoice Date", "Invoice Amount",
    ],
    "change_log": [
        "User", "Change Date", "Customer Code", "Old Credit Limit", "New Credit Limit",
        "Old Credit Days", "New Credit Days",
    ],
}

KYC_COLUMNS = ["PAN Doc", "GST Certificate", "Trade License", "Address Proof"]


def init_session() -> None:
    defaults = {
        "authenticated": False,
        "user_name": "",
        "user_role": "Auditor",
        "theme": "dark",
        "customer_master": pd.DataFrame(),
        "ar_aging": pd.DataFrame(),
        "sales_transactions": pd.DataFrame(),
        "change_log": pd.DataFrame(),
        "kyc_data": pd.DataFrame(),
        "import_log": [],
        "logo_bytes": None,
        "logo_path": str(_resolve_logo_path()),
        "demo_loaded": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if not st.session_state.demo_loaded and st.session_state.customer_master.empty:
        _load_demo_if_needed()


def _resolve_logo_path() -> Path:
    for candidate in (LOGO_PATH, LOGO_FALLBACK, DEFAULT_LOGO):
        if candidate.exists():
            return candidate
    return LOGO_PATH


def _load_demo_if_needed() -> None:
    """Auto-load demo datasets so the portal works out of the box."""
    try:
        from credit_audit_portal.utils.import_handler import load_demo_data
        load_demo_data()
        st.session_state.demo_loaded = True
        logger.info("Demo datasets auto-loaded on first session")
    except Exception as exc:
        logger.warning("Could not auto-load demo data: %s", exc)


def logout() -> None:
    st.session_state.authenticated = False
    st.session_state.user_name = ""


def has_data() -> bool:
    return not st.session_state.customer_master.empty


def get_merged_customer_view() -> pd.DataFrame:
    """Merge customer master with AR aging for analysis."""
    cm = st.session_state.customer_master.copy()
    ar = st.session_state.ar_aging.copy()
    if cm.empty:
        return pd.DataFrame()
    if ar.empty:
        cm["Outstanding Amount"] = 0.0
        cm["Above 180 Days"] = 0.0
        return cm
    merged = cm.merge(ar, on="Customer Code", how="left", suffixes=("", "_ar"))
    for col in ["Outstanding Amount", "0-30 Days", "31-60 Days", "61-90 Days", "91-180 Days", "Above 180 Days"]:
        if col in merged.columns:
            merged[col] = pd.to_numeric(merged[col], errors="coerce").fillna(0)
    return merged


def append_import_log(message: str, level: str = "info") -> None:
    from datetime import datetime
    st.session_state.import_log.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "level": level,
        "message": message,
    })
    logger.log(getattr(logging, level.upper(), logging.INFO), message)
