"""Exclusion Engine (Module 09): computes excluded sentence indices and records reasons."""

from dataclasses import dataclass

from core.schemas import AnalysisConfig
from document.classifier import ClassifiedSection
from document.segmenter import SentenceSegment


@dataclass(frozen=True)
class AppliedExclusion:
    """Recorded exclusion span and reason for auditability."""

    exclusion_type: str
    start_offset: int
    end_offset: int
    reason: str


def compute_exclusions(
    sentences: list[SentenceSegment],
    sections: list[ClassifiedSection],
    config: AnalysisConfig,
) -> tuple[set[int], list[AppliedExclusion]]:
    """Return excluded sentence indices and structured exclusion records."""
    excluded_indices: set[int] = set()
    records: list[AppliedExclusion] = []

    excluded_section_types: set[str] = set()
    if config.exclude_bibliography:
        excluded_section_types.add("References")
    if config.exclude_acknowledgements:
        excluded_section_types.add("Acknowledgements")

    excluded_ranges: list[tuple[int, int]] = []
    for sec in sections:
        if sec.section_type in excluded_section_types:
            excluded_ranges.append((sec.start_offset, sec.end_offset))
            records.append(
                AppliedExclusion(
                    exclusion_type=sec.section_type.lower(),
                    start_offset=sec.start_offset,
                    end_offset=sec.end_offset,
                    reason=f"Section excluded by configuration: {sec.section_type}",
                )
            )

    for sent in sentences:
        in_excluded_section = any(
            start < sent.end_offset and sent.start_offset < end
            for start, end in excluded_ranges
        )
        if in_excluded_section:
            excluded_indices.add(sent.index)
            continue

        if config.exclude_quotations and sent.is_quoted:
            excluded_indices.add(sent.index)
            records.append(
                AppliedExclusion(
                    exclusion_type="quotation",
                    start_offset=sent.start_offset,
                    end_offset=sent.end_offset,
                    reason="Direct quotation excluded by configuration",
                )
            )

    return excluded_indices, records
