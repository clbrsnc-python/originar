"""Originar — Academic Similarity & Integrity Studio (Landing Page)."""

import streamlit as st

from core.database import init_db
from core.ui_layout import render_footer, render_page_shell


init_db()
render_page_shell(active_key="home", page_title="Academic Integrity, with Confidence")

HERO_SVG = (
    '<svg width="420" height="260" viewBox="0 0 420 260" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Originar academic similarity laptop and research books illustration">'
    '<path d="M180 220 C240 120, 320 60, 415 20 L415 220 Z" fill="#BCE8E8" opacity="0.45"/>'
    '<path d="M220 230 C275 145, 345 95, 415 65 L415 230 Z" fill="#0F9A95" opacity="0.16"/>'
    '<rect x="305" y="138" width="96" height="22" rx="3" fill="#0B2C52"/>'
    '<text x="353" y="153" text-anchor="middle" fill="#D7F1F2" font-family="Times New Roman, Times, serif" font-size="11" font-weight="bold">Research</text>'
    '<rect x="300" y="161" width="102" height="22" rx="3" fill="#03595B"/>'
    '<text x="351" y="176" text-anchor="middle" fill="#FFFFFF" font-family="Times New Roman, Times, serif" font-size="11" font-weight="bold">Academia</text>'
    '<rect x="306" y="184" width="98" height="22" rx="3" fill="#173B63"/>'
    '<text x="355" y="199" text-anchor="middle" fill="#D7F1F2" font-family="Times New Roman, Times, serif" font-size="11" font-weight="bold">Integrity</text>'
    '<rect x="44" y="28" width="268" height="172" rx="10" fill="#0B2C52" stroke="#1E4878" stroke-width="2"/>'
    '<rect x="54" y="38" width="248" height="150" rx="5" fill="#F8FBFC"/>'
    '<rect x="64" y="48" width="108" height="96" rx="4" fill="#FFFFFF" stroke="#D5E3E4" stroke-width="1.2"/>'
    '<rect x="184" y="48" width="108" height="96" rx="4" fill="#FFFFFF" stroke="#D5E3E4" stroke-width="1.2"/>'
    '<line x1="74" y1="62" x2="158" y2="62" stroke="#CBD8E3" stroke-width="3.5" stroke-linecap="round"/>'
    '<line x1="74" y1="74" x2="150" y2="74" stroke="#DCE5ED" stroke-width="3.5" stroke-linecap="round"/>'
    '<rect x="74" y="84" width="84" height="12" rx="3" fill="#9EE2DF"/>'
    '<line x1="74" y1="106" x2="154" y2="106" stroke="#DCE5ED" stroke-width="3.5" stroke-linecap="round"/>'
    '<line x1="74" y1="118" x2="142" y2="118" stroke="#DCE5ED" stroke-width="3.5" stroke-linecap="round"/>'
    '<line x1="194" y1="62" x2="278" y2="62" stroke="#CBD8E3" stroke-width="3.5" stroke-linecap="round"/>'
    '<line x1="194" y1="74" x2="270" y2="74" stroke="#DCE5ED" stroke-width="3.5" stroke-linecap="round"/>'
    '<rect x="194" y="84" width="84" height="12" rx="3" fill="#C7D9F1"/>'
    '<line x1="194" y1="106" x2="274" y2="106" stroke="#DCE5ED" stroke-width="3.5" stroke-linecap="round"/>'
    '<line x1="194" y1="118" x2="262" y2="118" stroke="#DCE5ED" stroke-width="3.5" stroke-linecap="round"/>'
    '<rect x="64" y="152" width="228" height="28" rx="6" fill="#FFFFFF" stroke="#C8DCE0" stroke-width="1.2"/>'
    '<rect x="74" y="164" width="5" height="10" fill="#0F9A95"/>'
    '<rect x="81" y="160" width="5" height="14" fill="#03595B"/>'
    '<rect x="88" y="157" width="5" height="17" fill="#0B2C52"/>'
    '<text x="176" y="170" text-anchor="middle" fill="#0B2C52" font-family="Times New Roman, Times, serif" font-size="11.5" font-weight="bold">Similarity Analysis Complete</text>'
    '<circle cx="274" cy="166" r="9" fill="#16845B"/>'
    '<path d="M270 166L273 169L279 163" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="178" cy="96" r="32" fill="#FFFFFF" fill-opacity="0.24" stroke="#0B2C52" stroke-width="5"/>'
    '<line x1="201" y1="119" x2="226" y2="144" stroke="#0B2C52" stroke-width="7" stroke-linecap="round"/>'
    '<path d="M22 200 L334 200 L318 214 L38 214 Z" fill="#CBD7E2" stroke="#9BB0C2" stroke-width="1.2"/>'
    '<rect x="148" y="203" width="60" height="4" rx="2" fill="#7D93A8"/>'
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
