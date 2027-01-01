"""New Analysis — Document intake, detection settings, and live pipeline execution."""

from datetime import datetime, timezone

import streamlit as st

from config import get_settings
from core.schemas import AnalysisConfig, ProjectType
from core.session_store import save_latest_analysis
from core.ui_layout import render_footer, render_page_shell
from discovery.discovery_manager import DiscoveryManager
from discovery.query_builder import build_search_queries
from document.classifier import classify_sections
from document.extractor import extract_from_bytes, extract_from_pasted_text
from document.normalizer import detect_citation_markers, detect_dois, normalise_text
from document.segmenter import segment_document
from evidence.citation_checker import verify_cited_claims
from evidence.evidence_gate import evaluate_evidence_gate
from evidence.structural_signals import analyze_structural_signals
from matching.candidate_manager import SourceTextPassage
from matching.deduplicator import deduplicate_candidates
from matching.exact import find_exact_matches
from matching.fuzzy import find_fuzzy_matches
from matching.near_exact import find_near_exact_matches
from matching.semantic import find_semantic_matches, is_semantic_available
from retrieval.source_verifier import SourceVerificationService
from scoring.exclusions import compute_exclusions
from scoring.score_calculator import calculate_similarity_scores


render_page_shell(active_key="new_analysis", page_title="New Analysis")
settings = get_settings()

st.markdown(
    '<div class="originar-page-banner">'
    "<h2>New Similarity Analysis</h2>"
    "<p>Upload a document or paste text, and configure the analysis settings below.</p>"
    "</div>"
    '<div class="originar-stepper">'
    '<span class="originar-step active"><span class="originar-step-num">1</span>Document</span>'
    '<span class="originar-step-line"></span>'
    '<span class="originar-step active"><span class="originar-step-num">2</span>Analysis settings</span>'
    '<span class="originar-step-line"></span>'
    '<span class="originar-step"><span class="originar-step-num">3</span>Review</span>'
    "</div>",
    unsafe_allow_html=True,
)

left_col, right_col = st.columns([1.08, 0.92], gap="large")

with left_col:
    st.markdown('<div class="originar-panel-header">1. Document</div>', unsafe_allow_html=True)
    input_mode = st.radio(
        "Input Method",
        options=["Upload Document (PDF, DOCX, TXT)", "Paste Text"],
        horizontal=True,
        label_visibility="collapsed",
    )
    uploaded_file = None
    pasted_text = ""
    if input_mode.startswith("Upload"):
        uploaded_file = st.file_uploader(
            f"Upload PDF, DOCX, TXT or paste text (Max {settings.max_upload_mb} MB | Max {settings.max_document_words:,} words)",
            type=["pdf", "docx", "txt"],
        )
    else:
        pasted_text = st.text_area("Paste academic manuscript or excerpt", height=200)

    doc_type = st.selectbox("Document Category", options=[pt.value for pt in ProjectType])
    user = st.session_state["originar_user"]
    mode_options = ["Guest Mode", "Authorized Users"]
    default_mode_idx = 1 if user.is_authenticated else 0
    privacy_mode = st.radio(
        "Access Mode",
        options=mode_options,
        index=default_mode_idx,
        horizontal=True,
    )

with right_col:
    st.markdown('<div class="originar-panel-header">2. Detection settings</div>', unsafe_allow_html=True)
    st.markdown('<div class="originar-subbar">Matching Methods</div>', unsafe_allow_html=True)
    c_exact = st.checkbox("Exact matching", value=True)
    c_near = st.checkbox("Near-exact matching", value=True)
    c_fuzzy = st.checkbox("Fuzzy matching", value=True)
    semantic_ready = is_semantic_available()
    c_semantic = st.checkbox(
        "Semantic similarity",
        value=semantic_ready,
        disabled=not semantic_ready,
    )
    c_scholarly = st.checkbox("Scholarly discovery", value=True)
    c_web = st.checkbox(
        "Public web discovery",
        value=True,
        help="Uses Brave Search if BRAVE_SEARCH_API_KEY is configured, otherwise zero-key DuckDuckGo web discovery.",
    )
    st.markdown('<div class="originar-subbar">Exclusions</div>', unsafe_allow_html=True)
    ex_ack = st.checkbox("Exclude acknowledgements", value=True)
    ex_quo = st.checkbox("Exclude direct quotations", value=False)
    ex_bib = st.checkbox("Exclude Reference Section from Checking", value=True)

