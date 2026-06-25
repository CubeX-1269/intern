"""Streamlit AgGrid table wrapper."""
from __future__ import annotations

import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode

from credit_audit_portal.utils.export_handler import df_to_excel_bytes


def render_aggrid(df: pd.DataFrame, key: str = "grid", height: int = 420, export_name: str = "export") -> pd.DataFrame:
    if df.empty:
        st.info("No records to display.")
        return df
    gb = GridOptionsBuilder.from_dataframe(df)
    gb.configure_default_column(filter=True, sortable=True, resizable=True, minWidth=100)
    gb.configure_pagination(enabled=True, paginationPageSize=15)
    gb.configure_selection("multiple", use_checkbox=True)
    grid = AgGrid(
        df,
        gridOptions=gb.build(),
        height=height,
        theme="streamlit",
        allow_unsafe_jscode=True,
        key=key,
        fit_columns_on_grid_load=True,
    )
    selected = pd.DataFrame(grid.get("selected_rows", []))
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "Export Table to Excel",
            data=df_to_excel_bytes(df, export_name),
            file_name=f"{export_name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"{key}_xlsx",
        )
    with c2:
        st.download_button(
            "Export Table to CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=f"{export_name}.csv",
            mime="text/csv",
            key=f"{key}_csv",
        )
    return selected if not selected.empty else df
