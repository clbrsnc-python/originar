"""Engine B: Near-exact matching using word shingles, MinHash, and Jaccard similarity."""

from datasketch import MinHash

from core.schemas import MatchMethod
from document.normalizer import normalise_text
from document.segmenter import SentenceSegment, tokenize_words
from matching.candidate_manager import CandidateMatch, SourceTextPassage


def _build_shingles(tokens: list[str], k: int = 3) -> set[str]:
    if len(tokens) < k:
        return set(tokens)
    return {" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def _minhash_signature(shingles: set[str], num_perm: int = 128) -> MinHash:
    mh = MinHash(num_perm=num_perm)
    for sh in shingles:
        mh.update(sh.encode("utf-8"))
    return mh


def find_near_exact_matches(
    doc_sentences: list[SentenceSegment],
    source_passages: list[SourceTextPassage],
    jaccard_threshold: float = 0.70,
    min_words: int = 6,
    shingle_size: int = 2,
) -> list[CandidateMatch]:
    """Detect lightly edited or reordered passages via MinHash and exact Jaccard verification."""
    if not doc_sentences or not source_passages:
        return []

    source_index: list[tuple[SourceTextPassage, set[str], MinHash]] = []
    for sp in source_passages:
        norm = sp.normalised_text or normalise_text(sp.passage_text)
        tokens = tokenize_words(norm)
        if len(tokens) < min_words:
            continue
        shingles = _build_shingles(tokens, k=shingle_size)
        source_index.append((sp, shingles, _minhash_signature(shingles)))

    matches: list[CandidateMatch] = []
    for sent in doc_sentences:
        if sent.word_count < min_words:
            continue
        doc_tokens = tokenize_words(sent.normalised_text)
        doc_shingles = _build_shingles(doc_tokens, k=shingle_size)
        if not doc_shingles:
            continue
        doc_mh = _minhash_signature(doc_shingles)

        for sp, sp_shingles, sp_mh in source_index:
            # Fast MinHash pre-filter before exact Jaccard check
            if doc_mh.jaccard(sp_mh) < max(0.0, jaccard_threshold - 0.12):
                continue

            union_len = len(doc_shingles | sp_shingles)
            if union_len == 0:
                continue
            exact_jaccard = len(doc_shingles & sp_shingles) / union_len
            if exact_jaccard >= jaccard_threshold:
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
                        method=MatchMethod.NEAR_EXACT,
                        match_score=round(exact_jaccard * 100.0, 2),
                    )
                )

    return matches
