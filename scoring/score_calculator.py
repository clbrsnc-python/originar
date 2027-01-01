"""Deterministic Similarity Score Calculator (Module 10)."""

from dataclasses import dataclass

from core.schemas import EvidenceStatus, MatchMethod
from document.segmenter import SentenceSegment
from evidence.evidence_gate import GatedMatch


@dataclass(frozen=True)
class SimilarityScoreBreakdown:
    """Reproducible similarity percentages using unique eligible word positions."""

    total_eligible_words: int
    adjusted_eligible_words: int
    overall_matched_words: int
    adjusted_matched_words: int
    overall_similarity: float | None
    adjusted_similarity: float | None
    exact_similarity: float | None
    near_exact_similarity: float | None
    fuzzy_similarity: float | None
    semantic_coverage: float | None
    verified_match_count: int
    potential_semantic_count: int
    inaccessible_count: int
    unverified_count: int


def _pct(matched: int, total: int) -> float | None:
    if total <= 0:
        return None
    return round(100.0 * matched / total, 2)


def calculate_similarity_scores(
    sentences: list[SentenceSegment],
    gated_matches: list[GatedMatch],
    excluded_sentence_indices: set[int] | None = None,
) -> SimilarityScoreBreakdown:
    """Calculate deterministic, non-overlapping similarity scores across unique sentences."""
    excluded = excluded_sentence_indices or set()

    total_eligible_words = sum(s.word_count for s in sentences)
    adjusted_eligible_words = sum(
        s.word_count for s in sentences if s.index not in excluded
    )

    sentence_by_span = {(s.start_offset, s.end_offset): s for s in sentences}

    verified_overall_sents: set[int] = set()
    verified_adjusted_sents: set[int] = set()
    exact_sents: set[int] = set()
    near_exact_sents: set[int] = set()
    fuzzy_sents: set[int] = set()
    semantic_sents: set[int] = set()

    verified_count = 0
    potential_count = 0
    inaccessible_count = 0
    unverified_count = 0

    for gm in gated_matches:
        status = gm.record.evidence_status
        sent = sentence_by_span.get((gm.doc_start_offset, gm.doc_end_offset))
        sent_idx = sent.index if sent is not None else None

        if status == EvidenceStatus.VERIFIED_TEXTUAL_MATCH:
            verified_count += 1
            if sent_idx is not None:
                verified_overall_sents.add(sent_idx)
                if sent_idx not in excluded:
                    verified_adjusted_sents.add(sent_idx)
                    method = gm.record.method
                    if method == MatchMethod.EXACT:
                        exact_sents.add(sent_idx)
                    elif method == MatchMethod.NEAR_EXACT:
                        near_exact_sents.add(sent_idx)
                    elif method == MatchMethod.FUZZY:
                        fuzzy_sents.add(sent_idx)
        elif status == EvidenceStatus.POTENTIAL_SEMANTIC_MATCH:
            potential_count += 1
            if sent_idx is not None and sent_idx not in excluded:
                semantic_sents.add(sent_idx)
        elif status == EvidenceStatus.SOURCE_INACCESSIBLE:
            inaccessible_count += 1
        else:
            unverified_count += 1

    words_by_idx = {s.index: s.word_count for s in sentences}

    overall_matched = sum(words_by_idx[i] for i in verified_overall_sents)
    adjusted_matched = sum(words_by_idx[i] for i in verified_adjusted_sents)
    exact_matched = sum(words_by_idx[i] for i in exact_sents)
    near_matched = sum(words_by_idx[i] for i in near_exact_sents)
    fuzzy_matched = sum(words_by_idx[i] for i in fuzzy_sents)
    semantic_matched = sum(words_by_idx[i] for i in semantic_sents)

    return SimilarityScoreBreakdown(
        total_eligible_words=total_eligible_words,
        adjusted_eligible_words=adjusted_eligible_words,
        overall_matched_words=overall_matched,
        adjusted_matched_words=adjusted_matched,
        overall_similarity=_pct(overall_matched, total_eligible_words),
        adjusted_similarity=_pct(adjusted_matched, adjusted_eligible_words),
        exact_similarity=_pct(exact_matched, adjusted_eligible_words),
        near_exact_similarity=_pct(near_matched, adjusted_eligible_words),
        fuzzy_similarity=_pct(fuzzy_matched, adjusted_eligible_words),
        semantic_coverage=_pct(semantic_matched, adjusted_eligible_words),
        verified_match_count=verified_count,
        potential_semantic_count=potential_count,
        inaccessible_count=inaccessible_count,
        unverified_count=unverified_count,
    )
