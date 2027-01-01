"""Report A: Quick Summary PDF generator using ReportLab with Times fonts."""

from datetime import datetime, timezone
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import get_settings


REPORT_DISCLAIMER = (
    "This report identifies textual similarities within the accessible sources examined. "
    "Similarity is not equivalent to plagiarism. The findings do not establish intent or "
    "academic misconduct. Source coverage is incomplete, and final academic judgement "
    "requires human examination."
)


def _times_styles():
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "OrigTitle",
        parent=styles["Title"],
        fontName="Times-Bold",
        fontSize=18,
        textColor=colors.HexColor("#0B2C52"),
        spaceAfter=6,
    )
    heading = ParagraphStyle(
        "OrigHeading",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=13,
        textColor=colors.HexColor("#03595B"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "OrigBody",
        parent=styles["Normal"],
        fontName="Times-Roman",
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor("#1E2E42"),
    )
    italic = ParagraphStyle(
        "OrigItalic",
        parent=body,
        fontName="Times-Italic",
        fontSize=9.5,
        textColor=colors.HexColor("#556579"),
    )
    return title, heading, body, italic


def generate_summary_pdf(analysis: dict, analysis_id: str = "LOCAL-PREVIEW") -> bytes:
    """Build Report A (Quick Summary PDF) and return raw PDF bytes."""
    settings = get_settings()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=44, rightMargin=44, topMargin=42, bottomMargin=42)
    title_st, heading_st, body_st, italic_st = _times_styles()

    scores = analysis["scores"]
    qr = analysis["quality_report"]
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    story = [
        Paragraph(f"{settings.app_name} — Quick Similarity Summary", title_st),
        Paragraph(f"{settings.app_descriptor} | {settings.app_tagline}", italic_st),
        Spacer(1, 10),
        Paragraph("Document & Integrity Metadata", heading_st),
        Paragraph(
            f"<b>Analysis ID:</b> {analysis_id}<br/>"
            f"<b>Document:</b> {analysis['filename']} ({analysis['doc_type']})<br/>"
            f"<b>SHA-256 Checksum:</b> {analysis['checksum']}<br/>"
            f"<b>Extracted Words:</b> {analysis['word_count']:,}<br/>"
            f"<b>Pages Processed:</b> {qr.successfully_processed_pages} / {qr.total_pages}"
            f"{' (Partial analysis)' if qr.is_partial else ''}<br/>"
            f"<b>Generated At:</b> {now_str}<br/>"
            f"<b>Application / Methodology:</b> v{settings.app_version} / v{settings.methodology_version}",
            body_st,
        ),
        Spacer(1, 10),
        Paragraph("Similarity Metrics", heading_st),
    ]

    overall = f"{scores.overall_similarity}%" if scores.overall_similarity is not None else "Unavailable"
    adjusted = f"{scores.adjusted_similarity}%" if scores.adjusted_similarity is not None else "Unavailable"

    tbl = Table(
        [
            ["Metric", "Value"],
            ["Overall Similarity", overall],
            ["Adjusted Similarity (Post-Exclusions)", adjusted],
            ["Verified Textual Matches", str(scores.verified_match_count)],
            ["Potential Semantic Signals (Separate)", str(scores.potential_semantic_count)],
            ["Inaccessible Sources", str(scores.inaccessible_count)],
        ],
        colWidths=[270, 220],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Times-Roman"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#03595B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D5E3E4")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 12))

    if qr.warnings:
        story.append(Paragraph("Extraction Warnings", heading_st))
        for w in qr.warnings:
            story.append(Paragraph(f"• {w}", body_st))
        story.append(Spacer(1, 8))

    story.append(Paragraph("Important Limitations & Disclaimer", heading_st))
    story.append(Paragraph(REPORT_DISCLAIMER, italic_st))

    doc.build(story)
    return buf.getvalue()
