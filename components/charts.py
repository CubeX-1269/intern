"""Plotly chart components for Credit Audit Portal."""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

NAVY = "#1A4595"
SKY = "#87CEEB"
DEEP_NAVY = "#003366"
PALETTE = [SKY, NAVY, DEEP_NAVY, "#6ec1ff", "#4da6e8", "#2d5a9e"]


def _theme_layout(fig, height: int = 400) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#94a3b8", family="Inter"),
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    return fig


def gauge_chart(value: float, title: str = "Risk Score", max_val: float = 100) -> go.Figure:
    color = SKY if value < 40 else ("#fbbf24" if value < 70 else "#f87171")
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"suffix": "%", "font": {"size": 28, "color": "#f8fafc"}},
        title={"text": title, "font": {"size": 14, "color": "#94a3b8"}},
        gauge={
            "axis": {"range": [0, max_val], "tickcolor": "#64748b"},
            "bar": {"color": color},
            "bgcolor": "rgba(26,58,107,0.3)",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 25], "color": "rgba(52,211,153,0.25)"},
                {"range": [25, 50], "color": "rgba(251,191,36,0.25)"},
                {"range": [50, 75], "color": "rgba(248,113,113,0.25)"},
                {"range": [75, 100], "color": "rgba(239,68,68,0.35)"},
            ],
        },
    ))
    return _theme_layout(fig, 320)


def exposure_treemap(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _theme_layout(go.Figure())
    data = df.copy()
    data["Outstanding Amount"] = pd.to_numeric(data.get("Outstanding Amount", 0), errors="coerce").fillna(0)
    if "Region" not in data.columns:
        data["Region"] = "Unknown"
    fig = px.treemap(
        data,
        path=["Region", "Customer Name"],
        values="Outstanding Amount",
        color="Outstanding Amount",
        color_continuous_scale=[NAVY, SKY, "#6ec1ff"],
    )
    fig.update_traces(textinfo="label+value")
    return _theme_layout(fig, 420)


def aging_heatmap(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _theme_layout(go.Figure())
    cols = ["0-30 Days", "31-60 Days", "61-90 Days", "91-180 Days", "Above 180 Days"]
    present = [c for c in cols if c in df.columns]
    if not present:
        return _theme_layout(go.Figure())
    top = df.nlargest(15, "Outstanding Amount") if "Outstanding Amount" in df.columns else df.head(15)
    matrix = top.set_index("Customer Code")[present].fillna(0)
    fig = px.imshow(
        matrix.values,
        x=present,
        y=matrix.index.astype(str),
        color_continuous_scale=[NAVY, SKY, "#f87171"],
        aspect="auto",
    )
    fig.update_layout(xaxis_title="Aging Bucket", yaxis_title="Customer Code")
    return _theme_layout(fig, 450)


def donut_chart(labels: list, values: list, title: str = "") -> go.Figure:
    fig = go.Figure(data=[go.Pie(
        labels=labels, values=values, hole=0.55,
        marker=dict(colors=PALETTE),
        textinfo="label+percent",
    )])
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=14)))
    return _theme_layout(fig, 360)


