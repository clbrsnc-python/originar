"""My Projects — Google-authenticated user-scoped academic projects and deletion controls."""

import html
import streamlit as st

from core.database import get_db_session, init_db
from core.schemas import ProjectType
from core.ui_layout import render_footer, render_page_shell
from services.project_service import create_project, delete_project, list_user_projects


init_db()
render_page_shell(active_key="projects", page_title="My Projects")
user = st.session_state["originar_user"]

st.markdown(
    '<div class="originar-page-banner">'
    "<h2>My Projects</h2>"
    "<p>Organize manuscripts, dissertations, and assignments under private Google-authenticated storage.</p>"
    "</div>",
    unsafe_allow_html=True,
)

if not user.is_authenticated or user.user_id is None:
    st.markdown(
        '<div class="originar-card"><h3>Guest (Temporary Mode)</h3>'
        "<p>You are currently working in <strong>Temporary Mode</strong>. "
        "Sign in with Google from the header to create persistent projects, save analyses, and manage deletion.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    render_footer()
    st.stop()

with st.form("create_project_form"):
    st.markdown("### Create New Project")
    c1, c2 = st.columns([1.4, 1.0])
    p_name = c1.text_input("Project Name")
    p_type = c2.selectbox("Project Type", options=[pt.value for pt in ProjectType])
    p_desc = st.text_input("Description (optional)")
    if st.form_submit_button("Create Project", type="primary"):
        if not p_name.strip():
            st.warning("Please enter a project name.")
        else:
            with get_db_session() as db:
                create_project(db, user.user_id, p_name, p_type, p_desc or None)
            st.success(f"Created project **{p_name.strip()}**.")
            st.rerun()

with get_db_session() as db:
    projects = list_user_projects(db, user.user_id)
    proj_rows = [
        {
            "id": p.id,
            "name": p.project_name,
            "type": p.project_type,
            "status": p.status,
            "doc_count": len(p.documents),
        }
        for p in projects
    ]

if not proj_rows:
    st.markdown(
        '<div class="originar-card"><p>No saved projects yet. Create one above to store analyses privately.</p></div>',
        unsafe_allow_html=True,
    )
else:
    for row in proj_rows:
        c_info, c_del = st.columns([4, 1], vertical_alignment="center")
        with c_info:
            st.markdown(
                f'<div class="originar-card"><strong>{html.escape(row["name"])}</strong> '
                f'({html.escape(row["type"])}) &mdash; {row["doc_count"]} document(s) &mdash; '
                f'<code>{row["status"]}</code></div>',
                unsafe_allow_html=True,
            )
        with c_del:
            if st.button("Delete", key=f"del_proj_{row['id']}"):
                with get_db_session() as db:
                    delete_project(db, row["id"], user.user_id)
                st.rerun()

render_footer()
