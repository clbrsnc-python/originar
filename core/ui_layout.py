"""Shared UI chrome for Originar: Times CSS, thick sticky bluish-green header, and footer."""

import base64
import secrets
from functools import lru_cache
from pathlib import Path

import streamlit as st

from config import get_settings
from core.authentication import (
    build_google_oauth_url,
    create_guest_user,
    create_signed_oauth_state,
    exchange_google_code,
    verify_signed_oauth_state,
)
from core.database import get_db_session, init_db


NAV_ITEMS = [
    ("Home", "app.py", "home"),
    ("Dashboard", "pages/01_Dashboard.py", "dashboard"),
    ("New Analysis", "pages/02_New_Analysis.py", "new_analysis"),
    ("My Projects", "pages/03_My_Projects.py", "projects"),
    ("Reports", "pages/04_Reports.py", "reports"),
    ("Settings", "pages/06_Settings.py", "settings"),
]

HEADER_PAGES = [
    ("Home", "app.py", "home"),
    ("Dashboard", "pages/01_Dashboard.py", "dashboard"),
    ("New Analysis", "pages/02_New_Analysis.py", "new_analysis"),
    ("My Projects", "pages/03_My_Projects.py", "projects"),
    ("Reports", "pages/04_Reports.py", "reports"),
]

ALL_ROUTES = HEADER_PAGES + [
    ("Methodology", "pages/05_Methodology.py", "methodology"),
    ("Settings", "pages/06_Settings.py", "settings"),
]

GEAR_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="3"/>'
    '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 '
    '1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06'
    'a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09'
    'A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 '
    '1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33'
    'l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 '
    '0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>'
    "</svg>"
)

GOOGLE_G_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">'
    '<path fill="#4285F4" d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.4h6.5c-.3 1.5-1.1 2.8-2.4 3.6v3h3.9c2.3-2.1 3.5-5.2 3.5-8.7z"/>'
    '<path fill="#34A853" d="M12 24c3.2 0 6-1.1 8-2.9l-3.9-3c-1.1.7-2.5 1.2-4.1 1.2-3.1 0-5.8-2.1-6.8-5H1.2v3.1C3.2 21.4 7.3 24 12 24z"/>'
    '<path fill="#FBBC05" d="M5.2 14.3c-.2-.7-.4-1.5-.4-2.3s.1-1.6.4-2.3V6.6H1.2C.4 8.2 0 10.1 0 12s.4 3.8 1.2 5.4l4-3.1z"/>'
    '<path fill="#EA4335" d="M12 4.8c1.8 0 3.3.6 4.6 1.8l3.4-3.4C18 1.2 15.2 0 12 0 7.3 0 3.2 2.6 1.2 6.6l4 3.1c1-2.9 3.7-4.9 6.8-4.9z"/>'
    "</svg>"
)


def _load_css() -> str:
    css_path = Path(get_settings().assets_dir) / "css" / "originar.css"
    return css_path.read_text(encoding="utf-8") if css_path.exists() else ""


@lru_cache(maxsize=1)
def _load_logo_data_uri() -> str:
    logo_path = Path(get_settings().assets_dir) / "images" / "originar_logo.png"
    if not logo_path.exists():
        return ""
    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def ensure_session_user() -> None:
    """Initialize guest session state if no user is active."""
    if "originar_user" not in st.session_state:
        st.session_state["originar_user"] = create_guest_user()
    if "oauth_state" not in st.session_state:
        st.session_state["oauth_state"] = create_signed_oauth_state()


