"""Shared candidate match and source passage structures for matching engines."""

from dataclasses import dataclass
from datetime import datetime

from core.schemas import MatchMethod


@dataclass(frozen=True)
class SourceTextPassage:
    """Normalised passage from an accessible or user-supplied source."""

    source_title: str
    source_provider: str
    passage_text: str
    normalised_text: str
    source_url: str | None = None
    source_doi: str | None = None
    retrieved_at: datetime | None = None
    is_full_text_retrieved: bool = True


@dataclass(frozen=True)
class CandidateMatch:
    """Raw candidate match produced by one of the four similarity engines."""

    doc_sentence_index: int
    doc_passage: str
    doc_start_offset: int
    doc_end_offset: int
    doc_word_count: int
    source_title: str
    source_provider: str
    source_url: str | None
    source_doi: str | None
    source_passage: str | None
    source_retrieved: bool
    retrieved_at: datetime | None
    method: MatchMethod
    match_score: float
