# Customer Master & Credit Control Audit Portal

**CAP AI** (Cap Corporate AI Solution) — Production-ready Streamlit application for Internal Audit, Finance, Credit Control, and Risk Management teams.

Enterprise-grade credit control and audit analytics with Indian GSTIN compliance, ₹ currency formatting, and Fortune 500 dashboard aesthetics.

## Quick Start

```bash
cd C:\Users\Admin\projectflow-x
pip install -r credit_audit_portal/requirements.txt
python credit_audit_portal/scripts/generate_templates.py
streamlit run app.py
```

**Demo login:** `audit.user` / `CapAI2024!`

Demo datasets load automatically on first launch — no upload required. You can also import your own Excel/CSV files or click **Load Demo Datasets** in the Data Import Center.

## Features

| Module | Description |
|--------|-------------|
| **Executive Dashboard** | Credit & audit KPIs, AI insights, treemap, risk distribution |
| **Data Import Center** | Drag-and-drop XLSX/XLS/CSV for all 4 data types + templates |
| **Credit Limit Review** | Breaches, override approvals, gauge, heatmap, treemap |
| **Duplicate Detection** | Exact + RapidFuzz fuzzy matching, network graph, similarity matrix |
| **KYC & GSTIN Validation** | 15-char GSTIN format, duplicate/blank flags, KYC scorecard |
| **Long Overdue Review** | >180 days overdue with recent sales = high risk |
| **Change Audit Trail** | Suspicious limit/day changes, timeline, user leaderboard |
| **Risk Scoring Engine** | Composite weighted score with risk matrix |
| **Search Center** | Global search with region, salesperson, risk, limit filters |
| **Export Center** | Excel, CSV, PDF audit reports (ReportLab) |

## Folder Structure

```
projectflow-x/
├── app.py                          # Root entry: streamlit run app.py
└── credit_audit_portal/
    ├── app.py                      # Application core
    ├── assets/
    │   └── logo.png                # CAP AI company logo (favicon, sidebar, login)
    ├── components/
    │   ├── ui.py                   # Theme, KPI cards, glassmorphism, branding
    │   ├── charts.py               # Plotly visualizations
    │   └── aggrid_table.py         # Streamlit AgGrid tables + export
    ├── pages/                      # Modules p01–p10
    ├── templates/                  # Sample Excel import templates
    ├── styles/theme.css            # Premium dark/light CSS
    ├── logs/                       # Rotating application logs
    ├── scripts/generate_templates.py
    ├── utils/                      # Risk engine, validators, import/export, AI insights
    └── requirements.txt
```

## Data Import Templates

| Template | Required Columns |
|----------|-----------------|
| Customer Master | Customer Code, Customer Name, GSTIN, PAN, Credit Limit, Credit Days, Region, Salesperson, Customer Status, Created Date |
| AR Aging | Customer Code, Outstanding Amount, 0-30 Days, 31-60 Days, 61-90 Days, 91-180 Days, Above 180 Days |
| Sales Transactions | Invoice No, Customer Code, Invoice Date, Invoice Amount |
| Change Log | User, Change Date, Customer Code, Old/New Credit Limit, Old/New Credit Days |

Generate templates: `python credit_audit_portal/scripts/generate_templates.py`

## Risk Scoring Weights

| Factor | Weight |
|--------|--------|
| Credit Breach | 30% |
| Overdue Balance | 25% |
| Invalid GSTIN | 15% |
| Missing KYC | 15% |
| Suspicious Changes | 15% |

**Classification:** Low Risk (<25) · Medium Risk (25–49) · High Risk (50–74) · Critical (≥75)

## Branding

- **Colors:** Navy `#003366` / `#1A4595`, Sky `#87CEEB`
- **Logo:** `credit_audit_portal/assets/logo.png`
- **Theme:** Premium dark/light toggle with glassmorphism cards

## Tech Stack

Streamlit · Pandas · NumPy · Plotly · Streamlit AgGrid · OpenPyXL · RapidFuzz · NetworkX · ReportLab

## Troubleshooting

- **No data showing:** Demo data auto-loads; use Data Import Center to reload.
- **Import errors:** Verify column names match templates exactly.
- **Logs:** Check `credit_audit_portal/logs/cap_ai_portal.log`