def render_page_shell(active_key: str, page_title: str) -> None:
    """Apply Originar Times theme and render the thick sticky bluish-green header."""
    st.set_page_config(
        page_title=f"{page_title} — Originar",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    ensure_session_user()
    settings = get_settings()

    # Handle Google OAuth 2.0 callback (?code=...&state=...)
    oauth_code = st.query_params.get("code")
    oauth_state = st.query_params.get("state")
    if oauth_code and settings.google_oauth_configured:
        if verify_signed_oauth_state(oauth_state):
            try:
                init_db()
                with get_db_session() as db:
                    st.session_state["originar_user"] = exchange_google_code(oauth_code, db)
            except Exception as exc:
                st.error(f"Google Sign-In failed: {type(exc).__name__}")
        else:
            st.warning("Google Sign-In state expired or was invalid. Please try signing in again.")
        st.query_params.clear()

    if st.query_params.get("auth") == "logout":
        st.session_state["originar_user"] = create_guest_user()
        st.query_params.clear()

    nav_target = st.query_params.get("nav")
    if nav_target:
        for _, target_file, key in ALL_ROUTES:
            if key == nav_target and key != active_key:
                st.query_params.clear()
                st.switch_page(target_file)

    show_google_notice = st.query_params.get("auth") == "google"

    css = _load_css()
    if css:
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

    logo_uri = _load_logo_data_uri()
    logo_html = (
        f'<div class="originar-logo-badge"><img src="{logo_uri}" alt="Originar" /></div>'
        if logo_uri
        else '<span style="color:#FFFFFF;font-size:1.5rem;font-weight:700;">Originar</span>'
    )

    nav_links_html = "".join(
        f'<a class="originar-nav-link {"active" if key == active_key else ""}" '
        f'href="?nav={key}" target="_self">{label}</a>'
        for label, _, key in HEADER_PAGES
    )

    user = st.session_state["originar_user"]
    oauth_url = build_google_oauth_url(st.session_state["oauth_state"])

    if user.is_authenticated:
        auth_html = (
            f'<span class="originar-user-pill">{user.display_name}</span>'
            '<a class="originar-nav-link" href="?auth=logout" target="_self" title="Sign out">Sign out</a>'
        )
    elif oauth_url:
        auth_html = (
            f'<a class="originar-google-btn" href="{oauth_url}" target="_blank" rel="noopener noreferrer">'
            f"{GOOGLE_G_SVG}<span>Sign in with Google</span></a>"
        )
    else:
        auth_html = (
            '<a class="originar-google-btn" href="?auth=google" target="_self">'
            f"{GOOGLE_G_SVG}<span>Sign in with Google</span></a>"
        )

    settings_active = "active" if active_key == "settings" else ""
    settings_html = (
        f'<a class="originar-nav-link {settings_active}" href="?nav=settings" '
        f'target="_self" title="Settings" aria-label="Settings">{GEAR_SVG}</a>'
    )

    header_html = (
        '<header class="originar-sticky-header">'
        '<div class="originar-header-inner">'
        '<a class="originar-brand" href="?nav=home" target="_self">'
        f"{logo_html}"
        f'<span class="originar-tagline">{settings.app_tagline}</span>'
        "</a>"
        '<nav class="originar-nav" aria-label="Primary Navigation">'
        f"{nav_links_html}"
        "</nav>"
        '<div class="originar-auth-box">'
        f"{auth_html}{settings_html}"
        "</div>"
        "</div>"
        "</header>"
    )
    st.markdown(header_html, unsafe_allow_html=True)

    if show_google_notice and not oauth_url:
        st.info(
            "Google Sign-In is ready for OAuth credentials (`GOOGLE_CLIENT_ID` and "
            "`GOOGLE_CLIENT_SECRET` in `.env`). You are currently using **Guest (Temporary Mode)**."
        )


def render_footer() -> None:
    """Render the shared academic disclaimer and footer."""
    settings = get_settings()
    footer_html = (
        '<footer class="originar-footer">'
        '<div class="originar-footer-inner">'
        '<div class="originar-footer-left">'
        f"<strong>&copy; 2027 | {settings.app_name}</strong><br/>"
        "Designed &amp; developed by <em>Dr Joydip Chandra</em>"
        "</div>"
        '<div class="originar-footer-note">'
        "Originar supports human researchers by identifying textual similarities and tracing sources. "
        "Its findings are intended to inform&mdash;not replace&mdash;human examination, "
        "critical thinking and academic judgement."
        "</div>"
        "</div>"
        "</footer>"
    )
    st.markdown(footer_html, unsafe_allow_html=True)
