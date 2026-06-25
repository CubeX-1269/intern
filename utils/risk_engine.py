"""Composite risk scoring engine."""
from __future__ import annotations

import logging
from datetime import datetime, time

import numpy as np
import pandas as pd

from credit_audit_portal.utils.validators import (
    KYC_REQUIRED,
    find_duplicate_codes,
    find_duplicate_gstins,
    validate_gstin,
)

logger = logging.getLogger(__name__)

WEIGHTS = {
    "credit_breach": 0.30,
    "overdue_balance": 0.25,
    "invalid_gstin": 0.15,
    "missing_kyc": 0.15,
    "suspicious_changes": 0.15,
}


def _classify(score: float) -> str:
    if score >= 75:
        return "Critical"
    if score >= 50:
        return "High Risk"
    if score >= 25:
        return "Medium Risk"
    return "Low Risk"


def credit_breach_score(customer: pd.Series) -> float:
    limit = pd.to_numeric(customer.get("Credit Limit", 0), errors="coerce") or 0
    outstanding = pd.to_numeric(customer.get("Outstanding Amount", 0), errors="coerce") or 0
    if limit <= 0:
        return 100.0 if outstanding > 0 else 0.0
    ratio = outstanding / limit
    if ratio > 1.5:
        return 100.0
    if ratio > 1.0:
        return 70.0 + min(30.0, (ratio - 1.0) * 60)
    if ratio > 0.8:
        return 40.0
    return 0.0


def overdue_score(customer: pd.Series) -> float:
    above_180 = pd.to_numeric(customer.get("Above 180 Days", 0), errors="coerce") or 0
    outstanding = pd.to_numeric(customer.get("Outstanding Amount", 0), errors="coerce") or 0
    if outstanding <= 0:
        return 0.0
    ratio = above_180 / outstanding if outstanding else 0
    if ratio > 0.5:
        return 100.0
    if ratio > 0.25:
        return 70.0
    if above_180 > 0:
        return 40.0
    return 0.0


def gstin_score(gstin) -> float:
    result = validate_gstin(gstin)
    return 0.0 if result["valid"] else 100.0


def kyc_score_row(row: pd.Series, kyc_df: pd.DataFrame) -> float:
    code = row.get("Customer Code")
    if kyc_df.empty or code not in kyc_df.get("Customer Code", pd.Series()).values:
        pan_ok = bool(str(row.get("PAN", "")).strip())
        gst_ok = validate_gstin(row.get("GSTIN"))["valid"]
        missing = sum(1 for _ in KYC_REQUIRED)
        if pan_ok and gst_ok:
            return 50.0
        return 100.0
    kyc_row = kyc_df[kyc_df["Customer Code"] == code].iloc[0]
    present = sum(
        1 for doc in KYC_REQUIRED
        if str(kyc_row.get(doc, "")).strip().lower() in ("yes", "y", "true", "1", "available", "uploaded")
    )
    return round((1 - present / len(KYC_REQUIRED)) * 100, 1)


def suspicious_change_score(change_log: pd.DataFrame, customer_code: str) -> float:
    if change_log.empty:
        return 0.0
    cl = change_log[change_log["Customer Code"].astype(str) == str(customer_code)].copy()
    if cl.empty:
        return 0.0
    score = 0.0
    cl["Change Date"] = pd.to_datetime(cl["Change Date"], errors="coerce")
    for _, row in cl.iterrows():
        old_lim = pd.to_numeric(row.get("Old Credit Limit", 0), errors="coerce") or 0
        new_lim = pd.to_numeric(row.get("New Credit Limit", 0), errors="coerce") or 0
        old_days = pd.to_numeric(row.get("Old Credit Days", 0), errors="coerce") or 0
        new_days = pd.to_numeric(row.get("New Credit Days", 0), errors="coerce") or 0
        if old_lim > 0 and (new_lim - old_lim) / old_lim > 0.5:
            score = max(score, 80.0)
        if old_days > 0 and (new_days - old_days) / old_days > 0.3:
            score = max(score, 60.0)
        dt = row.get("Change Date")
        if pd.notna(dt) and hasattr(dt, "hour"):
            if dt.hour < 8 or dt.hour >= 20:
                score = max(score, 50.0)
    recent = cl[cl["Change Date"] >= (pd.Timestamp.now() - pd.Timedelta(days=30))]
    if len(recent) >= 3:
        score = max(score, 70.0)
    return score


