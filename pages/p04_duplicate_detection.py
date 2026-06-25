"""Duplicate Customer Detection – exact and fuzzy matching."""
from __future__ import annotations

import streamlit as st

from credit_audit_portal.components.aggrid_table import render_aggrid
from credit_audit_portal.components.charts import duplicate_network, similarity_matrix
from credit_audit_portal.components.ui import no_data_warning, page_header, render_header_bar, PORTAL_TITLE
from credit_audit_portal.utils.duplicate_detection import find_exact_duplicates, find_potential_duplicates
from credit_audit_portal.utils.state import has_data


def render():
    render_header_bar(PORTAL_TITLE)
    page_header("Duplicate Customer Detection", "Exact duplicates and fuzzy-matched potential duplicates")

    if not has_data():
        no_data_warning()
        return

    cm = st.session_state.customer_master
    threshold = st.slider("Name Similarity Threshold (%)", 70, 100, 85)

    exact = find_exact_duplicates(cm)
    potential = find_potential_duplicates(cm, name_threshold=threshold)

    c1, c2 = st.columns(2)
    c1.metric("Exact Duplicate Codes", exact["Customer Code"].nunique() if not exact.empty else 0)
    c2.metric("Potential Duplicate Pairs", len(potential))

    tab1, tab2, tab3 = st.tabs(["Exact Duplicates", "Potential Duplicates", "Visual Analysis"])
    with tab1:
        render_aggrid(exact, key="exact_dup", export_name="exact_duplicates")
    with tab2:
        render_aggrid(potential, key="potential_dup", export_name="potential_duplicates")
    with tab3:
        v1, v2 = st.columns(2)
        with v1:
            st.plotly_chart(duplicate_network(potential, exact), use_container_width=True)
        with v2:
            if not potential.empty:
                st.plotly_chart(similarity_matrix(potential.head(20)), use_container_width=True)
            else:
                st.info("No potential duplicates for similarity matrix.")