def scatter_overdue(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _theme_layout(go.Figure())
    d = df.copy()
    d["Above 180 Days"] = pd.to_numeric(d.get("Above 180 Days", 0), errors="coerce").fillna(0)
    d["Recent Sales Amount"] = pd.to_numeric(d.get("Recent Sales Amount", 0), errors="coerce").fillna(0)
    d["Outstanding Amount"] = pd.to_numeric(d.get("Outstanding Amount", 0), errors="coerce").fillna(0)
    fig = px.scatter(
        d,
        x="Above 180 Days",
        y="Recent Sales Amount",
        size="Outstanding Amount",
        color="Risk Flag" if "Risk Flag" in d.columns else None,
        hover_name="Customer Name" if "Customer Name" in d.columns else "Customer Code",
        color_discrete_sequence=PALETTE,
    )
    return _theme_layout(fig, 420)


def risk_distribution(risk_df: pd.DataFrame) -> go.Figure:
    if risk_df.empty or "Risk Category" not in risk_df.columns:
        return _theme_layout(go.Figure())
    counts = risk_df["Risk Category"].value_counts().reset_index()
    counts.columns = ["Category", "Count"]
    fig = px.bar(counts, x="Category", y="Count", color="Category", color_discrete_sequence=PALETTE)
    return _theme_layout(fig, 360)


def risk_matrix_heatmap(risk_df: pd.DataFrame) -> go.Figure:
    if risk_df.empty:
        return _theme_layout(go.Figure())
    score_cols = [c for c in risk_df.columns if c.endswith("Score") and c != "Composite Risk Score"]
    if not score_cols:
        return _theme_layout(go.Figure())
    top = risk_df.nlargest(20, "Composite Risk Score")
    matrix = top.set_index("Customer Code")[score_cols]
    fig = px.imshow(matrix.values, x=score_cols, y=matrix.index.astype(str), color_continuous_scale=[NAVY, SKY, "#f87171"])
    return _theme_layout(fig, 480)


def change_timeline(change_log: pd.DataFrame) -> go.Figure:
    if change_log.empty:
        return _theme_layout(go.Figure())
    cl = change_log.copy()
    cl["Change Date"] = pd.to_datetime(cl["Change Date"], errors="coerce")
    cl["Delta Limit"] = pd.to_numeric(cl["New Credit Limit"], errors="coerce") - pd.to_numeric(cl["Old Credit Limit"], errors="coerce")
    fig = px.scatter(
        cl,
        x="Change Date",
        y="Delta Limit",
        color="User",
        size=cl["Delta Limit"].abs().clip(lower=1),
        hover_data=["Customer Code"],
        color_discrete_sequence=PALETTE,
    )
    return _theme_layout(fig, 400)


def user_leaderboard(change_log: pd.DataFrame) -> go.Figure:
    if change_log.empty:
        return _theme_layout(go.Figure())
    counts = change_log.groupby("User").size().reset_index(name="Changes")
    counts = counts.sort_values("Changes", ascending=True)
    fig = px.bar(counts, x="Changes", y="User", orientation="h", color="Changes", color_continuous_scale=[SKY, NAVY])
    return _theme_layout(fig, 360)


def change_trend(change_log: pd.DataFrame) -> go.Figure:
    if change_log.empty:
        return _theme_layout(go.Figure())
    cl = change_log.copy()
    cl["Change Date"] = pd.to_datetime(cl["Change Date"], errors="coerce")
    cl["Month"] = cl["Change Date"].dt.to_period("M").astype(str)
    trend = cl.groupby("Month").size().reset_index(name="Changes")
    fig = px.line(trend, x="Month", y="Changes", markers=True, color_discrete_sequence=[SKY])
    fig.update_traces(line=dict(width=3))
    return _theme_layout(fig, 340)


def similarity_matrix(pairs_df: pd.DataFrame) -> go.Figure:
    if pairs_df.empty:
        return _theme_layout(go.Figure())
    codes = sorted(set(pairs_df["Customer Code 1"].astype(str)) | set(pairs_df["Customer Code 2"].astype(str)))
    n = len(codes)
    matrix = np.zeros((n, n))
    idx = {c: i for i, c in enumerate(codes)}
    for _, row in pairs_df.iterrows():
        i, j = idx[str(row["Customer Code 1"])], idx[str(row["Customer Code 2"])]
        matrix[i, j] = matrix[j, i] = row.get("Max Similarity %", 0)
    fig = px.imshow(matrix, x=codes, y=codes, color_continuous_scale=[NAVY, SKY, "#f87171"], aspect="auto")
    fig.update_layout(title="Customer Similarity Matrix")
    return _theme_layout(fig, 500)


def duplicate_network(pairs_df: pd.DataFrame, exact_df: pd.DataFrame) -> go.Figure:
    G = nx.Graph()
    if not exact_df.empty:
        for code in exact_df["Customer Code"].unique():
            G.add_node(str(code), group="exact")
    if not pairs_df.empty:
        for _, row in pairs_df.head(30).iterrows():
            c1, c2 = str(row["Customer Code 1"]), str(row["Customer Code 2"])
            G.add_node(c1, group="potential")
            G.add_node(c2, group="potential")
            G.add_edge(c1, c2, weight=row.get("Max Similarity %", 50) / 100)
    if G.number_of_nodes() == 0:
        return _theme_layout(go.Figure())
    pos = nx.spring_layout(G, seed=42)
    edge_x, edge_y = [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]
    edge_trace = go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(width=1, color="#4da6e8"), hoverinfo="none")
    node_x, node_y, text, color = [], [], [], []
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        text.append(node)
        color.append(NAVY if G.nodes[node].get("group") == "exact" else SKY)
    node_trace = go.Scatter(
        x=node_x, y=node_y, mode="markers+text", text=text, textposition="top center",
        marker=dict(size=18, color=color, line=dict(width=1, color="#fff")),
    )
    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(showlegend=False, xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                      yaxis=dict(showgrid=False, zeroline=False, showticklabels=False))
    return _theme_layout(fig, 480)


def top_risky_bar(df: pd.DataFrame, n: int = 20) -> go.Figure:
    if df.empty:
        return _theme_layout(go.Figure())
    top = df.nlargest(n, "Composite Risk Score") if "Composite Risk Score" in df.columns else df.head(n)
    y_col = "Customer Name" if "Customer Name" in top.columns else "Customer Code"
    score_col = "Composite Risk Score" if "Composite Risk Score" in top.columns else "Outstanding Amount"
    fig = px.bar(top.sort_values(score_col), x=score_col, y=y_col, orientation="h", color=score_col, color_continuous_scale=[SKY, NAVY, "#f87171"])
    return _theme_layout(fig, 520)


def kyc_compliance_bar(scores: pd.DataFrame) -> go.Figure:
    if scores.empty:
        return _theme_layout(go.Figure())
    fig = px.histogram(scores, x="KYC Score", nbins=10, color_discrete_sequence=[SKY])
    return _theme_layout(fig, 340)
