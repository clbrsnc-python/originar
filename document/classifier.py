"""Rule-based academic document section classifier (Module 02)."""

from dataclasses import dataclass
import re

from document.segmenter import ParagraphSegment


_SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Abstract", re.compile(r"^(?:\d+\.?\s*)?abstract\b", re.IGNORECASE)),
    ("Keywords", re.compile(r"^(?:keywords|index terms)\s*[:\-]?", re.IGNORECASE)),
    ("Introduction", re.compile(r"^(?:\d+\.?\s*)?introduction\b", re.IGNORECASE)),
    (
        "Literature Review",
        re.compile(r"^(?:\d+\.?\s*)?(?:literature review|related work|background)\b", re.IGNORECASE),
    ),
    (
        "Methodology",
        re.compile(
            r"^(?:\d+\.?\s*)?(?:methodology|methods|materials and methods|research design)\b",
            re.IGNORECASE,
        ),
    ),
    ("Results", re.compile(r"^(?:\d+\.?\s*)?(?:results|findings)\b", re.IGNORECASE)),
    ("Discussion", re.compile(r"^(?:\d+\.?\s*)?discussion\b", re.IGNORECASE)),
    (
        "Conclusion",
        re.compile(r"^(?:\d+\.?\s*)?(?:conclusion|conclusions|summary)\b", re.IGNORECASE),
    ),
    (
        "References",
        re.compile(
            r"^(?:\d+\.?\s*)?(?:references|reference\s+list|bibliography|works\s+cited|"
            r"literature\s+cited|cited\s+literature|list\s+of\s+documents|"
            r"list\s+of\s+references|sources|further\s+reading)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Acknowledgements",
        re.compile(r"^(?:\d+\.?\s*)?acknowledg(?:e)?ments?\b", re.IGNORECASE),
    ),
    ("Appendices", re.compile(r"^(?:appendix|appendices)\b", re.IGNORECASE)),
    ("Tables and Captions", re.compile(r"^(?:table|figure|fig\.)\s+\d+[:.]", re.IGNORECASE)),
]

DEFAULT_EXCLUDED_SECTIONS = {"References", "Acknowledgements"}


@dataclass
class ClassifiedSection:
    """Section assignment for a span of paragraphs."""

    section_type: str
    start_offset: int
    end_offset: int
    paragraph_indices: list[int]
    default_excluded: bool


def _match_heading_line(line: str) -> str | None:
    """Return section label if a short standalone line matches a known academic heading."""
    stripped = line.strip()
    if not stripped or len(stripped.split()) > 10:
        return None
    for label, pattern in _SECTION_PATTERNS:
        if pattern.match(stripped):
            return label
    return None


def classify_sections(paragraphs: list[ParagraphSegment]) -> list[ClassifiedSection]:
    """Assign rule-based academic section labels, handling multi-line PDF page blocks."""
    if not paragraphs:
        return []

    sections: list[ClassifiedSection] = []
    current_label = "Title" if paragraphs[0].word_count <= 25 else "Body"
    current_indices: list[int] = []
    current_start = paragraphs[0].start_offset
    current_end = paragraphs[0].end_offset

    for idx, para in enumerate(paragraphs):
        lines = para.original_text.splitlines()
        detected_label: str | None = None
        heading_char_offset: int | None = None

        running_offset = para.start_offset
        for line in lines:
            matched = _match_heading_line(line)
            if matched:
                detected_label = matched
                heading_char_offset = running_offset
                break
            running_offset += len(line) + 1

        if detected_label and detected_label != current_label:
            if heading_char_offset is not None and heading_char_offset > para.start_offset:
                # Split inside the PDF page block right before the detected heading line
                if current_indices or para.start_offset > current_start:
                    sections.append(
                        ClassifiedSection(
                            section_type=current_label,
                            start_offset=current_start,
                            end_offset=heading_char_offset,
                            paragraph_indices=current_indices,
                            default_excluded=current_label in DEFAULT_EXCLUDED_SECTIONS,
                        )
                    )
                current_label = detected_label
                current_indices = [para.index]
                current_start = heading_char_offset
                current_end = para.end_offset
                continue

            if current_indices:
                sections.append(
                    ClassifiedSection(
                        section_type=current_label,
                        start_offset=current_start,
                        end_offset=current_end,
                        paragraph_indices=current_indices,
                        default_excluded=current_label in DEFAULT_EXCLUDED_SECTIONS,
                    )
                )
            current_label = detected_label
            current_indices = [para.index]
            current_start = para.start_offset
            current_end = para.end_offset
        else:
            if detected_label and not current_indices:
                current_label = detected_label
            current_indices.append(para.index)
            current_end = para.end_offset

        if idx == 0 and current_label == "Title" and len(paragraphs) > 1:
            next_line = paragraphs[1].original_text.splitlines()[0].strip()
            if not _match_heading_line(next_line):
                sections.append(
                    ClassifiedSection(
                        section_type="Title",
                        start_offset=current_start,
                        end_offset=current_end,
                        paragraph_indices=current_indices,
                        default_excluded=False,
                    )
                )
                current_label = "Body"
                current_indices = []
                current_start = paragraphs[1].start_offset
                current_end = paragraphs[1].end_offset

    if current_indices:
        sections.append(
            ClassifiedSection(
                section_type=current_label,
                start_offset=current_start,
                end_offset=current_end,
                paragraph_indices=current_indices,
                default_excluded=current_label in DEFAULT_EXCLUDED_SECTIONS,
            )
        )

    return sections
