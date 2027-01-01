"""Methodology — Transparent disclosure of detection, verification, and scoring."""

import streamlit as st

from config import get_settings
from core.ui_layout import render_footer, render_page_shell


render_page_shell(active_key="methodology", page_title="Methodology")
settings = get_settings()

st.markdown(
    '<div class="originar-page-banner">'
    "<h2>Methodology &amp; Limitations</h2>"
    f"<p>Methodology Version {settings.methodology_version} &nbsp;|&nbsp; Evidence before conclusions. Verification before reporting.</p>"
    "</div>",
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="originar-card">'
    "<h3>1. Evidence Gate &amp; Source Verification</h3>"
    "<p>Originar separates candidate discovery from verified evidence. A match is marked "
    "<code>VERIFIED_TEXTUAL_MATCH</code> only when actual source text is retrieved and compared against "
    "the submitted document passage. Search snippets are never treated as verified full-text proof.</p>"
    "<h3>2. Deterministic Detection Engines</h3>"
    "<ul>"
    "<li><strong>Exact Matching:</strong> Normalised word sequences, n-grams, and hash fingerprints.</li>"
    "<li><strong>Near-Exact Matching:</strong> Word shingles with MinHash and Jaccard similarity (default threshold 0.70).</li>"
    "<li><strong>Fuzzy Matching:</strong> RapidFuzz lexical overlap (default threshold 85/100).</li>"
    "<li><strong>Semantic Similarity (Optional):</strong> Local CPU embeddings (<code>all-MiniLM-L6-v2</code>, default cosine threshold 0.82), reported separately as <code>POTENTIAL_SEMANTIC_MATCH</code>.</li>"
    "</ul>"
    "<h3>3. Reproducible Scoring Formula</h3>"
    "<p><code>Overall Similarity = 100 &times; unique_matched_eligible_words / total_eligible_words</code></p>"
    "<p>Overlapping matches across multiple sources are never double-counted, and semantic coverage is never added to verified textual similarity.</p>"
    "</div>",
    unsafe_allow_html=True,
)

render_footer()
