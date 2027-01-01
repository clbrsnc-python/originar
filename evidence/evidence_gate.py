"""Mandatory Evidence Gate (Module 07): promotes candidates only with retrieved source text."""

from dataclasses import dataclass

from core.schemas import EvidenceRecord, EvidenceStatus, MatchMethod, SourceRef
from matching.candidate_manager import CandidateMatch


@dataclass(frozen=True)
class GatedMatch:
    """Evidence-gated match retaining document offsets and word count for deterministic scoring."""

    record: EvidenceRecord
    doc_start_offset: int
    doc_end_offset: int
    doc_word_count: int


def evaluate_evidence_gate(candidates: list[CandidateMatch]) -> list[GatedMatch]:
    """Classify each candidate match into one of the four official evidence statuses."""
    gated: list[GatedMatch] = []

    for idx, cand in enumerate(candidates, start=1):
        has_source_text = bool(cand.source_retrieved and cand.source_passage and cand.source_passage.strip())

        if not cand.source_retrieved:
            status = EvidenceStatus.SOURCE_INACCESSIBLE
        elif not has_source_text:
            status = EvidenceStatus.UNVERIFIED_SIGNAL
        elif cand.method == MatchMethod.SEMANTIC:
            # Semantic similarity alone must never produce a verified textual match
            status = EvidenceStatus.POTENTIAL_SEMANTIC_MATCH
        elif cand.method in (MatchMethod.EXACT, MatchMethod.NEAR_EXACT, MatchMethod.FUZZY):
            status = EvidenceStatus.VERIFIED_TEXTUAL_MATCH
        else:
            status = EvidenceStatus.UNVERIFIED_SIGNAL

        record = EvidenceRecord(
            match_id=f"MATCH-{idx:05d}",
            document_passage=cand.doc_passage,
            source=SourceRef(
                title=cand.source_title,
                url=cand.source_url,
                doi=cand.source_doi,
                provider=cand.source_provider,
            ),
            source_passage=cand.source_passage if has_source_text else None,
            method=cand.method,
            match_score=cand.match_score,
            evidence_status=status,
            retrieved_at=cand.retrieved_at,
            excluded=False,
        )
        gated.append(
            GatedMatch(
                record=record,
                doc_start_offset=cand.doc_start_offset,
                doc_end_offset=cand.doc_end_offset,
                doc_word_count=cand.doc_word_count,
            )
        )

    return gated
