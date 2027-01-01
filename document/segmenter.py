"""Paragraph and sentence segmentation preserving immutable original offsets."""

from dataclasses import dataclass, field
import re

from document.normalizer import (
    compute_passage_fingerprint,
    detect_citation_markers,
    normalise_text,
)


_PARAGRAPH_SPLIT_RE = re.compile(r"\n\s*\n+")
_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")
_WORD_TOKEN_RE = re.compile(r"\b\w+(?:['’-]\w+)*\b")


@dataclass
class SentenceSegment:
    """Single sentence mapped to exact character offsets in original_text."""

    index: int
    original_text: str
    normalised_text: str
    start_offset: int
    end_offset: int
    word_count: int
    fingerprint: str
    citation_markers: list[str] = field(default_factory=list)
    is_quoted: bool = False


@dataclass
class ParagraphSegment:
    """Single paragraph mapped to exact character offsets in original_text."""

    index: int
    original_text: str
    normalised_text: str
    start_offset: int
    end_offset: int
    word_count: int
    fingerprint: str
    sentences: list[SentenceSegment] = field(default_factory=list)


def tokenize_words(text: str) -> list[str]:
    """Tokenise normalised text into word tokens."""
    return _WORD_TOKEN_RE.findall(text)


def _is_primarily_quoted(text: str) -> bool:
    stripped = text.strip()
    return (
        len(stripped) >= 2
        and stripped[0] in ('"', "\u201c")
        and stripped[-1] in ('"', "\u201d")
    )


def segment_document(original_text: str) -> tuple[list[ParagraphSegment], list[SentenceSegment]]:
    """Segment immutable original_text into paragraphs and sentences with exact offsets."""
    paragraphs: list[ParagraphSegment] = []
    all_sentences: list[SentenceSegment] = []

    cursor = 0
    sent_idx = 0
    para_idx = 0

    for match in _PARAGRAPH_SPLIT_RE.finditer(original_text):
        chunk = original_text[cursor : match.start()]
        if chunk.strip():
            leading_ws = len(chunk) - len(chunk.lstrip())
            trailing_ws = len(chunk) - len(chunk.rstrip())
            p_start = cursor + leading_ws
            p_end = match.start() - trailing_ws
            p_orig = original_text[p_start:p_end]
            p_norm = normalise_text(p_orig)
            p_sents = _split_sentences_with_offsets(p_orig, p_start, sent_idx)
            sent_idx += len(p_sents)
            all_sentences.extend(p_sents)
            paragraphs.append(
                ParagraphSegment(
                    index=para_idx,
                    original_text=p_orig,
                    normalised_text=p_norm,
                    start_offset=p_start,
                    end_offset=p_end,
                    word_count=len(tokenize_words(p_norm)),
                    fingerprint=compute_passage_fingerprint(p_norm),
                    sentences=p_sents,
                )
            )
            para_idx += 1
        cursor = match.end()

    # Final paragraph
    tail = original_text[cursor:]
    if tail.strip():
        leading_ws = len(tail) - len(tail.lstrip())
        trailing_ws = len(tail) - len(tail.rstrip())
        p_start = cursor + leading_ws
        p_end = len(original_text) - trailing_ws
        p_orig = original_text[p_start:p_end]
        p_norm = normalise_text(p_orig)
        p_sents = _split_sentences_with_offsets(p_orig, p_start, sent_idx)
        all_sentences.extend(p_sents)
        paragraphs.append(
            ParagraphSegment(
                index=para_idx,
                original_text=p_orig,
                normalised_text=p_norm,
                start_offset=p_start,
                end_offset=p_end,
                word_count=len(tokenize_words(p_norm)),
                fingerprint=compute_passage_fingerprint(p_norm),
                sentences=p_sents,
            )
        )

    return paragraphs, all_sentences


def _split_sentences_with_offsets(
    para_text: str, para_start_offset: int, starting_index: int
) -> list[SentenceSegment]:
    """Split a paragraph into SentenceSegments with exact offsets in original_text."""
    sentences: list[SentenceSegment] = []
    local_cursor = 0
    idx = starting_index

    for sep in _SENTENCE_END_RE.finditer(para_text):
        part = para_text[local_cursor : sep.start()]
        if part.strip():
            s_orig = part.strip()
            lead = len(part) - len(part.lstrip())
            s_start = para_start_offset + local_cursor + lead
            s_end = s_start + len(s_orig)
            s_norm = normalise_text(s_orig)
            sentences.append(
                SentenceSegment(
                    index=idx,
                    original_text=s_orig,
                    normalised_text=s_norm,
                    start_offset=s_start,
                    end_offset=s_end,
                    word_count=len(tokenize_words(s_norm)),
                    fingerprint=compute_passage_fingerprint(s_norm),
                    citation_markers=detect_citation_markers(s_orig),
                    is_quoted=_is_primarily_quoted(s_orig),
                )
            )
            idx += 1
        local_cursor = sep.end()

    tail = para_text[local_cursor:]
    if tail.strip():
        s_orig = tail.strip()
        lead = len(tail) - len(tail.lstrip())
        s_start = para_start_offset + local_cursor + lead
        s_end = s_start + len(s_orig)
        s_norm = normalise_text(s_orig)
        sentences.append(
            SentenceSegment(
                index=idx,
                original_text=s_orig,
                normalised_text=s_norm,
                start_offset=s_start,
                end_offset=s_end,
                word_count=len(tokenize_words(s_norm)),
                fingerprint=compute_passage_fingerprint(s_norm),
                citation_markers=detect_citation_markers(s_orig),
                is_quoted=_is_primarily_quoted(s_orig),
            )
        )

    return sentences
