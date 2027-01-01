"""Deterministic structural and stylistic signal analysis (non-plagiarism review)."""

from dataclasses import dataclass, field
import re
import statistics

from document.segmenter import ParagraphSegment, SentenceSegment


_YEAR_RANGE_RE = re.compile(r"\b(20[12]\d)\s*(?:to|[-–]|and)\s*(20[12]\d)\b", re.IGNORECASE)
_CITED_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_PROMPT_ARTIFACTS = (
    "suggested search terms",
    "as an ai",
    "here is a",
    "in this review, we have",
)
_FORMULAIC_PHRASES = (
    "taken together,",
    "a reasonable reading",
    "not only",
    "rather than competing",
    "on the other hand,",
    "in conclusion,",
)


@dataclass(frozen=True)
class StructuralObservation:
    """Single traceable structural or stylistic observation."""

    category: str
    severity: str  # "high" | "moderate" | "info"
    summary: str
    evidence_excerpt: str


@dataclass(frozen=True)
class StructuralReviewResult:
    """Outcome of deterministic AI-style & structural checks (never plagiarism proof)."""

    classification: str  # "AI_STYLE_SIGNALS_DETECTED" | "MODERATE_SIGNALS" | "NO_STRONG_SIGNALS"
    label: str
    observations: list[StructuralObservation] = field(default_factory=list)
    disclaimer: str = (
        "Structural and stylistic signals are indicative observations for human review—not "
        "definitive proof of AI authorship or plagiarism."
    )


def analyze_structural_signals(
    paragraphs: list[ParagraphSegment],
    sentences: list[SentenceSegment],
    excluded_sentence_indices: set[int] | None = None,
) -> StructuralReviewResult:
    """Inspect non-excluded body text for verifiable AI-synthesis & structural tells."""
    excluded = excluded_sentence_indices or set()
    body_sents = [s for s in sentences if s.index not in excluded]
    if not body_sents:
        return StructuralReviewResult(
            classification="NO_STRONG_SIGNALS",
            label="No Eligible Body Text to Inspect",
            observations=[],
        )

    body_text = " ".join(s.original_text for s in body_sents)
    body_lower = body_text.lower()
    observations: list[StructuralObservation] = []

    # 1. Claimed year range vs. newest cited year in body
    claimed_max_year: int | None = None
    claimed_excerpt = ""
    for m in _YEAR_RANGE_RE.finditer(body_text):
        y1, y2 = int(m.group(1)), int(m.group(2))
        if y2 >= y1 and (claimed_max_year is None or y2 > claimed_max_year):
            claimed_max_year = y2
            claimed_excerpt = m.group(0)

    cited_years = [
        int(y)
        for s in body_sents
        for marker in s.citation_markers
        for y in _CITED_YEAR_RE.findall(marker)
    ]
    if claimed_max_year and cited_years:
        max_cited = max(cited_years)
        if claimed_max_year - max_cited >= 3:
            observations.append(
                StructuralObservation(
                    category="Scope vs. Citation Gap",
                    severity="high",
                    summary=(
                        f"Text claims coverage through {claimed_max_year} ('{claimed_excerpt}'), "
                        f"but the newest in-text citation found is from {max_cited}."
                    ),
                    evidence_excerpt=claimed_excerpt,
                )
            )

    # 2. Prompt / assistant artifacts
    for phrase in _PROMPT_ARTIFACTS:
        if phrase in body_lower:
            observations.append(
                StructuralObservation(
                    category="Prompt-Style Artifact",
                    severity="high",
                    summary=f"Contains assistant-style phrasing ('{phrase}'), uncommon in peer-reviewed manuscripts.",
                    evidence_excerpt=phrase,
                )
            )

    # 3. Formulaic transition / contrast repetition
    formula_hits = [p for p in _FORMULAIC_PHRASES if body_lower.count(p) >= 2]
    if len(formula_hits) >= 2 or body_lower.count("not only") >= 3:
        observations.append(
            StructuralObservation(
                category="Formulaic Framing",
                severity="moderate",
                summary="Repeated balanced contrast and wrap-up transitions across sections.",
                evidence_excerpt=", ".join(formula_hits) if formula_hits else "not only",
            )
        )

    # 4. Paragraph-length uniformity across substantial body paragraphs
    body_para_lengths = [
        p.word_count
        for p in paragraphs
        if p.word_count >= 25
        and any(s.index not in excluded for s in p.sentences)
    ]
    if len(body_para_lengths) >= 6:
        mean_len = statistics.mean(body_para_lengths)
        stdev_len = statistics.pstdev(body_para_lengths)
        cv = stdev_len / mean_len if mean_len > 0 else 1.0
        if cv < 0.25:
            observations.append(
                StructuralObservation(
                    category="Uniform Paragraph Cadence",
                    severity="moderate",
                    summary=(
                        f"Body paragraphs are unusually uniform in length "
                        f"(mean {mean_len:.0f} words, CV={cv:.2f} across {len(body_para_lengths)} paragraphs)."
                    ),
                    evidence_excerpt=f"Paragraph lengths: {body_para_lengths[:6]}",
                )
            )

    # 5. Sentence-level burstiness (standard deviation of sentence word counts)
    sent_lengths = [s.word_count for s in body_sents if s.word_count >= 4]
    if len(sent_lengths) >= 8:
        s_mean = statistics.mean(sent_lengths)
        s_stdev = statistics.pstdev(sent_lengths)
        if s_mean >= 12.0 and s_stdev < 6.0:
            observations.append(
                StructuralObservation(
                    category="Low Sentence Burstiness",
                    severity="moderate",
                    summary=(
                        f"Body sentences show low length variation "
                        f"(StdDev = {s_stdev:.1f} words, mean = {s_mean:.1f} words across {len(sent_lengths)} sentences)."
                    ),
                    evidence_excerpt=f"Sentence lengths (sample): {sent_lengths[:8]}",
                )
            )

    # 6. Encoding / replacement glyph artifacts
    if "\ufffd" in body_text or "■" in body_text:
        observations.append(
            StructuralObservation(
                category="Encoding / Glyph Artifact",
                severity="info",
                summary="Contains replacement glyph characters (e.g. '■'), indicating font/encoding loss during PDF generation.",
                evidence_excerpt="■",
            )
        )

    high_count = sum(1 for o in observations if o.severity == "high")
    mod_count = sum(1 for o in observations if o.severity == "moderate")

    if high_count >= 1 and (high_count + mod_count) >= 2:
        return StructuralReviewResult(
            classification="AI_STYLE_SIGNALS_DETECTED",
            label="AI-Generated / AI-Assisted Style Signals Detected (Manual Review Recommended)",
            observations=observations,
        )
    if (high_count + mod_count) >= 1:
        return StructuralReviewResult(
            classification="MODERATE_SIGNALS",
            label="Moderate Structural / Stylistic Signals Observed",
            observations=observations,
        )
    return StructuralReviewResult(
        classification="NO_STRONG_SIGNALS",
        label="No Strong AI-Style Structural Signals Observed",
        observations=observations,
    )
