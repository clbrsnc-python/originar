"""Convert retrieved source text or scholarly abstracts into SourceTextPassage objects."""

from datetime import datetime, timezone

from discovery.base_provider import DiscoveryCandidate
from document.normalizer import normalise_text
from document.segmenter import segment_document
from matching.candidate_manager import SourceTextPassage


def build_source_passages(
    candidate: DiscoveryCandidate,
    retrieved_text: str,
    is_full_text_retrieved: bool = True,
    max_passages: int = 80,
) -> list[SourceTextPassage]:
    """Segment retrieved source text into normalised SourceTextPassage objects."""
    cleaned = retrieved_text.strip()
    if not cleaned:
        return []

    _, sentences = segment_document(cleaned)
    now = datetime.now(timezone.utc)
    passages: list[SourceTextPassage] = []
    for sent in sentences[:max_passages]:
        if sent.word_count < 4:
            continue
        passages.append(
            SourceTextPassage(
                source_title=candidate.title,
                source_provider=candidate.provider,
                passage_text=sent.original_text,
                normalised_text=normalise_text(sent.original_text),
                source_url=candidate.url,
                source_doi=candidate.doi,
                retrieved_at=now,
                is_full_text_retrieved=is_full_text_retrieved,
            )
        )
    return passages