def compute_risk_scores(
    customers: pd.DataFrame,
    change_log: pd.DataFrame,
    kyc_df: pd.DataFrame,
) -> pd.DataFrame:
    if customers.empty:
        return pd.DataFrame()
    rows = []
    for _, cust in customers.iterrows():
        cb = credit_breach_score(cust)
        od = overdue_score(cust)
        gs = gstin_score(cust.get("GSTIN"))
        ks = kyc_score_row(cust, kyc_df)
        sc = suspicious_change_score(change_log, cust.get("Customer Code"))
        composite = (
            cb * WEIGHTS["credit_breach"]
            + od * WEIGHTS["overdue_balance"]
            + gs * WEIGHTS["invalid_gstin"]
            + ks * WEIGHTS["missing_kyc"]
            + sc * WEIGHTS["suspicious_changes"]
        )
        rows.append({
            "Customer Code": cust.get("Customer Code"),
            "Customer Name": cust.get("Customer Name"),
            "Region": cust.get("Region", ""),
            "Credit Breach Score": round(cb, 1),
            "Overdue Score": round(od, 1),
            "GSTIN Score": round(gs, 1),
            "KYC Score": round(ks, 1),
            "Change Audit Score": round(sc, 1),
            "Composite Risk Score": round(composite, 1),
            "Risk Category": _classify(composite),
        })
    return pd.DataFrame(rows)


def get_credit_breaches(customers: pd.DataFrame) -> pd.DataFrame:
    if customers.empty:
        return pd.DataFrame()
    df = customers.copy()
    df["Credit Limit"] = pd.to_numeric(df["Credit Limit"], errors="coerce").fillna(0)
    df["Outstanding Amount"] = pd.to_numeric(df.get("Outstanding Amount", 0), errors="coerce").fillna(0)
    breached = df[df["Outstanding Amount"] > df["Credit Limit"]].copy()
    if breached.empty:
        return breached

    def severity(row):
        ratio = row["Outstanding Amount"] / row["Credit Limit"] if row["Credit Limit"] > 0 else 999
        if ratio > 1.5:
            return "High"
        if ratio > 1.1:
            return "Medium"
        return "Low"

    breached["Severity"] = breached.apply(severity, axis=1)
    breached["Excess Amount"] = breached["Outstanding Amount"] - breached["Credit Limit"]
    breached["Breach %"] = ((breached["Outstanding Amount"] / breached["Credit Limit"] - 1) * 100).round(1)
    return breached


def get_overdue_with_sales(
    customers: pd.DataFrame,
    sales: pd.DataFrame,
    days_window: int = 90,
) -> pd.DataFrame:
    if customers.empty:
        return pd.DataFrame()
    df = customers.copy()
    df["Above 180 Days"] = pd.to_numeric(df.get("Above 180 Days", 0), errors="coerce").fillna(0)
    overdue = df[df["Above 180 Days"] > 0].copy()
    if overdue.empty or sales.empty:
        overdue["Recent Sales Amount"] = 0.0
        overdue["Recent Invoice Count"] = 0
        return overdue

    sales = sales.copy()
    sales["Invoice Date"] = pd.to_datetime(sales["Invoice Date"], errors="coerce")
    sales["Invoice Amount"] = pd.to_numeric(sales["Invoice Amount"], errors="coerce").fillna(0)
    cutoff = pd.Timestamp.now() - pd.Timedelta(days=days_window)
    recent = sales[sales["Invoice Date"] >= cutoff]
    agg = recent.groupby("Customer Code").agg(
        Recent_Sales_Amount=("Invoice Amount", "sum"),
        Recent_Invoice_Count=("Invoice No", "count"),
    ).reset_index()
    agg.columns = ["Customer Code", "Recent Sales Amount", "Recent Invoice Count"]
    result = overdue.merge(agg, on="Customer Code", how="left")
    result["Recent Sales Amount"] = result["Recent Sales Amount"].fillna(0)
    result["Recent Invoice Count"] = result["Recent Invoice Count"].fillna(0).astype(int)
    result["Risk Flag"] = np.where(
        result["Recent Sales Amount"] > 0,
        "High Risk - Overdue >180 days with recent sales",
        "Overdue - No recent sales",
    )
    return result


