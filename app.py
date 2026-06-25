"""Cap Corporate AI Solution – Customer Master & Credit Control Audit Portal."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from credit_audit_portal.components.ui import (
    COMPANY_NAME,
    COMPANY_SHORT,
    PORTAL_TITLE,
    load_css,
    logo_uploader,
    render_logo,
    set_favicon,
    theme_toggle,
)
from credit_audit_portal.utils.state import LOGO_PATH, LOGS_DIR, _resolve_logo_path, init_session, logout

LOGS_DIR.mkdir(parents=True, exist_ok=True)
_log_file = LOGS_DIR / "cap_ai_portal.log"
_file_handler = RotatingFileHandler(_log_file, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
_file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logging.getLogger().addHandler(_file_handler)
logger = logging.getLogger(__name__)

_resolved_logo = _resolve_logo_path()
PAGE_ICON = str(_resolved_logo) if _resolved_logo.exists() else "🔷"

st.set_page_config(
    page_title=f"{COMPANY_SHORT} | Credit Control Audit Portal",
    page_icon=PAGE_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session()
load_css(st.session_state.get("theme", "dark"))
set_favicon()

PAGES = {
    "Executive Dashboard": "credit_audit_portal.pages.p01_executive_dashboard",
    "Data Import Center": "credit_audit_portal.pages.p02_data_import",
    "Credit Limit Review": "credit_audit_portal.pages.p03_credit_limit_review",
    "Duplicate Detection": "credit_audit_portal.pages.p04_duplicate_detection",
    "KYC & GSTIN Validation": "credit_audit_portal.pages.p05_kyc_gstin",
    "Long Overdue Review": "credit_audit_portal.pages.p06_overdue_review",
    "Change Audit Trail": "credit_audit_portal.pages.p07_change_audit",
    "Risk Scoring Engine": "credit_audit_portal.pages.p08_risk_scoring",
    "Search Center": "credit_audit_portal.pages.p09_search_center",
    "Export Center": "credit_audit_portal.pages.p10_export_center",
}


def render_login():
    st.markdown('<div class="cap-login-wrap">', unsafe_allow_html=True)
    render_logo("login", 220)
    st.markdown(
        f'<div style="text-align:center;margin-bottom:1rem;">'
        f'<div class="cap-header-company" style="font-size:1.1rem;">{COMPANY_NAME}</div>'
        f'<div class="cap-page-header" style="font-size:1.35rem;margin-top:0.5rem;">{PORTAL_TITLE}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    with st.form("login_form"):
        username = st.text_input("Username", value="audit.user")
        password = st.text_input("Password", type="password", value="CapAI2024!")
        role = st.selectbox("Role", ["Internal Audit", "Finance", "Credit Control", "Risk Management"])
        submitted = st.form_submit_button("Sign In to Portal", type="primary", use_container_width=True)
        if submitted:
            if username and password:
                st.session_state.authenticated = True
                st.session_state.user_name = username
                st.session_state.user_role = role
                logger.info("User %s logged in as %s", username, role)
                st.rerun()
            else:
                st.error("Please enter username and password.")
    st.markdown(
        '<p style="text-align:center;color:var(--cap-text-muted);font-size:0.8rem;">'
        "Demo credentials: audit.user / CapAI2024!</p>",
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


def render_sidebar():
    with st.sidebar:
        render_logo("sidebar", 160)
        st.markdown("---")
        st.caption(f"Signed in as **{st.session_state.user_name}**")
        st.caption(f"Role: {st.session_state.user_role}")
        theme_toggle()
        logo_uploader()
        st.markdown("---")
        page = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
        if st.button("Sign Out", use_container_width=True):
            logout()
            st.rerun()
    return page


def main():
    if not st.session_state.authenticated:
        render_login()
        return

    page = render_sidebar()
    module = __import__(PAGES[page], fromlist=["render"])
    module.render()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        logger.exception("Application error")
        st.error(f"An error occurred: {exc}")
