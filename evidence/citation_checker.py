"""Citation and Reference Analysis (Module 08): verifies DOIs, parses bibliography, and checks cited-claim alignment."""

from dataclasses import dataclass, field
import re

from rapidfuzz import fuzz

from discovery.base_provider import DiscoveryCandidate
from discovery.crossref import CrossrefProvider
from discovery.openalex import OpenAlexProvider
from document.classifier import ClassifiedSection
from document.normalizer import detect_dois, normalise_text
from document.segmenter import ParagraphSegment, SentenceSegment, tokenize_words
from retrieval.source_verifier import SourceVerificationService


_REF_YEAR_RE = re.compile(r"\((19|20)\d{2}[a-z]?\)")
_STOPWORDS = {
    "the", "and", "for", "that", "with", "from", "this", "are", "was", "were",
    "have", "has", "had", "not", "but", "they", "their", "which", "more", "than",
    "into", "also", "such", "when", "where", "these", "those", "been", "being",
    "about", "between", "through", "across", "within", "using", "based",
}


@dataclass(frozen=True)
class ParsedReferenceEntry:
    """Single bibliography entry extracted from the References section."""

    raw_text: str
    first_author_surname: str | None
    year: str | None
    title_query: str
    doi: str | None


@dataclass(frozen=True)
class CitationClaimCheck:
    """Alignment check between an in-text citing sentence and its cited reference."""

    citing_sentence: str
    citation_marker: str
    reference_title: str
    reference_url: str | None
    reference_doi: str | None
    doi_verified: bool
    alignment_status: str  # "ALIGNED_WITH_SOURCE" | "WEAK_ALIGNMENT_REVIEW" | "SOURCE_INACCESSIBLE"
    overlap_score: float | None
    note: str


@dataclass
class CitationAnalysisResult:
    """Full citation and reference consistency summary."""

    parsed_references_count: int
    checked_claims: list[CitationClaimCheck] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_reference_entries(
    paragraphs: list[ParagraphSegment],
    sections: list[ClassifiedSection],
    max_entries: int = 15,
) -> list[ParsedReferenceEntry]:
    """Extract individual reference entries from classified References sections."""
    ref_ranges = [
        (s.start_offset, s.end_offset) for s in sections if s.section_type == "References"
    ]
    if not ref_ranges:
        return []

    raw_lines: list[str] = []
    for p in paragraphs:
        for start, end in ref_ranges:
            if p.end_offset > start and p.start_offset < end:
                rel_start = max(0, start - p.start_offset)
                rel_end = min(len(p.original_text), end - p.start_offset)
                for line in p.original_text[rel_start:rel_end].splitlines():
                    line = line.strip()
                    if line and line.lower() not in (
                        "references",
                        "bibliography",
                        "works cited",
                        "list of documents",
                    ):
                        raw_lines.append(line)
                break

    # Merge wrapped bibliography lines into entries
    entries_text: list[str] = []
    for line in raw_lines:
        is_new_entry = bool(
            re.match(r"^(?:\[\d+\]|\d+\.\s|[A-Z][A-Za-z\-']+,)", line)
        )
        if is_new_entry or not entries_text:
            entries_text.append(line)
        else:
            entries_text[-1] = f"{entries_text[-1]} {line}"

    parsed: list[ParsedReferenceEntry] = []
    for entry in entries_text[:max_entries]:
        if len(entry.split()) < 4:
            continue
        year_m = _REF_YEAR_RE.search(entry)
        year = year_m.group(0).strip("()") if year_m else None

        surname_m = re.match(r"^(?:\[\d+\]\s*|\d+\.\s*)?([A-Z][A-Za-z\-']+)", entry)
        surname = surname_m.group(1) if surname_m else None

        dois = detect_dois(entry)
        doi = dois[0] if dois else None

        # Extract likely title portion after "(Year)."
        title_query = entry
        if year_m:
            after_year = entry[year_m.end() :].lstrip(" .:")
            first_clause = after_year.split(".")[0].strip()
            if len(first_clause.split()) >= 3:
                title_query = first_clause

        parsed.append(
            ParsedReferenceEntry(
                raw_text=entry,
                first_author_surname=surname,
                year=year,
                title_query=title_query[:180],
                doi=doi,
            )
        )
    return parsed


