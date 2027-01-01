"""Stage 3 tests: exact, near-exact, fuzzy, semantic gate, exclusions, and deterministic scoring."""

from datetime import datetime, timezone

from core.schemas import AnalysisConfig, EvidenceStatus, MatchMethod
from document.classifier import classify_sections
from document.normalizer import normalise_text
from document.segmenter import segment_document
from evidence.evidence_gate import evaluate_evidence_gate
from matching.candidate_manager import CandidateMatch, SourceTextPassage
from matching.deduplicator import deduplicate_candidates
from matching.exact import find_exact_matches
from matching.fuzzy import find_fuzzy_matches
from matching.near_exact import find_near_exact_matches
from scoring.exclusions import compute_exclusions
from scoring.score_calculator import calculate_similarity_scores


def _make_source(title: str, text: str, retrieved: bool = True) -> SourceTextPassage:
    return SourceTextPassage(
        source_title=title,
        source_provider="user_supplied",
        passage_text=text,
        normalised_text=normalise_text(text),
        retrieved_at=datetime.now(timezone.utc),
        is_full_text_retrieved=retrieved,
    )


def test_exact_near_exact_and_fuzzy_matching():
    doc_text = (
        "Urban plastic waste management requires coordinated municipal governance across cities.\n\n"
        "Household recycling rates depend heavily on convenient collection infrastructure and public trust.\n\n"
        "Completely original concluding remark about future longitudinal fieldwork."
    )
    _, sents = segment_document(doc_text)
    sources = [
        _make_source("Source A", "Urban plastic waste management requires coordinated municipal governance across cities."),
        _make_source("Source B", "Household recycling rates depend heavily on convenient collection infrastructure and civic trust."),
    ]

    exact = find_exact_matches(sents, sources)
    assert len(exact) == 1
    assert exact[0].method == MatchMethod.EXACT
    assert exact[0].match_score == 100.0

    near = find_near_exact_matches(sents, sources, jaccard_threshold=0.65)
    assert any(m.doc_sentence_index == 1 for m in near)

    fuzzy = find_fuzzy_matches(sents, sources, ratio_threshold=85.0)
    assert any(m.doc_sentence_index == 1 for m in fuzzy)


def test_evidence_gate_never_upgrades_semantic_or_inaccessible():
    now = datetime.now(timezone.utc)
    cands = [
        CandidateMatch(
            doc_sentence_index=0,
            doc_passage="Test sentence one.",
            doc_start_offset=0,
            doc_end_offset=18,
            doc_word_count=3,
            source_title="Semantic Paper",
            source_provider="openalex",
            source_url="https://example.org/a",
            source_doi=None,
            source_passage="Different wording with similar meaning.",
            source_retrieved=True,
            retrieved_at=now,
            method=MatchMethod.SEMANTIC,
            match_score=88.5,
        ),
        CandidateMatch(
            doc_sentence_index=1,
            doc_passage="Test sentence two.",
            doc_start_offset=20,
            doc_end_offset=38,
            doc_word_count=3,
            source_title="Paywalled Paper",
            source_provider="crossref",
            source_url="https://example.org/b",
            source_doi="10.1000/test",
            source_passage=None,
            source_retrieved=False,
            retrieved_at=now,
            method=MatchMethod.EXACT,
            match_score=100.0,
        ),
    ]
    gated = evaluate_evidence_gate(cands)
    assert gated[0].record.evidence_status == EvidenceStatus.POTENTIAL_SEMANTIC_MATCH
    assert gated[1].record.evidence_status == EvidenceStatus.SOURCE_INACCESSIBLE


def test_overlapping_sources_not_double_counted_and_exclusions_work():
    doc_text = (
        "Introduction\n\n"
        "Plastic waste accumulates rapidly in dense coastal cities.\n\n"
        "\"Direct quoted material from an earlier policy report.\"\n\n"
        "References\n"
        "Smith, J. (2020). Urban waste."
    )
    paras, sents = segment_document(doc_text)
    sections = classify_sections(paras)
    sources = [
        _make_source("Source 1", "Plastic waste accumulates rapidly in dense coastal cities."),
        _make_source("Source 2", "Plastic waste accumulates rapidly in dense coastal cities."),
    ]
    raw_hits = find_exact_matches(sents, sources)
    assert len(raw_hits) == 2

    gated = evaluate_evidence_gate(deduplicate_candidates(raw_hits))
    config = AnalysisConfig(exclude_bibliography=True, exclude_quotations=True)
    excluded_idx, records = compute_exclusions(sents, sections, config)
    scores = calculate_similarity_scores(sents, gated, excluded_idx)

    # Matched sentence has 8 words; it must only be counted once (not 16 words)
    assert scores.overall_matched_words == 8
    assert scores.adjusted_matched_words == 8
    assert len(records) >= 2
    # Reproducibility check
    scores_repeat = calculate_similarity_scores(sents, gated, excluded_idx)
    assert scores == scores_repeat
