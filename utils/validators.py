"""GSTIN, PAN, and KYC validation utilities."""
from __future__ import annotations

import re
from typing import Optional

import pandas as pd

GSTIN_PATTERN = re.compile(
    r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
)
PAN_PATTERN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")

KYC_REQUIRED = ["PAN Doc", "GST Certificate", "Trade License", "Address Proof"]


def validate_gstin(gstin: Optional[str]) -> dict:
    if gstin is None or str(gstin).strip() == "" or str(gstin).lower() in ("nan", "none"):
        return {"valid": False, "issue": "Blank GSTIN", "severity": "High"}
    gstin = str(gstin).strip().upper()
    if len(gstin) != 15:
        return {"valid": False, "issue": "Invalid Length", "severity": "High"}
    if not GSTIN_PATTERN.match(gstin):
        return {"valid": False, "issue": "Invalid Format", "severity": "High"}
    return {"valid": True, "issue": "Valid", "severity": "Low"}


def validate_pan(pan: Optional[str]) -> bool:
    if pan is None or str(pan).strip() == "":
        return False
    return bool(PAN_PATTERN.match(str(pan).strip().upper()))


def validate_gstin_series(series: pd.Series) -> pd.DataFrame:
    results = series.apply(validate_gstin)
    return pd.DataFrame(results.tolist(), index=series.index)


def find_duplicate_gstins(df: pd.DataFrame, gstin_col: str = "GSTIN") -> pd.DataFrame:
    if df.empty or gstin_col not in df.columns:
        return pd.DataFrame()
    valid = df[df[gstin_col].notna() & (df[gstin_col].astype(str).str.strip() != "")]
    dupes = valid[valid.duplicated(subset=[gstin_col], keep=False)].copy()
    dupes = dupes.sort_values(gstin_col)
    return dupes


def find_duplicate_codes(df: pd.DataFrame, code_col: str = "Customer Code") -> pd.DataFrame:
    if df.empty or code_col not in df.columns:
        return pd.DataFrame()
    dupes = df[df.duplicated(subset=[code_col], keep=False)].copy()
    return dupes.sort_values(code_col)


def compute_kyc_score(row: pd.Series) -> dict:
    present = 0
    missing = []
    for doc in KYC_REQUIRED:
        val = row.get(doc, "")
        if val is not None and str(val).strip().lower() in ("yes", "y", "true", "1", "available", "uploaded"):
            present += 1
        else:
            missing.append(doc)
    score = round(present / len(KYC_REQUIRED) * 100, 1)
    return {"score": score, "missing": missing, "complete": score == 100}
