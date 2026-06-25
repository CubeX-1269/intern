"""Sample demo data generator."""
from __future__ import annotations

from datetime import datetime, timedelta
import random

import numpy as np
import pandas as pd


def _gstin(pan: str, state: str = "27") -> str:
    return f"{state}{pan[:10]}1Z{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"


def generate_demo_datasets() -> dict:
    random.seed(42)
    np.random.seed(42)

    regions = ["North", "South", "East", "West", "Central"]
    salespeople = ["A. Sharma", "B. Patel", "C. Reddy", "D. Singh", "E. Kumar"]
    statuses = ["Active", "Active", "Active", "Inactive", "Blocked"]

    customers = []
    for i in range(1, 51):
        pan = f"ABCDE{1000 + i:04d}{random.choice('FGHIJ')}"
        code = f"CUST{i:04d}"
        customers.append({
            "Customer Code": code,
            "Customer Name": f"Enterprise Client {i} Pvt Ltd",
            "GSTIN": _gstin(pan) if i not in (5, 12, 23) else ("INVALID" if i == 5 else ""),
            "PAN": pan,
            "Credit Limit": random.choice([500000, 1000000, 2000000, 5000000]),
            "Credit Days": random.choice([30, 45, 60, 90]),
            "Region": random.choice(regions),
            "Salesperson": random.choice(salespeople),
            "Customer Status": random.choice(statuses),
            "Created Date": datetime(2022, 1, 1) + timedelta(days=random.randint(0, 900)),
            "PAN Doc": "Yes" if i not in (8, 15, 22) else "No",
            "GST Certificate": "Yes" if i not in (8, 15) else "No",
            "Trade License": "Yes" if i not in (22, 30) else "No",
            "Address Proof": "Yes" if i not in (30,) else "No",
        })

    # Duplicate customer code
    dup = customers[3].copy()
    dup["Customer Name"] = "Duplicate Entry Corp"
    customers.append(dup)

    # Potential duplicate (similar name, same GSTIN pattern)
    customers.append({
        **customers[10],
        "Customer Code": "CUST0051",
        "Customer Name": "Enterprise Client 11 Pvt Ltd",
    })

    cm = pd.DataFrame(customers)
    kyc_cols = ["PAN Doc", "GST Certificate", "Trade License", "Address Proof"]

    aging = []
    for _, row in cm.iterrows():
        outstanding = random.randint(0, int(row["Credit Limit"] * 1.8))
        above_180 = random.randint(0, outstanding // 3) if random.random() > 0.7 else 0
        if row["Customer Code"] == "CUST0020":
            above_180 = 500000
            outstanding = 1200000
        aging.append({
            "Customer Code": row["Customer Code"],
            "Outstanding Amount": outstanding,
            "0-30 Days": min(outstanding * 0.3, outstanding),
            "31-60 Days": min(outstanding * 0.2, outstanding),
            "61-90 Days": min(outstanding * 0.15, outstanding),
            "91-180 Days": min(outstanding * 0.2, outstanding),
            "Above 180 Days": above_180,
        })
    ar = pd.DataFrame(aging)

    sales = []
    base_date = datetime.now()
    for _, row in cm.iterrows():
        n = random.randint(0, 5)
        for j in range(n):
            sales.append({
                "Invoice No": f"INV-{row['Customer Code']}-{j+1:03d}",
                "Customer Code": row["Customer Code"],
                "Invoice Date": base_date - timedelta(days=random.randint(1, 120)),
                "Invoice Amount": random.randint(50000, 500000),
            })
        if row["Customer Code"] == "CUST0020":
            sales.append({
                "Invoice No": "INV-CUST0020-RECENT",
                "Customer Code": "CUST0020",
                "Invoice Date": base_date - timedelta(days=15),
                "Invoice Amount": 350000,
            })
    st_df = pd.DataFrame(sales)

    changes = []
    users = ["finance.admin", "credit.manager", "system.batch", "audit.user"]
    for i in range(25):
        cust = random.choice(cm["Customer Code"].tolist())
        cust_row = cm[cm["Customer Code"] == cust].iloc[0]
        old_lim = cust_row["Credit Limit"]
        new_lim = old_lim * random.choice([1.0, 1.2, 1.6, 0.9])
        old_days = cust_row["Credit Days"]
        new_days = old_days + random.choice([0, 5, 15, 30])
        dt = base_date - timedelta(days=random.randint(1, 60), hours=random.choice([9, 14, 22]))
        changes.append({
            "User": random.choice(users),
            "Change Date": dt,
            "Customer Code": cust,
            "Old Credit Limit": old_lim,
            "New Credit Limit": new_lim,
            "Old Credit Days": old_days,
            "New Credit Days": new_days,
        })
    cl = pd.DataFrame(changes)

    kyc = cm[["Customer Code"] + kyc_cols].copy()
    return {
        "customer_master": cm.drop(columns=kyc_cols),
        "kyc_data": kyc,
        "ar_aging": ar,
        "sales_transactions": st_df,
        "change_log": cl,
    }
