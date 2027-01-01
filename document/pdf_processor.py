"""PDF document processor using PyMuPDF with explicit page-level quality tracking."""

from dataclasses import dataclass, field

import fitz  # PyMuPDF

from core.schemas import ExtractionQualityReport
from document.ocr_processor import ocr_image_bytes


@dataclass
class PdfPageData:
    """Extracted content and diagnostics for a single PDF page."""

    page_number: int
    text: str
    used_ocr: bool = False
    is_image_only: bool = False
    failed: bool = False
    warning: str | None = None


@dataclass
class PdfExtractionResult:
    """Full PDF extraction payload including metadata and quality report."""

    full_text: str
    pages: list[PdfPageData] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
    quality_report: ExtractionQualityReport | None = None


def extract_pdf_bytes(file_bytes: bytes) -> PdfExtractionResult:
    """Extract text, page boundaries, metadata, and quality diagnostics from PDF bytes."""
    if not file_bytes or not file_bytes.lstrip().startswith(b"%PDF"):
        raise ValueError("Invalid or corrupted PDF file header.")

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Unable to open PDF document: {type(exc).__name__}") from exc

    if doc.page_count == 0:
        doc.close()
        raise ValueError("The uploaded PDF contains zero pages.")

    raw_meta = doc.metadata or {}
    metadata = {
        k: str(v).strip()
        for k, v in raw_meta.items()
        if v is not None and str(v).strip()
    }

    pages: list[PdfPageData] = []
    warnings: list[str] = []
    successful_pages = 0
    failed_pages = 0
    ocr_pages = 0
    text_parts: list[str] = []

    try:
        for idx in range(doc.page_count):
            page_num = idx + 1
            try:
                page = doc.load_page(idx)
                page_text = page.get_text("text").strip()
                has_images = len(page.get_images(full=False)) > 0

                if page_text:
                    pages.append(PdfPageData(page_number=page_num, text=page_text))
                    text_parts.append(page_text)
                    successful_pages += 1
                    continue

                if has_images:
                    pix = page.get_pixmap(dpi=200)
                    ocr_res = ocr_image_bytes(pix.tobytes("png"))
                    if ocr_res.succeeded:
                        pages.append(
                            PdfPageData(
                                page_number=page_num,
                                text=ocr_res.text,
                                used_ocr=True,
                                is_image_only=True,
                            )
                        )
                        text_parts.append(ocr_res.text)
                        successful_pages += 1
                        ocr_pages += 1
                    else:
                        warn = f"Page {page_num} (image-only): {ocr_res.warning}"
                        warnings.append(warn)
                        pages.append(
                            PdfPageData(
                                page_number=page_num,
                                text="",
                                is_image_only=True,
                                failed=True,
                                warning=warn,
                            )
                        )
                        failed_pages += 1
                else:
                    warn = f"Page {page_num}: No extractable text found (blank or vector-only page)."
                    warnings.append(warn)
                    pages.append(
                        PdfPageData(
                            page_number=page_num,
                            text="",
                            failed=True,
                            warning=warn,
                        )
                    )
                    failed_pages += 1
            except Exception as exc:
                warn = f"Page {page_num}: Extraction error ({type(exc).__name__})."
                warnings.append(warn)
                pages.append(
                    PdfPageData(
                        page_number=page_num,
                        text="",
                        failed=True,
                        warning=warn,
                    )
                )
                failed_pages += 1
    finally:
        total_pages = doc.page_count
        doc.close()

    full_text = "\n\n".join(text_parts).strip()
    word_count = len(full_text.split()) if full_text else 0

    quality = ExtractionQualityReport(
        total_pages=total_pages,
        successfully_processed_pages=successful_pages,
        failed_pages=failed_pages,
        ocr_processed_pages=ocr_pages,
        extracted_word_count=word_count,
        warnings=warnings,
        is_partial=failed_pages > 0,
    )

    return PdfExtractionResult(
        full_text=full_text,
        pages=pages,
        metadata=metadata,
        quality_report=quality,
    )
