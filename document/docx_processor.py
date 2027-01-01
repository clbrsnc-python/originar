"""DOCX document processor using python-docx."""

from dataclasses import dataclass, field
import io

from docx import Document as DocxDocument

from core.schemas import ExtractionQualityReport


@dataclass
class DocxExtractionResult:
    """Extracted text, headings, tables, metadata, and quality report from a DOCX file."""

    full_text: str
    paragraphs: list[str] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    tables: list[list[list[str]]] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
    quality_report: ExtractionQualityReport | None = None


def extract_docx_bytes(file_bytes: bytes) -> DocxExtractionResult:
    """Extract paragraphs, headings, tables, and core properties from DOCX bytes."""
    if not file_bytes or not file_bytes.startswith(b"PK"):
        raise ValueError("Invalid or corrupted DOCX archive.")

    try:
        doc = DocxDocument(io.BytesIO(file_bytes))
    except Exception as exc:
        raise ValueError(f"Unable to open DOCX document: {type(exc).__name__}") from exc

    paragraphs: list[str] = []
    headings: list[str] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        paragraphs.append(text)
        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading" in style_name or style_name == "title":
            headings.append(text)

    tables: list[list[list[str]]] = []
    table_lines: list[str] = []
    for table in doc.tables:
        rows_data: list[list[str]] = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows_data.append(cells)
            non_empty = [c for c in cells if c]
            if non_empty:
                table_lines.append(" | ".join(non_empty))
        if rows_data:
            tables.append(rows_data)

    props = doc.core_properties
    metadata: dict[str, str] = {}
    for attr in ("title", "author", "subject", "keywords"):
        val = getattr(props, attr, None)
        if val and str(val).strip():
            metadata[attr] = str(val).strip()

    combined_parts = list(paragraphs)
    if table_lines:
        combined_parts.append("\n".join(table_lines))

    full_text = "\n\n".join(combined_parts).strip()
    word_count = len(full_text.split()) if full_text else 0

    warnings: list[str] = []
    if word_count == 0:
        warnings.append("DOCX document contains no extractable text.")

    quality = ExtractionQualityReport(
        total_pages=1,
        successfully_processed_pages=1 if word_count > 0 else 0,
        failed_pages=0 if word_count > 0 else 1,
        ocr_processed_pages=0,
        extracted_word_count=word_count,
        warnings=warnings,
        is_partial=word_count == 0,
    )

    return DocxExtractionResult(
        full_text=full_text,
        paragraphs=paragraphs,
        headings=headings,
        tables=tables,
        metadata=metadata,
        quality_report=quality,
    )
