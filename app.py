"""Originar — Academic Similarity & Integrity Studio (Landing Page)."""

import streamlit as st

from core.database import init_db
from core.ui_layout import render_footer, render_page_shell


init_db()
render_page_shell(active_key="home", page_title="Academic Integrity, with Confidence")

HERO_SVG = (
    '<svg width="360" height="240" viewBox="0 0 360 240" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Originar document verification illustration">'
    '<circle cx="245" cy="128" r="96" fill="#D5F0F0" opacity="0.55"/>'
    '<rect x="64" y="34" width="150" height="178" rx="6" fill="#F8FBFC" stroke="#C8D9E4" stroke-width="1.5" transform="rotate(-5 64 34)"/>'
    '<rect x="108" y="26" width="166" height="190" rx="6" fill="#FFFFFF" stroke="#B6CAD8" stroke-width="1.8"/>'
    '<line x1="128" y1="54" x2="252" y2="54" stroke="#CBD8E3" stroke-width="4" stroke-linecap="round"/>'
    '<line x1="128" y1="72" x2="244" y2="72" stroke="#DCE5ED" stroke-width="4" stroke-linecap="round"/>'
    '<rect x="128" y="90" width="112" height="28" rx="5" fill="#B5EAE7"/>'
    '<text x="184" y="109" text-anchor="middle" fill="#0B2C52" font-family="Times New Roman, Times, serif" font-size="16" font-weight="bold">Original</text>'
    '<line x1="128" y1="136" x2="252" y2="136" stroke="#DCE5ED" stroke-width="4" stroke-linecap="round"/>'
    '<line x1="128" y1="154" x2="236" y2="154" stroke="#DCE5ED" stroke-width="4" stroke-linecap="round"/>'
    '<line x1="128" y1="172" x2="246" y2="172" stroke="#DCE5ED" stroke-width="4" stroke-linecap="round"/>'
    '<circle cx="184" cy="104" r="46" fill="#FFFFFF" fill-opacity="0.18" stroke="#0B2C52" stroke-width="6"/>'
    '<line x1="217" y1="137" x2="256" y2="176" stroke="#0B2C52" stroke-width="10" stroke-linecap="round"/>'
    '<circle cx="294" cy="112" r="26" fill="#0F9A95" stroke="#FFFFFF" stroke-width="3"/>'
    '<path d="M282 112L290 120L307 103" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

hero_html = (
    '<section class="originar-landing-hero">'
    '<div class="originar-hero-copy">'
    '<h1 class="originar-hero-title">Academic Integrity,<br/>with <span>Confidence</span></h1>'
    '<p class="originar-hero-desc">'
    "Originar is an academic similarity and research integrity studio that helps students "
    "and researchers examine textual similarities, trace accessible original sources, "
    "verify references, and evaluate academic writing."
    "</p>"
    '<a class="originar-hero-cta" href="?nav=new_analysis" target="_self">'
    "&#128269; &nbsp;Start Checking &rarr;"
    "</a>"
    '<div class="originar-hero-meta">'
    "Evidence-First &nbsp;&bull;&nbsp; Reproducible &nbsp;&bull;&nbsp; Transparent"
    "</div>"
    "</div>"
    f'<div class="originar-hero-visual">{HERO_SVG}</div>'
    "</section>"
)
st.markdown(hero_html, unsafe_allow_html=True)

st.markdown(
    """
    <section class="originar-feature-strip" aria-label="Core Capabilities">
      <div class="originar-feature-item">
        <div class="originar-feature-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><circle cx="11" cy="14" r="2.5"/><line x1="13" y1="16" x2="16" y2="19"/></svg>
        </div>
        <div>
          <p class="originar-feature-title">Check Similarity</p>
          <p class="originar-feature-text">Detect exact, near-exact, fuzzy, and semantic overlaps</p>
        </div>
      </div>
      <div class="originar-feature-item">
        <div class="originar-feature-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>
        </div>
        <div>
          <p class="originar-feature-title">Trace Sources</p>
          <p class="originar-feature-text">Query OpenAlex, Crossref, and Semantic Scholar</p>
        </div>
      </div>
      <div class="originar-feature-item">
        <div class="originar-feature-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>
        </div>
        <div>
          <p class="originar-feature-title">Verify Evidence</p>
          <p class="originar-feature-text">Promote matches only with retrieved source passages</p>
        </div>
      </div>
      <div class="originar-feature-item">
        <div class="originar-feature-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
        </div>
        <div>
          <p class="originar-feature-title">Evaluate Writing</p>
          <p class="originar-feature-text">Review citations, exclusions, and PDF reports</p>
        </div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

c1, c2 = st.columns(2)
with c1:
    st.markdown(
        """
        <div class="originar-card">
          <h3>For Students &amp; Researchers</h3>
          <p>
            Designed for undergraduate assignments, theses, dissertations, journal manuscripts,
            and review articles. Configure exclusions for bibliographies, acknowledgements,
            and properly quoted passages while viewing both pre-exclusion and post-exclusion metrics.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Open Student / Researcher Analysis", use_container_width=True):
        st.switch_page("pages/02_New_Analysis.py")

with c2:
    st.markdown(
        """
        <div class="originar-card">
          <h3>Methodology, Limitations &amp; Privacy</h3>
          <p>
            Originar verifies matches strictly against accessible scholarly and public web text.
            It never fabricates sources or DOIs, never uses search snippets as full-text proof,
            and keeps uploaded manuscripts private by default without adding them to shared databases.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Read Full Methodology & Limits", use_container_width=True):
        st.switch_page("pages/05_Methodology.py")

render_footer()
