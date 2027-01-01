"""Unified Document Intake orchestrator (PDF, DOCX, TXT, and pasted text)."""

from dataclasses import dataclass, field
import hashlib
from pathlib import Path

from config import get_settings
from core.schemas import ExtractionQualityReport
from document.docx_processor import extract_docx_bytes
from document.pdf_processor import extract_pdf_bytes


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@dataclass
class ExtractedDocument:
    """Immutable original document payload with metadata and extraction quality report."""

    filename: str
    mime_type: str
    file_size: int
    checksum: str
    original_text: str
    word_count: int
    char_count: int
    headings: list[str] = field(default_factory=list)
    tables: list[list[list[str]]] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
    quality_report: ExtractionQualityReport = field(
        default_factory=lambda: ExtractionQualityReport(
            total_pages=0,
            successfully_processed_pages=0,
            failed_pages=0,
            ocr_processed_pages=0,
            extracted_word_count=0,
        )
    )


def _detect_mime_from_bytes(extension: str, data: bytes) -> str:
    """Verify file magic bytes against declared extension."""
    if extension == ".pdf":
        if not data.lstrip().startswith(b"%PDF"):
            raise ValueError("File extension is .pdf, but content is not a valid PDF.")
        return "application/pdf"
    if extension == ".docx":
        if not data.startswith(b"PK"):
            raise ValueError("File extension is .docx, but content is not a valid DOCX archive.")
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if extension == ".txt":
        if b"\x00" in data[:4096]:
            raise ValueError("File extension is .txt, but content appears to be binary.")
        return "text/plain"
    raise ValueError(f"Unsupported file extension: {extension}")


def extract_from_bytes(filename: str, file_bytes: bytes) -> ExtractedDocument:
    """Validate and extract text, metadata, and quality diagnostics from uploaded bytes."""
    settings = get_settings()
    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise ValueError(
            f"File size ({len(file_bytes) / (1024 * 1024):.1f} MB) exceeds "
            f"configured limit of {settings.max_upload_mb} MB."
        )

    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. Allowed formats: PDF, DOCX, TXT."
        )

    mime_type = _detect_mime_from_bytes(ext, file_bytes)
    checksum = hashlib.sha256(file_bytes).hexdigest()

    headings: list[str] = []
    tables: list[list[list[str]]] = []
    metadata: dict[str, str] = {}

    if ext == ".pdf":
        res = extract_pdf_bytes(file_bytes)
        original_text = res.full_text
        metadata = res.metadata
        quality = res.quality_report
    elif ext == ".docx":
        res = extract_docx_bytes(file_bytes)
        original_text = res.full_text
        headings = res.headings
        tables = res.tables
        metadata = res.metadata
        quality = res.quality_report
    else:
        try:
            original_text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            original_text = file_bytes.decode("latin-1", errors="replace")
        original_text = original_text.strip()
        word_count_txt = len(original_text.split()) if original_text else 0
        warnings = ["Plain text file contains no readable words."] if word_count_txt == 0 else []
        quality = ExtractionQualityReport(
            total_pages=1,
            successfully_processed_pages=1 if word_count_txt > 0 else 0,
            failed_pages=0 if word_count_txt > 0 else 1,
            ocr_processed_pages=0,
            extracted_word_count=word_count_txt,
            warnings=warnings,
            is_partial=word_count_txt == 0,
        )

    if not original_text.strip():
        raise ValueError("No readable text could be extracted from this document.")

    word_count = len(original_text.split())
    if word_count > settings.max_document_words:
        quality.warnings.append(
            f"Document has {word_count:,} words, exceeding the {settings.max_document_words:,}-word limit."
        )

    return ExtractedDocument(
        filename=Path(filename).name,
        mime_type=mime_type,
        file_size=len(file_bytes),
        checksum=checksum,
        original_text=original_text,
        word_count=word_count,
        char_count=len(original_text),
        headings=headings,
        tables=tables,
        metadata=metadata,
        quality_report=quality,
    )


def extract_from_pasted_text(text: str) -> ExtractedDocument:
    """Validate and wrap pasted text as an ExtractedDocument."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Pasted text is empty.")

    raw_bytes = cleaned.encode("utf-8")
    return extract_from_bytes("pasted_document.txt", raw_bytes)