def get_suspicious_changes(change_log: pd.DataFrame) -> pd.DataFrame:
    if change_log.empty:
        return pd.DataFrame()
    cl = change_log.copy()
    cl["Change Date"] = pd.to_datetime(cl["Change Date"], errors="coerce")
    flags = []
    for idx, row in cl.iterrows():
        reasons = []
        old_lim = pd.to_numeric(row.get("Old Credit Limit", 0), errors="coerce") or 0
        new_lim = pd.to_numeric(row.get("New Credit Limit", 0), errors="coerce") or 0
        old_days = pd.to_numeric(row.get("Old Credit Days", 0), errors="coerce") or 0
        new_days = pd.to_numeric(row.get("New Credit Days", 0), errors="coerce") or 0
        if old_lim > 0 and (new_lim - old_lim) / old_lim > 0.5:
            reasons.append("Credit Limit increased >50%")
        if old_days > 0 and (new_days - old_days) / old_days > 0.3:
            reasons.append("Credit Days increased >30%")
        dt = row.get("Change Date")
        if pd.notna(dt) and hasattr(dt, "hour") and (dt.hour < 8 or dt.hour >= 20):
            reasons.append("Change outside business hours")
        if reasons:
            r = row.to_dict()
            r["Flag Reason"] = "; ".join(reasons)
            r["Risk Level"] = "High" if len(reasons) >= 2 else "Medium"
            flags.append(r)
    if not flags:
        return pd.DataFrame()
    result = pd.DataFrame(flags)
    code_counts = cl.groupby("Customer Code").size()
    multi = code_counts[code_counts >= 3].index
    recent_cutoff = pd.Timestamp.now() - pd.Timedelta(days=30)
    recent_multi = cl[(cl["Customer Code"].isin(multi)) & (cl["Change Date"] >= recent_cutoff)]
    for code in recent_multi["Customer Code"].unique():
        mask = result["Customer Code"] == code
        if mask.any():
            result.loc[mask, "Flag Reason"] = result.loc[mask, "Flag Reason"] + "; Multiple changes within 30 days"
            result.loc[mask, "Risk Level"] = "High"
    return result


def get_override_approvals(breaches: pd.DataFrame, sales: pd.DataFrame) -> pd.DataFrame:
    """Customers with sales despite credit limit breach."""
    if breaches.empty or sales.empty:
        return pd.DataFrame()
    breach_codes = set(breaches["Customer Code"].astype(str))
    sales = sales.copy()
    sales["Invoice Date"] = pd.to_datetime(sales["Invoice Date"], errors="coerce")
    sales["Invoice Amount"] = pd.to_numeric(sales["Invoice Amount"], errors="coerce").fillna(0)
    recent = sales[sales["Customer Code"].astype(str).isin(breach_codes)]
    if recent.empty:
        return pd.DataFrame()
    agg = recent.groupby("Customer Code").agg(
        Post_Breach_Sales=("Invoice Amount", "sum"),
        Invoice_Count=("Invoice No", "count"),
        Last_Invoice=("Invoice Date", "max"),
    ).reset_index()
    result = breaches.merge(agg, on="Customer Code", how="inner")
    result["Override Risk Score"] = (
        result["Excess Amount"] / result["Credit Limit"].replace(0, 1) * 50
        + result["Post_Breach_Sales"] / result["Credit Limit"].replace(0, 1) * 50
    ).clip(0, 100).round(1)
    return result
