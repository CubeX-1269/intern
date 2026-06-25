"""Reusable UI components for Credit Audit Portal."""
from __future__ import annotations

import base64
import logging
from pathlib import Path

import streamlit as st

from credit_audit_portal.utils.state import ASSETS_DIR, DEFAULT_LOGO, LOGO_FALLBACK, LOGO_PATH

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "styles" / "theme.css"

COMPANY_NAME = "Cap Corporate AI Solution"
COMPANY_SHORT = "CAP AI"
PORTAL_TITLE = "Customer Master & Credit Control Audit Portal"
PORTAL_TAGLINE = "Enterprise Credit & Audit Analytics"


def load_css(theme: str = "dark") -> None:
    try:
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
        st.markdown(f'<div id="cap-theme" data-theme="{theme}"></div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <script>
            document.documentElement.setAttribute('data-theme', '{theme}');
            const app = window.parent.document.querySelector('.stApp');
            if (app) app.setAttribute('data-theme', '{theme}');
            </script>
            """,
            unsafe_allow_html=True,
        )
    except FileNotFoundError:
        logger.warning("Theme CSS not found at %s", CSS_PATH)


def _read_logo_bytes() -> tuple[bytes | None, str]:
    if st.session_state.get("logo_bytes"):
        return st.session_state.logo_bytes, "image/png"
    for path, mime in (
        (LOGO_PATH, "image/png"),
        (LOGO_FALLBACK, "image/png"),
        (DEFAULT_LOGO, "image/svg+xml"),
    ):
        if path.exists():
            return path.read_bytes(), mime
    return None, ""


def get_logo_html(max_width: int = 180, center: bool = True) -> str:
    data, mime = _read_logo_bytes()
    if not data:
        return f'<div class="cap-app-title">{COMPANY_SHORT}</div>'
    b64 = base64.b64encode(data).decode()
    align = "center" if center else "left"
    return f'<div style="text-align:{align}"><img src="data:{mime};base64,{b64}" style="max-width:{max_width}px;width:100%;" alt="Company Logo"/></div>'


def render_logo(location: str = "sidebar", width: int = 180) -> None:
    wrap_class = "cap-brand-wrap" if location == "sidebar" else "cap-login-logo"
    st.markdown(f'<div class="{wrap_class}">{get_logo_html(width)}</div>', unsafe_allow_html=True)
    if location == "sidebar":
        st.markdown(
            f'<div class="cap-company-name">{COMPANY_NAME}</div>'
            f'<div class="cap-app-title">{PORTAL_TITLE}</div>',
            unsafe_allow_html=True,
        )


def render_header_bar(title: str) -> None:
    st.markdown(
        f"""
        <div class="cap-header-bar cap-animate-in">
            <div>{get_logo_html(160, center=False)}</div>
            <div class="cap-header-meta">
                <div class="cap-header-company">{COMPANY_NAME}</div>
                <strong class="cap-header-portal">{title}</strong>
                <div class="cap-header-tagline">{PORTAL_TAGLINE}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def set_favicon() -> None:
    data, mime = _read_logo_bytes()
    if data and mime == "image/png":
        st.markdown(
            f'<link rel="icon" type="image/png" href="data:image/png;base64,{base64.b64encode(data).decode()}"/>',
            unsafe_allow_html=True,
        )


def theme_toggle() -> None:
    current = st.session_state.get("theme", "dark")
    label = "Switch to Light Mode" if current == "dark" else "Switch to Dark Mode"
    if st.button(label, use_container_width=True, key="theme_toggle_btn"):
        st.session_state.theme = "light" if current == "dark" else "dark"
        st.rerun()


def logo_uploader() -> None:
    uploaded = st.file_uploader(
        "Upload Company Logo",
        type=["png", "jpg", "jpeg", "svg"],
        key="logo_upload",
        help="Place logo.png in assets/ or upload here.",
    )
    if uploaded:
        st.session_state.logo_bytes = uploaded.read()
        st.success("Logo updated for this session.")


def page_header(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="cap-page-header">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="cap-page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def kpi_card(label: str, value: str, delta: str = "", tone: str = "neutral", tooltip: str = "", col=None):
    delta_class = tone if tone in ("positive", "negative", "neutral") else "neutral"
    tip = f' title="{tooltip}"' if tooltip else ""
    delta_html = f'<div class="cap-kpi-delta {delta_class}"{tip}>{delta}</div>' if delta else ""
    html = f"""
    <div class="cap-kpi-card cap-animate-in"{tip}>
        <div class="cap-kpi-label">{label}</div>
        <div class="cap-kpi-value">{value}</div>
        {delta_html}
    </div>
    """
    target = col if col is not None else st
    target.markdown(html, unsafe_allow_html=True)


def severity_badge(severity: str) -> str:
    s = str(severity).lower()
    if "crit" in s:
        cls = "cap-badge-critical"
    elif "high" in s:
        cls = "cap-badge-high"
    elif "med" in s:
        cls = "cap-badge-medium"
    else:
        cls = "cap-badge-low"
    return f'<span class="cap-badge {cls}">{severity}</span>'


def glass_panel_start(title: str = "") -> None:
    st.markdown('<div class="cap-glass-panel">', unsafe_allow_html=True)
    if title:
        st.markdown(f'<div class="cap-section-title">{title}</div>', unsafe_allow_html=True)


def glass_panel_end() -> None:
    st.markdown("</div>", unsafe_allow_html=True)


def insight_list(items: list[str], kind: str = "observation") -> None:
    css = "cap-insight-item" if kind == "observation" else "cap-recommend-item"
    for item in items:
        st.markdown(f'<div class="{css}">{item}</div>', unsafe_allow_html=True)


def no_data_warning(action: str = "Import data or load demo datasets from Data Import Center.") -> None:
    st.warning(f"No customer data loaded. {action}")


def format_inr(value: float) -> str:
    if abs(value) >= 1e7:
        return f"₹{value / 1e7:.2f} Cr"
    if abs(value) >= 1e5:
        return f"₹{value / 1e5:.2f} L"
    return f"₹{value:,.0f}"
