"""AI-powered audit insights generator."""
from __future__ import annotations

from typing import Any

import pandas as pd

from credit_audit_portal.utils.risk_engine import (
    compute_risk_scores,
    get_credit_breaches,
    get_overdue_with_sales,
    get_suspicious_changes,
)
from credit_audit_portal.utils.validators import find_duplicate_codes, find_duplicate_gstins, validate_gstin


def generate_insights(
    customers: pd.DataFrame,
    ar_aging: pd.DataFrame,
    sales: pd.DataFrame,
    change_log: pd.DataFrame,
    kyc_df: pd.DataFrame,
) -> dict[str, Any]:
    merged = customers.copy()
    if not ar_aging.empty:
        ar_cols = [c for c in ar_aging.columns if c != "Customer Code"]
        missing_ar = [c for c in ar_cols if c not in merged.columns]
        if missing_ar:
            merged = merged.merge(ar_aging[["Customer Code"] + missing_ar], on="Customer Code", how="left")
    for col in ["Outstanding Amount", "Above 180 Days"]:
        if col in merged.columns:
            merged[col] = pd.to_numeric(merged[col], errors="coerce").fillna(0)
        else:
            merged[col] = 0.0

    breaches = get_credit_breaches(merged)
    dup_codes = find_duplicate_codes(customers)
    invalid_gstin = sum(1 for g in customers.get("GSTIN", []) if not validate_gstin(g)["valid"])
    dup_gstin = find_duplicate_gstins(customers)
    suspicious = get_suspicious_changes(change_log)
    overdue_sales = get_overdue_with_sales(merged, sales)
    high_risk_overdue = overdue_sales[
        overdue_sales.get("Recent Sales Amount", pd.Series([0])).fillna(0) > 0
    ] if not overdue_sales.empty else pd.DataFrame()

    exposure_increase = 0.0
    if not change_log.empty:
        cl = change_log.copy()
        cl["delta"] = pd.to_numeric(cl["New Credit Limit"], errors="coerce").fillna(0) - pd.to_numeric(
            cl["Old Credit Limit"], errors="coerce"
        ).fillna(0)
        exposure_increase = cl[cl["delta"] > 0]["delta"].sum()

    total_exposure = pd.to_numeric(merged.get("Outstanding Amount", 0), errors="coerce").fillna(0).sum()
    risk_scores = compute_risk_scores(merged, change_log, kyc_df)
    critical = len(risk_scores[risk_scores["Risk Category"] == "Critical"]) if not risk_scores.empty else 0

    observations = []
    if len(breaches) > 0:
        observations.append(f"{len(breaches)} customers exceeded approved credit limits.")
    if len(dup_gstin) > 0:
        observations.append(f"{dup_gstin['GSTIN'].nunique()} duplicate GSTINs detected across {len(dup_gstin)} records.")
    if invalid_gstin > 0:
        observations.append(f"{invalid_gstin} customer records contain invalid or blank GSTINs.")
    if len(high_risk_overdue) > 0:
        observations.append(
            f"{len(high_risk_overdue)} customers overdue more than 180 days continue receiving sales."
        )
    if exposure_increase > 0:
        cr = exposure_increase / 1e7 if exposure_increase >= 1e7 else exposure_increase / 1e5
        unit = "Cr" if exposure_increase >= 1e7 else "L"
        observations.append(f"Credit limit changes increased exposure by ₹{cr:.1f} {unit}.")
    if len(suspicious) > 0:
        observations.append(f"{len(suspicious)} suspicious credit master changes require audit follow-up.")
    if len(dup_codes) > 0:
        observations.append(f"{dup_codes['Customer Code'].nunique()} duplicate customer codes found in master data.")
    if critical > 0:
        observations.append(f"{critical} customers classified as Critical risk requiring immediate attention.")

    recommendations = []
    if len(breaches) > 0:
        recommendations.append(
            "Initiate credit committee review for all accounts with outstanding exceeding approved limits."
        )
    if invalid_gstin > 0 or len(dup_gstin) > 0:
        recommendations.append(
            "Deploy automated GSTIN validation and deduplication controls at customer onboarding."
        )
    if len(high_risk_overdue) > 0:
        recommendations.append(
            "Implement hard credit blocks for accounts with >180 day overdue balances before new sales."
        )
    if len(suspicious) > 0:
        recommendations.append(
            "Strengthen segregation of duties for credit master changes; enable dual approval for limit increases >50%."
        )
    if len(dup_codes) > 0:
        recommendations.append(
            "Execute customer master cleanup initiative to merge duplicate codes and establish golden record governance."
        )
    if not recommendations:
        recommendations.append(
            "Maintain current controls; continue periodic monitoring of credit exposure and KYC compliance."
        )

    missing_kyc = 0
    if not kyc_df.empty:
        from credit_audit_portal.utils.validators import compute_kyc_score
        for _, row in customers.iterrows():
            code = row.get("Customer Code")
            if code in kyc_df["Customer Code"].values:
                krow = kyc_df[kyc_df["Customer Code"] == code].iloc[0]
                if not compute_kyc_score(krow)["complete"]:
                    missing_kyc += 1
            else:
                missing_kyc += 1
    else:
        missing_kyc = len(customers)

    kpis = {
        "total_customers": len(customers),
        "exceeding_limit": len(breaches),
        "duplicate_codes": dup_codes["Customer Code"].nunique() if not dup_codes.empty else 0,
        "invalid_gstin": invalid_gstin,
        "missing_kyc": missing_kyc,
        "suspicious_changes": len(suspicious),
        "overdue_with_sales": len(high_risk_overdue),
        "total_exposure": total_exposure,
    }

    return {
        "observations": observations,
        "recommendations": recommendations,
        "kpis": kpis,
        "breaches": breaches,
        "risk_scores": risk_scores,
    }
