"""Text normalisation and citation-marker detection (Module 03)."""

import hashlib
import re
import unicodedata


_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HYPHEN_BREAK_RE = re.compile(r"(\w)-\s*\n\s*(\w)")
_MULTISPACE_RE = re.compile(r"\s+")

# Common academic citation markers: [1], (Smith, 2020), Smith (2020), Smith and Doe (2020), Smith, Doe, and Lee (2020)
_NUMERIC_CITATION_RE = re.compile(r"\[(?:\d+(?:\s*[-–,]\s*\d+)*)\]")
_AUTHOR_DATE_CITATION_RE = re.compile(
    r"(?:\([A-Z][A-Za-z\-']+(?:\s+(?:and|&)\s+[A-Z][A-Za-z\-']+|\s+et\s+al\.)?,\s*(?:19|20)\d{2}[a-z]?\)"
    r"|\b[A-Z][A-Za-z\-']+(?:,\s+[A-Z][A-Za-z\-']+)*(?:,?\s+(?:and|&)\s+[A-Z][A-Za-z\-']+|\s+et\s+al\.)?(?:'s|’s)?\s*\((?:19|20)\d{2}[a-z]?\))"
)
_DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")


def standardise_quotes(text: str) -> str:
    """Convert curly/smart quotation marks and dashes to standard ASCII equivalents."""
    replacements = {
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


def normalise_text(text: str, lowercase: bool = True) -> str:
    """Normalise text for deterministic matching without mutating the caller's original."""
    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = _CONTROL_CHARS_RE.sub("", cleaned)
    cleaned = standardise_quotes(cleaned)
    cleaned = _HYPHEN_BREAK_RE.sub(r"\1\2", cleaned)
    cleaned = _MULTISPACE_RE.sub(" ", cleaned).strip()
    return cleaned.lower() if lowercase else cleaned


def detect_citation_markers(text: str) -> list[str]:
    """Return all numeric and author-date citation markers found in text."""
    markers: list[str] = []
    markers.extend(_NUMERIC_CITATION_RE.findall(text))
    markers.extend(_AUTHOR_DATE_CITATION_RE.findall(text))
    return markers


def detect_dois(text: str) -> list[str]:
    """Extract candidate DOI strings from text (unverified until checked via Crossref/OpenAlex)."""
    return [m.rstrip(".,;)") for m in _DOI_RE.findall(text)]


def compute_passage_fingerprint(normalised_text: str) -> str:
    """Generate a deterministic SHA-256 fingerprint for a normalised passage."""
    return hashlib.sha256(normalised_text.encode("utf-8")).hexdigest()
