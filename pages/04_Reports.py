"""Reports — Four-tab evidence report viewer with side-by-side comparison."""

import html
import streamlit as st

from core.session_store import load_latest_analysis
from core.ui_layout import render_footer, render_page_shell
from reports.detailed_report import generate_detailed_html, generate_detailed_pdf
from reports.integrity_report import generate_integrity_pdf
from reports.summary_report import generate_summary_pdf


def _highlight_shared_words(text: str, other_text: str) -> str:
    """Highlight words shared with other_text using safe HTML escaping."""
    other_words = {w.strip(".,;:!?\"'()[]").lower() for w in other_text.split() if len(w) > 2}
    out: list[str] = []
    for token in text.split():
        clean = token.strip(".,;:!?\"'()[]").lower()
        escaped = html.escape(token)
        if clean and clean in other_words:
            out.append(f'<mark style="background:#CBEFEF;color:#0B2C52;padding:1px 3px;border-radius:3px;">{escaped}</mark>')
        else:
            out.append(escaped)
    return " ".join(out)


render_page_shell(active_key="reports", page_title="Reports")

st.markdown(
    '<div class="originar-page-banner">'
    "<h2>Similarity &amp; Integrity Reports</h2>"
    "<p>Examine verified textual matches, source retrieval statuses, side-by-side passages, and deterministic exclusions.</p>"
    "</div>",
    unsafe_allow_html=True,
)

analysis = st.session_state.get("latest_analysis") or load_latest_analysis()

if not analysis:
    st.markdown(
        '<div class="originar-kpi-grid">'
        '<div class="originar-kpi-card"><div class="originar-kpi-label">Overall Similarity</div><div class="originar-kpi-value">&mdash;</div></div>'
        '<div class="originar-kpi-card"><div class="originar-kpi-label">Adjusted Similarity</div><div class="originar-kpi-value">&mdash;</div></div>'
        '<div class="originar-kpi-card"><div class="originar-kpi-label">Verified Matches</div><div class="originar-kpi-value">0</div></div>'
        '<div class="originar-kpi-card"><div class="originar-kpi-label">Potential Signals</div><div class="originar-kpi-value">0</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="originar-card"><h3>No Analysis Selected</h3>'
        "<p>Run an analysis in <strong>New Analysis</strong> to inspect similarity scores, sources, and side-by-side passages.</p></div>",
        unsafe_allow_html=True,
    )
    render_footer()
    st.stop()

scores = analysis["scores"]
gated_matches = analysis["gated_matches"]
exclusions = analysis["exclusions"]
qr = analysis["quality_report"]
structural = analysis.get("structural_review")

overall_str = f"{scores.overall_similarity}%" if scores.overall_similarity is not None else "Unavailable"
adjusted_str = f"{scores.adjusted_similarity}%" if scores.adjusted_similarity is not None else "Unavailable"

st.markdown(
    '<div class="originar-kpi-grid">'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Overall Similarity</div><div class="originar-kpi-value">{overall_str}</div></div>'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Adjusted Similarity</div><div class="originar-kpi-value">{adjusted_str}</div></div>'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Verified Matches</div><div class="originar-kpi-value">{scores.verified_match_count}</div></div>'
    f'<div class="originar-kpi-card"><div class="originar-kpi-label">Potential Semantic</div><div class="originar-kpi-value">{scores.potential_semantic_count}</div></div>'
    "</div>",
    unsafe_allow_html=True,
)

is_guest_run = analysis.get("is_guest_mode", True)
if is_guest_run:
    st.info(
        "Running in **Guest Mode**: interactive report inspection is enabled, while PDF/HTML report downloads "
        "are reserved for **Authorized Users** (sign in with Google from the header)."
    )
