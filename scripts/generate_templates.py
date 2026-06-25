"""Generate sample Excel import templates with example data."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"


def generate_templates() -> None:
    TEMPLATES.mkdir(parents=True, exist_ok=True)

    pd.DataFrame([
        {
            "Customer Code": "CUST0001",
            "Customer Name": "Sample Enterprise Pvt Ltd",
            "GSTIN": "27AABCU9603R1ZM",
            "PAN": "AABCU9603R",
            "Credit Limit": 1000000,
            "Credit Days": 45,
            "Region": "West",
            "Salesperson": "A. Sharma",
            "Customer Status": "Active",
            "Created Date": "2024-01-15",
        },
        {
            "Customer Code": "CUST0002",
            "Customer Name": "Global Traders India Ltd",
            "GSTIN": "29ABCDE1234F1Z5",
            "PAN": "ABCDE1234F",
            "Credit Limit": 2500000,
            "Credit Days": 60,
            "Region": "South",
            "Salesperson": "B. Patel",
            "Customer Status": "Active",
            "Created Date": "2024-03-22",
        },
        {
            "Customer Code": "CUST0003",
            "Customer Name": "Northern Logistics Co",
            "GSTIN": "07FGHIJ5678K1Z2",
            "PAN": "FGHIJ5678K",
            "Credit Limit": 500000,
            "Credit Days": 30,
            "Region": "North",
            "Salesperson": "C. Reddy",
            "Customer Status": "Active",
            "Created Date": "2023-11-08",
        },
    ]).to_excel(TEMPLATES / "customer_master_template.xlsx", index=False)

    pd.DataFrame([
        {
            "Customer Code": "CUST0001",
            "Outstanding Amount": 450000,
            "0-30 Days": 150000,
            "31-60 Days": 100000,
            "61-90 Days": 80000,
            "91-180 Days": 70000,
            "Above 180 Days": 50000,
        },
        {
            "Customer Code": "CUST0002",
            "Outstanding Amount": 2100000,
            "0-30 Days": 400000,
            "31-60 Days": 350000,
            "61-90 Days": 300000,
            "91-180 Days": 550000,
            "Above 180 Days": 500000,
        },
    ]).to_excel(TEMPLATES / "ar_aging_template.xlsx", index=False)

    pd.DataFrame([
        {
            "Invoice No": "INV-2025-001",
            "Customer Code": "CUST0001",
            "Invoice Date": "2025-03-01",
            "Invoice Amount": 125000,
        },
        {
            "Invoice No": "INV-2025-002",
            "Customer Code": "CUST0001",
            "Invoice Date": "2025-04-15",
            "Invoice Amount": 87500,
        },
        {
            "Invoice No": "INV-2025-003",
            "Customer Code": "CUST0002",
            "Invoice Date": "2025-05-10",
            "Invoice Amount": 340000,
        },
    ]).to_excel(TEMPLATES / "sales_transactions_template.xlsx", index=False)

    pd.DataFrame([
        {
            "User": "credit.manager",
            "Change Date": "2025-02-10 14:30:00",
            "Customer Code": "CUST0001",
            "Old Credit Limit": 1000000,
            "New Credit Limit": 1500000,
            "Old Credit Days": 45,
            "New Credit Days": 60,
        },
        {
            "User": "finance.admin",
            "Change Date": "2025-03-05 22:15:00",
            "Customer Code": "CUST0002",
            "Old Credit Limit": 2500000,
            "New Credit Limit": 4000000,
            "Old Credit Days": 60,
            "New Credit Days": 90,
        },
    ]).to_excel(TEMPLATES / "change_log_template.xlsx", index=False)

    print(f"Templates written to {TEMPLATES}")


if __name__ == "__main__":
    generate_templates()
