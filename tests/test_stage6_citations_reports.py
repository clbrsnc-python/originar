"""Stage 6 tests: cited reference claim alignment and ReportLab PDF/HTML report generation."""

from datetime import datetime, timezone

from core.schemas import AnalysisConfig, ExtractionQualityReport
from discovery.base_provider import DiscoveryCandidate
from document.classifier import classify_sections
from document.normalizer import normalise_text
from document.segmenter import segment_document
from evidence.citation_checker import parse_reference_entries, verify_cited_claims
from evidence.evidence_gate import evaluate_evidence_gate
from evidence.structural_signals import analyze_structural_signals
from matching.candidate_manager import SourceTextPassage
from matching.exact import find_exact_matches
from reports.detailed_report import generate_detailed_html, generate_detailed_pdf
from reports.integrity_report import generate_integrity_pdf
from reports.summary_report import REPORT_DISCLAIMER, generate_summary_pdf
from scoring.exclusions import compute_exclusions
from scoring.score_calculator import calculate_similarity_scores


def test_cited_claim_alignment_with_references():
    text = (
        "Introduction\n\n"
        "Plastic production reached roughly 8.3 billion tonnes by 2015 (Geyer, 2017).\n\n"
        "Quantum computing algorithms solve prime factorization rapidly (Geyer, 2017).\n\n"
        "References\n\n"
        "Geyer, R. (2017). Production, use, and fate of all plastics ever made. Science Advances."
    )
    paras, sents = segment_document(text)
    secs = classify_sections(paras)
    entries = parse_reference_entries(paras, secs)
    assert len(entries) == 1
    assert entries[0].first_author_surname == "Geyer"
    assert entries[0].year == "2017"

    offline = {
        "geyer_2017": (
            DiscoveryCandidate(
                provider="openalex",
                title="Production, use, and fate of all plastics ever made",
                doi="10.1126/sciadv.1700782",
                url="https://example.org/geyer2017",
            ),
            "We present the first global analysis of all mass-produced plastics ever made, estimating 8.3 billion metric tons of virgin plastics produced.",
        )
    }
    res = verify_cited_claims(sents, paras, secs, offline_candidates=offline)
    assert len(res.checked_claims) == 2
    assert res.checked_claims[0].alignment_status == "ALIGNED_WITH_SOURCE"
    assert res.checked_claims[1].alignment_status == "WEAK_ALIGNMENT_REVIEW"


def test_pdf_and_html_report_generation():
    doc_text = "Introduction\n\nUrban plastic waste requires municipal governance (Smith, 2020).\n\nReferences\n\nSmith, J. (2020). Urban Waste."
    paras, sents = segment_document(doc_text)
    secs = classify_sections(paras)
    src = [
        SourceTextPassage(
            source_title="Urban Waste",
            source_provider="user_supplied",
            passage_text="Urban plastic waste requires municipal governance (Smith, 2020).",
            normalised_text=normalise_text("Urban plastic waste requires municipal governance (Smith, 2020)."),
            retrieved_at=datetime.now(timezone.utc),
            is_full_text_retrieved=True,
        )
    ]
    gated = evaluate_evidence_gate(find_exact_matches(sents, src))
    exc_idx, applied_exc = compute_exclusions(sents, secs, AnalysisConfig())
    scores = calculate_similarity_scores(sents, gated, exc_idx)
    structural = analyze_structural_signals(paras, sents, exc_idx)

    analysis = {
        "filename": "sample.pdf",
        "checksum": "a" * 64,
        "doc_type": "Review Article",
        "word_count": 14,
        "quality_report": ExtractionQualityReport(
            total_pages=1,
            successfully_processed_pages=1,
            failed_pages=0,
            ocr_processed_pages=0,
            extracted_word_count=14,
        ),
        "gated_matches": gated,
        "exclusions": applied_exc,
        "scores": scores,
        "structural_review": structural,
        "citation_analysis": None,
    }

    p_sum = generate_summary_pdf(analysis)
    p_det = generate_detailed_pdf(analysis)
    p_int = generate_integrity_pdf(analysis)
    h_det = generate_detailed_html(analysis)

    assert p_sum.startswith(b"%PDF")
    assert p_det.startswith(b"%PDF")
    assert p_int.startswith(b"%PDF")
    assert REPORT_DISCLAIMER in h_det
