"""Settings — Runtime configuration, thresholds, and privacy controls."""

import streamlit as st

from config import get_settings
from core.ui_layout import render_footer, render_page_shell


render_page_shell(active_key="settings", page_title="Settings")
settings = get_settings()

st.markdown(
    '<div class="originar-page-banner">'
    "<h2>Application Settings</h2>"
    "<p>Active runtime configuration, limits, and privacy defaults loaded from environment settings.</p>"
    "</div>",
    unsafe_allow_html=True,
)

rows = [
    ("Environment", settings.app_env),
    ("Database", "SQLite (portable to PostgreSQL)"),
    ("Max Upload Size", f"{settings.max_upload_mb} MB"),
    ("Max Document Words", f"{settings.max_document_words:,}"),
    ("Semantic Analysis", "Enabled" if settings.enable_semantic else "Disabled"),
    ("OCR Stage", "Enabled" if settings.enable_ocr else "Disabled"),
    ("External AI Explanations", "Enabled" if settings.enable_ai_explanations else "Disabled (Default)"),
    ("Google OAuth", "Configured" if settings.google_oauth_configured else "Not Configured"),
]

table_rows = "".join(
    f"<tr><td style='padding:10px 14px;border-bottom:1px solid #D5E3E4;font-weight:700;color:#0B2C52;'>{k}</td>"
    f"<td style='padding:10px 14px;border-bottom:1px solid #D5E3E4;color:#1E2E42;'>{v}</td></tr>"
    for k, v in rows
)

st.markdown(
    '<div class="originar-card"><h3>Active Configuration</h3>'
    f'<table style="width:100%;border-collapse:collapse;">{table_rows}</table>'
    "</div>",
    unsafe_allow_html=True,
)

render_footer()