else:
    dl1, dl2, dl3, dl4 = st.columns(4)
    dl1.download_button(
        "Download Quick Summary (PDF)",
        data=generate_summary_pdf(analysis),
        file_name=f"originar_summary_{analysis['filename']}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
    dl2.download_button(
        "Download Detailed Report (PDF)",
        data=generate_detailed_pdf(analysis),
        file_name=f"originar_detailed_{analysis['filename']}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
    dl3.download_button(
        "Download Detailed Report (HTML)",
        data=generate_detailed_html(analysis),
        file_name=f"originar_detailed_{analysis['filename']}.html",
        mime="text/html",
        use_container_width=True,
    )
    dl4.download_button(
        "Download Integrity Review (PDF)",
        data=generate_integrity_pdf(analysis),
        file_name=f"originar_integrity_{analysis['filename']}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )

tab1, tab2, tab3, tab4 = st.tabs(
    ["Summary", "Sources", "Passage Comparison", "Exclusions & Methodology"]
)

with tab1:
    st.markdown(
        '<div class="originar-card"><h3>Analysis Summary</h3>'
        f"<p><strong>Document:</strong> {html.escape(analysis['filename'])} ({analysis['doc_type']}) &nbsp;|&nbsp; "
        f"<strong>Words:</strong> {analysis['word_count']:,} &nbsp;|&nbsp; "
        f"<strong>Checksum:</strong> <code>{analysis['checksum'][:16]}...</code></p>"
        f"<ul>"
        f"<li><strong>Exact similarity:</strong> {scores.exact_similarity}%</li>"
        f"<li><strong>Near-exact similarity:</strong> {scores.near_exact_similarity}%</li>"
        f"<li><strong>Fuzzy similarity:</strong> {scores.fuzzy_similarity}%</li>"
        f"<li><strong>Potential semantic coverage (separate):</strong> {scores.semantic_coverage}%</li>"
        f"<li><strong>Extraction quality:</strong> {qr.successfully_processed_pages}/{qr.total_pages} pages processed"
        f"{' (Partial analysis)' if qr.is_partial else ''}</li>"
        "</ul></div>",
        unsafe_allow_html=True,
    )
    if structural is not None:
        obs_items = (
            "".join(
                f"<li><strong>{html.escape(o.category)} ({o.severity}):</strong> {html.escape(o.summary)}</li>"
                for o in structural.observations
            )
            if structural.observations
            else "<li>No strong structural or AI-style indicators detected in body text.</li>"
        )
        st.markdown(
            f'<div class="originar-card"><h3>AI-Style &amp; Structural Review: {html.escape(structural.label)}</h3>'
            f"<ul>{obs_items}</ul>"
            f'<p style="font-size:0.86rem;color:#556579;">{html.escape(structural.disclaimer)}</p></div>',
            unsafe_allow_html=True,
        )

with tab2:
    audit_records = analysis.get("verified_sources_audit") or []
    if not gated_matches and not audit_records:
        st.markdown(
            '<div class="originar-card"><h3>Sources</h3><p>No external or local sources were examined in this run.</p></div>',
            unsafe_allow_html=True,
        )
    else:
        if gated_matches:
            rows_html = "".join(
                f"<tr>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(gm.record.match_id)}</td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(gm.record.source.title)}</td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{gm.record.method.value}</td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{gm.record.match_score}%</td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'><code>{gm.record.evidence_status.value}</code></td>"
                f"</tr>"
                for gm in gated_matches
            )
            st.markdown(
                '<div class="originar-card"><h3>Matched Sources</h3>'
                '<table style="width:100%;border-collapse:collapse;">'
                "<tr><th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>ID</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Source</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Method</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Score</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Evidence Status</th></tr>"
                f"{rows_html}</table></div>",
                unsafe_allow_html=True,
            )
        if audit_records:
            audit_rows = "".join(
                f"<tr>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(sr.candidate.title)}</td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'><code>{sr.retrieval_status}</code></td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{sr.passage_count}</td>"
                f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(sr.status_message)}</td>"
                f"</tr>"
                for sr in audit_records
            )
            st.markdown(
                '<div class="originar-card"><h3>Examined Sources &amp; Retrieval Audit</h3>'
                '<table style="width:100%;border-collapse:collapse;">'
                "<tr><th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Title</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Retrieval Status</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Passages</th>"
                "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Notes</th></tr>"
                f"{audit_rows}</table></div>",
                unsafe_allow_html=True,
            )

    citation_res = analysis.get("citation_analysis")
    if citation_res and citation_res.checked_claims:
        claim_rows = "".join(
            f"<tr>"
            f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(c.citation_marker)}</td>"
            f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(c.reference_title)}</td>"
            f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'><code>{c.alignment_status}</code></td>"
            f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{str(c.overlap_score) + '%' if c.overlap_score is not None else 'N/A'}</td>"
            f"<td style='padding:8px;border-bottom:1px solid #D5E3E4;'>{html.escape(c.citing_sentence[:140])}</td>"
            f"</tr>"
            for c in citation_res.checked_claims
        )
        st.markdown(
            '<div class="originar-card"><h3>Cited Reference Claim Alignment</h3>'
            '<table style="width:100%;border-collapse:collapse;">'
            "<tr><th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Citation</th>"
            "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Reference</th>"
            "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Alignment</th>"
            "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Overlap</th>"
            "<th style='text-align:left;padding:8px;border-bottom:2px solid #03595B;'>Citing Claim</th></tr>"
            f"{claim_rows}</table></div>",
            unsafe_allow_html=True,
        )

with tab3:
    if not gated_matches:
        st.markdown(
            '<div class="originar-card"><h3>Passage Comparison</h3><p>No matched passages to compare.</p></div>',
            unsafe_allow_html=True,
        )
    else:
        for gm in gated_matches:
            rec = gm.record
            src_text = rec.source_passage or "(Source full text unavailable for verification)"
            doc_hl = _highlight_shared_words(rec.document_passage, src_text)
            src_hl = _highlight_shared_words(src_text, rec.document_passage)
            c_left, c_right = st.columns(2)
            with c_left:
                st.markdown(
                    f'<div class="originar-card"><h4>{rec.match_id} — Submitted Passage ({rec.method.value}, {rec.match_score}%)</h4>'
                    f"<p>{doc_hl}</p></div>",
                    unsafe_allow_html=True,
                )
            with c_right:
                st.markdown(
                    f'<div class="originar-card"><h4>Source: {html.escape(rec.source.title)} (<code>{rec.evidence_status.value}</code>)</h4>'
                    f"<p>{src_hl}</p></div>",
                    unsafe_allow_html=True,
                )

with tab4:
    ex_html = (
        "".join(f"<li><strong>{html.escape(ex.exclusion_type)}:</strong> {html.escape(ex.reason)}</li>" for ex in exclusions)
        if exclusions
        else "<li>No exclusions applied.</li>"
    )
    st.markdown(
        f'<div class="originar-card"><h3>Exclusions &amp; Methodology</h3><ul>{ex_html}</ul>'
        f"<p><strong>Eligible Words:</strong> {scores.total_eligible_words} total / {scores.adjusted_eligible_words} after exclusions.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

render_footer()