st.markdown('<div class="originar-panel-header" style="margin-top:16px;">3. Reference source (optional)</div>', unsafe_allow_html=True)
ref_title = st.text_input("Reference source title", value="User-Supplied Reference Document")
ref_text = st.text_area(
    "Paste reference source text to compare against (optional)",
    placeholder="Enter text here...",
    height=110,
)

bar_left, bar_right = st.columns([2.6, 1.0], vertical_alignment="center")
with bar_left:
    st.markdown(
        '<div class="originar-action-bar">'
        '<strong>Ready to proceed?</strong> Review your settings and click <em>"Run Analysis"</em>.'
        "</div>",
        unsafe_allow_html=True,
    )
with bar_right:
    run_clicked = st.button("Run Analysis →", type="primary", use_container_width=True)

if run_clicked:
    if not uploaded_file and not pasted_text.strip():
        st.warning("Please upload a supported file (PDF, DOCX, TXT) or paste text first.")
    else:
        try:
            if uploaded_file is not None:
                extracted = extract_from_bytes(uploaded_file.name, uploaded_file.getvalue())
            else:
                extracted = extract_from_pasted_text(pasted_text)

            paragraphs, sentences = segment_document(extracted.original_text)
            sections = classify_sections(paragraphs)
            citations = detect_citation_markers(extracted.original_text)
            dois = detect_dois(extracted.original_text)
            qr = extracted.quality_report

            config = AnalysisConfig(
                enable_exact=c_exact,
                enable_near_exact=c_near,
                enable_fuzzy=c_fuzzy,
                enable_semantic=c_semantic,
                enable_scholarly_discovery=c_scholarly,
                enable_web_discovery=c_web,
                exclude_bibliography=ex_bib,
                exclude_acknowledgements=ex_ack,
                exclude_quotations=ex_quo,
                privacy_mode="saved" if privacy_mode == "Authorized Users" else "temporary",
            )

            excluded_indices, applied_exclusions = compute_exclusions(sentences, sections, config)
            structural_review = analyze_structural_signals(paragraphs, sentences, excluded_indices)

            source_passages: list[SourceTextPassage] = []
            discovery_warnings: list[str] = []
            verified_sources_audit = []
            citation_analysis = None

            if ref_text.strip():
                _, ref_sents = segment_document(ref_text.strip())
                now = datetime.now(timezone.utc)
                for rs in ref_sents:
                    source_passages.append(
                        SourceTextPassage(
                            source_title=ref_title.strip() or "User-Supplied Reference",
                            source_provider="user_supplied",
                            passage_text=rs.original_text,
                            normalised_text=normalise_text(rs.original_text),
                            retrieved_at=now,
                            is_full_text_retrieved=True,
                        )
                    )

            if config.enable_scholarly_discovery or config.enable_web_discovery:
                with st.status("Running scholarly & web discovery and source verification...", expanded=False) as status_box:
                    queries = build_search_queries(sentences, excluded_indices, max_queries=6)
                    status_box.write(f"Generated {len(queries)} minimal search queries from non-excluded body text.")
                    disc_summary = DiscoveryManager().discover(
                        queries,
                        enable_scholarly=config.enable_scholarly_discovery,
                        enable_web=config.enable_web_discovery,
                        per_query_limit=3,
                    )
                    discovery_warnings.extend(disc_summary.warnings)
                    status_box.write(f"Identified {len(disc_summary.candidates)} candidate source(s). Verifying accessible content...")
                    ver_batch = SourceVerificationService().verify_candidates(
                        disc_summary.candidates, max_sources_to_fetch=15
                    )
                    source_passages.extend(ver_batch.passages)
                    verified_sources_audit = ver_batch.source_records
                    status_box.write("Checking in-text cited claims against accessible reference entries...")
                    citation_analysis = verify_cited_claims(
                        sentences, paragraphs, sections, max_refs_to_check=30
                    )
                    status_box.update(
                        label=(
                            f"Discovery complete: {len(verified_sources_audit)} source(s) checked, "
                            f"{len(citation_analysis.checked_claims)} cited claim(s) evaluated."
                        ),
                        state="complete",
                    )

            candidates = []
            semantic_note = None
            if source_passages:
                eligible_sents = [s for s in sentences if s.index not in excluded_indices]
                if config.enable_exact:
                    candidates.extend(find_exact_matches(eligible_sents, source_passages))
                if config.enable_near_exact:
                    candidates.extend(
                        find_near_exact_matches(
                            eligible_sents, source_passages, config.thresholds.near_exact_jaccard
                        )
                    )
                if config.enable_fuzzy:
                    candidates.extend(
                        find_fuzzy_matches(
                            eligible_sents, source_passages, config.thresholds.fuzzy_ratio
                        )
                    )
                if config.enable_semantic:
                    sem_hits, semantic_note = find_semantic_matches(
                        eligible_sents, source_passages, config.thresholds.semantic_cosine
                    )
                    candidates.extend(sem_hits)

            deduped = deduplicate_candidates(candidates)
            gated = evaluate_evidence_gate(deduped)
            scores = calculate_similarity_scores(sentences, gated, excluded_indices)

            analysis_payload = {
                "filename": extracted.filename,
                "checksum": extracted.checksum,
                "doc_type": doc_type,
                "word_count": extracted.word_count,
                "quality_report": qr,
                "sections": sections,
                "citations_count": len(citations),
                "dois_count": len(dois),
                "gated_matches": gated,
                "exclusions": applied_exclusions,
                "scores": scores,
                "structural_review": structural_review,
                "citation_analysis": citation_analysis,
                "verified_sources_audit": verified_sources_audit,
                "discovery_warnings": discovery_warnings,
                "config": config,
                "is_guest_mode": (not user.is_authenticated) or (privacy_mode != "Authorized Users"),
                "semantic_note": semantic_note,
                "has_sources": bool(source_passages),
            }
            st.session_state["latest_analysis"] = analysis_payload
            save_latest_analysis(analysis_payload)

            if qr.is_partial:
                st.warning(
                    "Partial analysis: Some pages could not be read automatically (for example, scanned images without OCR). "
                    "Originar has processed all readable text and disclosed the skipped pages below."
                )

            if semantic_note:
                st.info(semantic_note)

            if not source_passages:
                st.info(
                    "Extraction completed, but no accessible external source text was retrieved. "
                    "Paste a reference source above to test local matching, or open **Reports** to view the structural review."
                )
            else:
                st.success(
                    f"Analysis complete across {len(verified_sources_audit) + (1 if ref_text.strip() else 0)} source(s): "
                    f"**{scores.verified_match_count}** verified textual match(es) and "
                    f"**{scores.potential_semantic_count}** potential semantic signal(s). Open **Reports** to inspect side-by-side passages."
                )

            st.markdown(
                '<div class="originar-kpi-grid">'
                f'<div class="originar-kpi-card"><div class="originar-kpi-label">Overall Similarity</div><div class="originar-kpi-value">{scores.overall_similarity if scores.overall_similarity is not None else "&mdash;"}%</div></div>'
                f'<div class="originar-kpi-card"><div class="originar-kpi-label">Adjusted Similarity</div><div class="originar-kpi-value">{scores.adjusted_similarity if scores.adjusted_similarity is not None else "&mdash;"}%</div></div>'
                f'<div class="originar-kpi-card"><div class="originar-kpi-label">Verified Matches</div><div class="originar-kpi-value">{scores.verified_match_count}</div></div>'
                f'<div class="originar-kpi-card"><div class="originar-kpi-label">Extracted Words</div><div class="originar-kpi-value">{extracted.word_count:,}</div></div>'
                "</div>",
                unsafe_allow_html=True,
            )

            if structural_review.classification == "AI_STYLE_SIGNALS_DETECTED":
                st.warning(f"**{structural_review.label}**")
            elif structural_review.classification == "MODERATE_SIGNALS":
                st.info(f"**{structural_review.label}**")
            else:
                st.success(f"**{structural_review.label}**")

            if structural_review.observations:
                obs_html = "".join(
                    f"<li><strong>{o.category} ({o.severity}):</strong> {o.summary}</li>"
                    for o in structural_review.observations
                )
                st.markdown(
                    f'<div class="originar-card"><h3>Structural &amp; AI-Style Observations (Non-Plagiarism Review)</h3>'
                    f"<ul>{obs_html}</ul>"
                    f'<p style="font-size:0.86rem;color:#556579;">{structural_review.disclaimer}</p></div>',
                    unsafe_allow_html=True,
                )

            if qr.warnings:
                for w in qr.warnings:
                    st.warning(w)

        except ValueError as exc:
            st.error(f"Document intake failed: {exc}")

render_footer()
