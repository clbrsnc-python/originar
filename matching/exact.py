"""Engine A: Deterministic exact matching (fingerprint & normalised word n-grams)."""

from document.normalizer import compute_passage_fingerprint, normalise_text
from document.segmenter import SentenceSegment, tokenize_words
from core.schemas import MatchMethod
from matching.candidate_manager import CandidateMatch, SourceTextPassage


def _word_ngrams(tokens: list[str], n: int = 6) -> set[tuple[str, ...]]:
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def find_exact_matches(
    doc_sentences: list[SentenceSegment],
    source_passages: list[SourceTextPassage],
    min_words: int = 5,
    ngram_size: int = 6,
) -> list[CandidateMatch]:
    """Identify exact sentence matches and substantial exact n-gram overlaps."""
    if not doc_sentences or not source_passages:
        return []

    by_fingerprint: dict[str, list[SourceTextPassage]] = {}
    source_ngrams: list[tuple[SourceTextPassage, set[tuple[str, ...]]]] = []

    for sp in source_passages:
        norm = sp.normalised_text or normalise_text(sp.passage_text)
        fp = compute_passage_fingerprint(norm)
        by_fingerprint.setdefault(fp, []).append(sp)
        tokens = tokenize_words(norm)
        source_ngrams.append((sp, _word_ngrams(tokens, n=ngram_size)))

    matches: list[CandidateMatch] = []
    for sent in doc_sentences:
        if sent.word_count < min_words:
            continue

        # 1. Full normalised sentence equality via SHA-256 fingerprint
        exact_hits = by_fingerprint.get(sent.fingerprint, [])
        if exact_hits:
            for sp in exact_hits:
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
                        method=MatchMethod.EXACT,
                        match_score=100.0,
                    )
                )
            continue

        # 2. Exact n-gram containment when a longer source passage contains the sentence
        doc_tokens = tokenize_words(sent.normalised_text)
        doc_grams = _word_ngrams(doc_tokens, n=ngram_size)
        if not doc_grams:
            continue

        for sp, sp_grams in source_ngrams:
            if not sp_grams:
                continue
            overlap = doc_grams & sp_grams
            if overlap and len(overlap) / len(doc_grams) >= 0.85:
                score = round(100.0 * len(overlap) / len(doc_grams), 2)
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
                        method=MatchMethod.EXACT,
                        match_score=score,
                    )
                )

    return matches
