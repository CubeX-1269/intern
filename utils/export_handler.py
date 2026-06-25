"""Export utilities for Excel, CSV, and PDF."""
from __future__ import annotations

import io
import logging
from datetime import datetime
from typing import Optional

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger(__name__)


def df_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Report") -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name[:31])
    return buffer.getvalue()


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def generate_audit_pdf(
    title: str,
    summary_lines: list[str],
    findings: pd.DataFrame,
    action_points: list[str],
    company_name: str = "Cap Corporate AI Solution",
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5 * inch, bottomMargin=0.5 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CustomTitle", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    elements = [
        Paragraph(company_name, styles["Heading2"]),
        Paragraph(title, title_style),
        Paragraph(f"Generated: {datetime.now().strftime('%d-%b-%Y %H:%M')}", styles["Normal"]),
        Spacer(1, 0.2 * inch),
        Paragraph("<b>Executive Summary</b>", styles["Heading3"]),
    ]
    for line in summary_lines:
        elements.append(Paragraph(f"• {line}", styles["Normal"]))
        elements.append(Spacer(1, 0.05 * inch))

    elements.append(Spacer(1, 0.15 * inch))
    elements.append(Paragraph("<b>Detailed Findings</b>", styles["Heading3"]))

    if not findings.empty:
        display_df = findings.head(30)
        data = [list(display_df.columns)] + display_df.astype(str).values.tolist()
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#003366")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
        ]))
        elements.append(table)
    else:
        elements.append(Paragraph("No findings to report.", styles["Normal"]))

    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph("<b>Management Action Points</b>", styles["Heading3"]))
    for i, point in enumerate(action_points, 1):
        elements.append(Paragraph(f"{i}. {point}", styles["Normal"]))

    doc.build(elements)
    return buffer.getvalue()


def build_executive_report(
    kpis: dict,
    findings_df: pd.DataFrame,
) -> tuple[list[str], list[str]]:
    summary = [
        f"Total customers under review: {kpis.get('total_customers', 0)}",
        f"Customers exceeding credit limit: {kpis.get('exceeding_limit', 0)}",
        f"Duplicate customer codes detected: {kpis.get('duplicate_codes', 0)}",
        f"Invalid GSTIN records: {kpis.get('invalid_gstin', 0)}",
        f"Missing KYC documentation: {kpis.get('missing_kyc', 0)}",
        f"Unauthorized/suspicious credit changes: {kpis.get('suspicious_changes', 0)}",
        f"High-risk overdue customers with recent sales: {kpis.get('overdue_with_sales', 0)}",
        f"Total credit exposure: ₹{kpis.get('total_exposure', 0):,.0f}",
    ]
    actions = [
        "Review and remediate all credit limit breaches within 5 business days.",
        "Consolidate duplicate customer master records and enforce unique code controls.",
        "Complete pending KYC documentation for flagged accounts before further credit extension.",
        "Investigate unauthorized credit master changes and strengthen approval workflows.",
        "Suspend sales to customers overdue >180 days pending management sign-off.",
        "Implement automated GSTIN validation at customer onboarding.",
    ]
    if kpis.get("exceeding_limit", 0) > 0:
        actions.insert(0, f"Immediate action: {kpis['exceeding_limit']} accounts require credit committee review.")
    return summary, actions
