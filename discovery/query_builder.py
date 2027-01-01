"""Minimal query builder (never transmits full unpublished manuscripts)."""

from document.segmenter import SentenceSegment, tokenize_words


def build_search_queries(
    sentences: list[SentenceSegment],
    excluded_indices: set[int] | None = None,
    max_queries: int = 12,
    min_words: int = 8,
    query_word_limit: int = 12,
) -> list[str]:
    """Select representative, minimal search excerpts from non-excluded body sentences."""
    excluded = excluded_indices or set()
    eligible = [
        s
        for s in sentences
        if s.index not in excluded and s.word_count >= min_words and not s.is_quoted
    ]
    if not eligible:
        return []

    # Spread queries evenly across the document rather than clustering in one section
    step = max(1, len(eligible) // max_queries)
    selected = eligible[::step][:max_queries]

    queries: list[str] = []
    seen: set[str] = set()
    for sent in selected:
        tokens = tokenize_words(sent.normalised_text)[:query_word_limit]
        q = " ".join(tokens).strip()
        if q and q not in seen:
            seen.add(q)
            queries.append(q)
    return queries
