"""Dashboard — Overview of analyses, projects, and provider availability."""

import streamlit as st
from sqlalchemy import func, select

from config import get_settings
from core.database import get_db_session, init_db
from core.models import Analysis, Project
from core.ui_layout import render_footer, render_page_shell


init_db()
render_page_shell(active_key="dashboard", page_title="Dashboard")
settings = get_settings()

with get_db_session() as db:
    total_projects = db.scalar(select(func.count(Project.id))) or 0
    total_analyses = db.scalar(select(func.count(Analysis.id))) or 0
    recent_projects = db.scalars(
        select(Project).order_by(Project.created_at.desc()).limit(5)
    ).all()

st.markdown(
    '<div class="originar-page-banner">'
    "<h2>Workspace Dashboard</h2>"
    "<p>Monitor analysis history, saved academic projects, and external discovery provider status.</p>"
    "</div>",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="originar-kpi-grid">'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Total Analyses</div><div class="originar-kpi-value">{total_analyses}</div></div>'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Saved Projects</div><div class="originar-kpi-value">{total_projects}</div></div>'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Semantic Engine</div><div class="originar-kpi-value">{"Active" if settings.enable_semantic else "Disabled"}</div></div>'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Web Discovery</div><div class="originar-kpi-value">{"Brave API" if settings.brave_search_api_key else "DuckDuckGo"}</div></div>'
    "</div>",
    unsafe_allow_html=True,
)

left, right = st.columns(2)
with left:
    items_html = (
        "".join(f"<li><strong>{p.project_name}</strong> ({p.project_type}) &mdash; {p.status}</li>" for p in recent_projects)
        if recent_projects
        else "<li>No saved projects yet. Start a Temporary or Saved analysis in <strong>New Analysis</strong>.</li>"
    )
    st.markdown(
        f'<div class="originar-card"><h3>Recent Projects</h3><ul>{items_html}</ul></div>',
        unsafe_allow_html=True,
    )

with right:
    oa_status = "API Key Configured" if settings.openalex_api_key else "Polite Pool"
    s2_status = "API Key Configured" if settings.semantic_scholar_api_key else "Public Tier"
    web_status = "Brave API Configured" if settings.brave_search_api_key else "DuckDuckGo Web Discovery (Zero-Key)"
    st.markdown(
        '<div class="originar-card"><h3>Source Discovery Providers</h3><ul>'
        f"<li><strong>OpenAlex:</strong> Ready ({oa_status})</li>"
        "<li><strong>Crossref:</strong> Ready (Public REST API)</li>"
        f"<li><strong>Semantic Scholar:</strong> Ready ({s2_status})</li>"
        f"<li><strong>Web Search:</strong> {web_status}</li>"
        "</ul></div>",
        unsafe_allow_html=True,
    )

render_footer()
