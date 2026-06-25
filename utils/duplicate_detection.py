"""Duplicate detection with fuzzy matching."""
from __future__ import annotations

import itertools

import pandas as pd
from rapidfuzz import fuzz


def find_exact_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()
    dupes = df[df.duplicated(subset=["Customer Code"], keep=False)].copy()
    dupes["Duplicate Type"] = "Exact Duplicate - Same Customer Code"
    return dupes.sort_values("Customer Code")


def find_potential_duplicates(
    df: pd.DataFrame,
    name_threshold: int = 85,
    gstin_threshold: int = 95,
) -> pd.DataFrame:
    if df.empty or len(df) < 2:
        return pd.DataFrame()

    pairs = []
    records = df.reset_index(drop=True).to_dict("records")
    for i, j in itertools.combinations(range(len(records)), 2):
        r1, r2 = records[i], records[j]
        if str(r1.get("Customer Code")) == str(r2.get("Customer Code")):
            continue
        name_sim = fuzz.token_sort_ratio(
            str(r1.get("Customer Name", "")),
            str(r2.get("Customer Name", "")),
        )
        gstin_sim = fuzz.ratio(str(r1.get("GSTIN", "")), str(r2.get("GSTIN", ""))) if r1.get("GSTIN") and r2.get("GSTIN") else 0
        pan_sim = fuzz.ratio(str(r1.get("PAN", "")), str(r2.get("PAN", ""))) if r1.get("PAN") and r2.get("PAN") else 0
        max_sim = max(name_sim, gstin_sim, pan_sim)
        if max_sim >= name_threshold or gstin_sim >= gstin_threshold or pan_sim >= 95:
            if max_sim >= 95:
                risk = "High"
            elif max_sim >= 85:
                risk = "Medium"
            else:
                risk = "Low"
            match_field = "Name" if name_sim == max_sim else ("GSTIN" if gstin_sim == max_sim else "PAN")
            pairs.append({
                "Customer Code 1": r1.get("Customer Code"),
                "Customer Name 1": r1.get("Customer Name"),
                "Customer Code 2": r2.get("Customer Code"),
                "Customer Name 2": r2.get("Customer Name"),
                "Name Similarity %": name_sim,
                "GSTIN Similarity %": gstin_sim,
                "PAN Similarity %": pan_sim,
                "Max Similarity %": max_sim,
                "Match Field": match_field,
                "Risk Level": risk,
                "Merge Recommendation": "Review for merge" if risk == "High" else "Investigate",
            })
    return pd.DataFrame(pairs).sort_values("Max Similarity %", ascending=False) if pairs else pd.DataFrame()
