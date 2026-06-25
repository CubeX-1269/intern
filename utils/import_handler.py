"""Data import handler for Excel/CSV files."""
from __future__ import annotations

import io
import logging
from typing import Optional

import pandas as pd
import streamlit as st

from credit_audit_portal.utils.state import COLUMN_SCHEMAS, append_import_log

logger = logging.getLogger(__name__)

DATASET_KEYS = {
    "customer_master": "customer_master",
    "ar_aging": "ar_aging",
    "sales_transactions": "sales_transactions",
    "change_log": "change_log",
}


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _validate_columns(df: pd.DataFrame, dataset: str) -> tuple[pd.DataFrame, list[str]]:
    required = COLUMN_SCHEMAS.get(dataset, [])
    missing = [c for c in required if c not in df.columns]
    if missing:
        return df, missing
    extra = [c for c in df.columns if c not in required]
    return df[required + [c for c in df.columns if c in extra]], []


def read_uploaded_file(uploaded_file) -> Optional[pd.DataFrame]:
    if uploaded_file is None:
        return None
    name = uploaded_file.name.lower()
    try:
        if name.endswith(".csv"):
            return pd.read_csv(uploaded_file)
        if name.endswith((".xlsx", ".xls")):
            return pd.read_excel(uploaded_file, engine="openpyxl" if name.endswith(".xlsx") else None)
        append_import_log(f"Unsupported file format: {name}", "error")
        return None
    except Exception as exc:
        logger.exception("Import failed")
        append_import_log(f"Failed to read {name}: {exc}", "error")
        return None


def import_dataset(df: pd.DataFrame, dataset: str) -> bool:
    if df is None or df.empty:
        append_import_log(f"No data to import for {dataset}", "warning")
        return False
    df = _normalize_columns(df.copy())
    df, missing = _validate_columns(df, dataset)
    if missing:
        append_import_log(f"Missing columns for {dataset}: {', '.join(missing)}", "error")
        return False

    if dataset == "customer_master":
        df["Credit Limit"] = pd.to_numeric(df["Credit Limit"], errors="coerce").fillna(0)
        df["Credit Days"] = pd.to_numeric(df["Credit Days"], errors="coerce").fillna(0)
        df["Created Date"] = pd.to_datetime(df["Created Date"], errors="coerce")
        kyc_cols = [c for c in df.columns if c in ("PAN Doc", "GST Certificate", "Trade License", "Address Proof")]
        if kyc_cols:
            st.session_state.kyc_data = df[["Customer Code"] + kyc_cols].copy()

    if dataset == "ar_aging":
        for col in ["Outstanding Amount", "0-30 Days", "31-60 Days", "61-90 Days", "91-180 Days", "Above 180 Days"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if dataset == "sales_transactions":
        df["Invoice Date"] = pd.to_datetime(df["Invoice Date"], errors="coerce")
        df["Invoice Amount"] = pd.to_numeric(df["Invoice Amount"], errors="coerce").fillna(0)

    if dataset == "change_log":
        df["Change Date"] = pd.to_datetime(df["Change Date"], errors="coerce")
        for col in ["Old Credit Limit", "New Credit Limit", "Old Credit Days", "New Credit Days"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    st.session_state[dataset] = df
    append_import_log(f"Successfully imported {len(df)} rows into {dataset.replace('_', ' ').title()}", "info")
    return True


def load_demo_data() -> None:
    """Load sample demo datasets for exploration."""
    from credit_audit_portal.utils.sample_data import generate_demo_datasets
    data = generate_demo_datasets()
    for key, df in data.items():
        if key == "kyc_data":
            st.session_state.kyc_data = df
        else:
            st.session_state[key] = df
    append_import_log("Demo datasets loaded successfully", "info")