def _keyword_overlap_score(claim_text: str, source_text: str) -> float:
    """Compute root-prefix keyword overlap + token_set_ratio blend (0-100)."""
    claim_roots = {
        t[:5] for t in tokenize_words(normalise_text(claim_text))
        if len(t) > 3 and t not in _STOPWORDS
    }
    source_roots = {
        t[:5] for t in tokenize_words(normalise_text(source_text))
        if len(t) > 3 and t not in _STOPWORDS
    }
    if not claim_roots or not source_roots:
        return 0.0
    kw_overlap = 100.0 * len(claim_roots & source_roots) / len(claim_roots)
    token_set = float(fuzz.token_set_ratio(normalise_text(claim_text), normalise_text(source_text)))
    return round(0.55 * kw_overlap + 0.45 * token_set, 2)


def verify_cited_claims(
    sentences: list[SentenceSegment],
    paragraphs: list[ParagraphSegment],
    sections: list[ClassifiedSection],
    max_refs_to_check: int = 8,
    offline_candidates: dict[str, tuple[DiscoveryCandidate, str]] | None = None,
) -> CitationAnalysisResult:
    """Check whether in-text cited claims align with accessible reference abstracts/full text."""
    entries = parse_reference_entries(paragraphs, sections, max_entries=max_refs_to_check)
    if not entries:
        return CitationAnalysisResult(
            parsed_references_count=0,
            checked_claims=[],
            warnings=["No structured bibliography entries detected for reference-claim verification."],
        )

    openalex = OpenAlexProvider()
    crossref = CrossrefProvider()
    verifier = SourceVerificationService()

    # Map (surname_lower, year) -> DiscoveryCandidate + retrieved text
    resolved_refs: list[tuple[ParsedReferenceEntry, DiscoveryCandidate | None, str, bool]] = []
    for entry in entries:
        key = f"{(entry.first_author_surname or '').lower()}_{entry.year or ''}"
        if offline_candidates and key in offline_candidates:
            cand, text = offline_candidates[key]
            resolved_refs.append((entry, cand, text, bool(cand.doi)))
            continue

        cand: DiscoveryCandidate | None = None
        doi_verified = False
        if entry.doi:
            cand = crossref.lookup_doi(entry.doi)
            doi_verified = cand is not None
        if cand is None and entry.title_query:
            oa_hits = openalex.search(entry.title_query, limit=1)
            if oa_hits:
                cand = oa_hits[0]
                doi_verified = bool(cand.doi)

        retrieved_text = ""
        if cand is not None:
            batch = verifier.verify_candidates([cand], max_sources_to_fetch=1)
            if batch.passages:
                retrieved_text = " ".join(p.passage_text for p in batch.passages)
            elif cand.abstract:
                retrieved_text = cand.abstract

        resolved_refs.append((entry, cand, retrieved_text, doi_verified))

    checks: list[CitationClaimCheck] = []
    for sent in sentences:
        if not sent.citation_markers:
            continue
        for marker in sent.citation_markers:
            matched_ref = None
            for entry, cand, r_text, doi_ok in resolved_refs:
                if entry.first_author_surname and entry.year:
                    if (
                        entry.first_author_surname.lower() in marker.lower()
                        and entry.year in marker
                    ):
                        matched_ref = (entry, cand, r_text, doi_ok)
                        break

            if matched_ref is None:
                continue

            entry, cand, r_text, doi_ok = matched_ref
            ref_title = cand.title if cand else entry.title_query
            ref_url = cand.url if cand else None
            ref_doi = cand.doi if cand else entry.doi

            if not r_text:
                checks.append(
                    CitationClaimCheck(
                        citing_sentence=sent.original_text,
                        citation_marker=marker,
                        reference_title=ref_title,
                        reference_url=ref_url,
                        reference_doi=ref_doi,
                        doi_verified=doi_ok,
                        alignment_status="SOURCE_INACCESSIBLE",
                        overlap_score=None,
                        note="Reference identified, but abstract/full text was unavailable to verify claim alignment.",
                    )
                )
            else:
                score = _keyword_overlap_score(sent.original_text, r_text)
                if score >= 38.0:
                    status = "ALIGNED_WITH_SOURCE"
                    note = "Key concepts in the citing sentence align with accessible reference text."
                else:
                    status = "WEAK_ALIGNMENT_REVIEW"
                    note = "Low lexical/concept overlap with accessible reference text; manual verification recommended."
                checks.append(
                    CitationClaimCheck(
                        citing_sentence=sent.original_text,
                        citation_marker=marker,
                        reference_title=ref_title,
                        reference_url=ref_url,
                        reference_doi=ref_doi,
                        doi_verified=doi_ok,
                        alignment_status=status,
                        overlap_score=score,
                        note=note,
                    )
                )

    return CitationAnalysisResult(
        parsed_references_count=len(entries),
        checked_claims=checks,
        warnings=[],
    )
