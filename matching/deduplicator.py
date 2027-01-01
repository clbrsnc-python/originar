"""Deduplicate overlapping candidate matches by document sentence and method priority."""

from core.schemas import MatchMethod
from matching.candidate_manager import CandidateMatch


_METHOD_PRIORITY = {
    MatchMethod.EXACT: 4,
    MatchMethod.NEAR_EXACT: 3,
    MatchMethod.FUZZY: 2,
    MatchMethod.SEMANTIC: 1,
}


def deduplicate_candidates(candidates: list[CandidateMatch]) -> list[CandidateMatch]:
    """Keep the strongest evidence match per (doc_start_offset, doc_end_offset, source_title)."""
    best_by_key: dict[tuple[int, int, str], CandidateMatch] = {}

    for cand in candidates:
        key = (cand.doc_start_offset, cand.doc_end_offset, cand.source_title)
        existing = best_by_key.get(key)
        if existing is None:
            best_by_key[key] = cand
            continue

        cand_rank = (_METHOD_PRIORITY[cand.method], cand.match_score)
        existing_rank = (_METHOD_PRIORITY[existing.method], existing.match_score)
        if cand_rank > existing_rank:
            best_by_key[key] = cand

    return sorted(
        best_by_key.values(),
        key=lambda m: (m.doc_start_offset, -_METHOD_PRIORITY[m.method], -m.match_score),
    )
