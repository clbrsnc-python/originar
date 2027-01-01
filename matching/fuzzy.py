"""Engine C: Fuzzy lexical matching using RapidFuzz."""

from rapidfuzz import fuzz

from core.schemas import MatchMethod
from document.normalizer import normalise_text
from document.segmenter import SentenceSegment
from matching.candidate_manager import CandidateMatch, SourceTextPassage


def find_fuzzy_matches(
    doc_sentences: list[SentenceSegment],
    source_passages: list[SourceTextPassage],
    ratio_threshold: float = 85.0,
    min_words: int = 6,
) -> list[CandidateMatch]:
    """Identify spelling variations and minor lexical edits using RapidFuzz token_sort_ratio."""
    if not doc_sentences or not source_passages:
        return []

    norm_sources = [
        (sp, sp.normalised_text or normalise_text(sp.passage_text))
        for sp in source_passages
        if len((sp.normalised_text or normalise_text(sp.passage_text)).split()) >= min_words
    ]

    matches: list[CandidateMatch] = []
    for sent in doc_sentences:
        if sent.word_count < min_words:
            continue

        for sp, sp_norm in norm_sources:
            score = float(fuzz.token_sort_ratio(sent.normalised_text, sp_norm))
            if score >= ratio_threshold:
                matches.append(
                    CandidateMatch(
                        doc_sentence_index=sent.index,
                        doc_passage=sent.original_text,
                        doc_start_offset=sent.start_offset,
                        doc_end_offset=sent.end_offset,
                        doc_word_count=sent.word_count,
                        source_title=sp.source_title,
                        source_provider=sp.source_provider,
                        source_url=sp.source_url,
                        source_doi=sp.source_doi,
                        source_passage=sp.passage_text,
                        source_retrieved=sp.is_full_text_retrieved,
                        retrieved_at=sp.retrieved_at,
                        method=MatchMethod.FUZZY,
                        match_score=round(score, 2),
                    )
                )

    return matches
