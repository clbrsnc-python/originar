"""Stage 2 tests: extraction, quality reporting, normalisation, segmentation, and classification."""

import io

import fitz
import pytest
from docx import Document as DocxDocument

from document.classifier import classify_sections
from document.extractor import extract_from_bytes, extract_from_pasted_text
from document.normalizer import detect_citation_markers, detect_dois, normalise_text
from document.segmenter import segment_document


def test_pasted_text_and_empty_rejection():
    with pytest.raises(ValueError):
        extract_from_pasted_text("   ")

    doc = extract_from_pasted_text("First paragraph.\n\nSecond paragraph with text.")
    assert doc.word_count == 6
    assert doc.quality_report.is_partial is False
    assert len(doc.checksum) == 64


def test_pdf_extraction_and_partial_warning():
    pdf = fitz.open()
    page1 = pdf.new_page()
    page1.insert_text((72, 72), "Urban plastic waste management requires coordinated governance.")
    pdf.new_page()  # Blank/unreadable second page
    pdf_bytes = pdf.tobytes()
    pdf.close()

    extracted = extract_from_bytes("sample.pdf", pdf_bytes)
    assert extracted.quality_report.total_pages == 2
    assert extracted.quality_report.successfully_processed_pages == 1
    assert extracted.quality_report.failed_pages == 1
    assert extracted.quality_report.is_partial is True
    assert len(extracted.quality_report.warnings) == 1


def test_docx_extraction_headings_and_tables():
    d = DocxDocument()
    d.add_heading("Introduction", level=1)
    d.add_paragraph("Cities generate substantial packaging waste (Smith, 2020).")
    table = d.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "City"
    table.cell(0, 1).text = "Rate"
    table.cell(1, 0).text = "Sample"
    table.cell(1, 1).text = "42%"

    buf = io.BytesIO()
    d.save(buf)
    extracted = extract_from_bytes("paper.docx", buf.getvalue())
    assert "Introduction" in extracted.headings
    assert len(extracted.tables) == 1
    assert "packaging waste" in extracted.original_text


def test_normalisation_segmentation_offsets_and_classification():
    raw = (
        "Urban Waste Governance\n\n"
        "Abstract\nThis review examines urban plastic waste (Geyer et al., 2017).\n\n"
        "1. Introduction\nPlastic production has grown rapidly [1]. See 10.1126/sciadv.1700782.\n\n"
        "References\nGeyer, R. (2017). Production, use, and fate of all plastics ever made."
    )
    paragraphs, sentences = segment_document(raw)
    assert len(paragraphs) == 4
    for sent in sentences:
        assert raw[sent.start_offset : sent.end_offset] == sent.original_text

    assert detect_citation_markers(raw) == ["[1]", "(Geyer et al., 2017)"]
    assert detect_dois(raw) == ["10.1126/sciadv.1700782"]
    assert normalise_text("“Quoted”  text-\nbreak") == '"quoted" textbreak'

    sections = classify_sections(paragraphs)
    labels = [s.section_type for s in sections]
    assert "Abstract" in labels
    assert "Introduction" in labels
    assert "References" in labels
    ref_sec = next(s for s in sections if s.section_type == "References")
    intro_sec = next(s for s in sections if s.section_type == "Introduction")
    assert ref_sec.default_excluded is True
    assert intro_sec.default_excluded is False
