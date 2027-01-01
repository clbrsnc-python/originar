"""Report B: Detailed Similarity Report (PDF and HTML)."""

from datetime import datetime, timezone
import html
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import get_settings
from reports.summary_report import REPORT_DISCLAIMER, _times_styles


def generate_detailed_pdf(analysis: dict, analysis_id: str = "LOCAL-PREVIEW") -> bytes:
    """Build Report B (Detailed Similarity PDF) with source matches and exclusions."""
    settings = get_settings()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=44, rightMargin=44, topMargin=42, bottomMargin=42)
    title_st, heading_st, body_st, italic_st = _times_styles()

    gated_matches = analysis.get("gated_matches") or []
    exclusions = analysis.get("exclusions") or []
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    story = [
        Paragraph(f"{settings.app_name} — Detailed Similarity Report", title_st),
        Paragraph(
            f"Analysis ID: {analysis_id} | Document: {analysis['filename']} | "
            f"Checksum: {analysis['checksum'][:16]}... | Generated: {now_str}",
            italic_st,
        ),
        Spacer(1, 10),
        Paragraph("Source-Wise Verified & Candidate Findings", heading_st),
    ]

    if not gated_matches:
        story.append(Paragraph("No textual matches were identified in the accessible sources examined.", body_st))
    else:
        for gm in gated_matches:
            rec = gm.record
            src_passage = rec.source_passage or "(Source full text unavailable for verification)"
            story.append(
                Paragraph(
                    f"<b>{rec.match_id}</b> | Method: {rec.method.value} | Score: {rec.match_score}% | "
                    f"Status: {rec.evidence_status.value}<br/>"
                    f"<b>Source:</b> {rec.source.title} ({rec.source.provider})"
                    f"{' | DOI: ' + rec.source.doi if rec.source.doi else ''}"
                    f"{' | URL: ' + rec.source.url if rec.source.url else ''}<br/>"
                    f"<b>Submitted Passage:</b> {rec.document_passage}<br/>"
                    f"<b>Source Passage:</b> {src_passage}",
                    body_st,
                )
            )
            story.append(Spacer(1, 8))

    story.append(Paragraph("Applied Exclusions", heading_st))
    if not exclusions:
        story.append(Paragraph("No exclusions were applied.", body_st))
    else:
        tbl_data = [["Type", "Reason"]] + [[ex.exclusion_type, ex.reason] for ex in exclusions]
        tbl = Table(tbl_data, colWidths=[130, 360])
        tbl.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
                    ("FONTNAME", (0, 1), (-1, -1), "Times-Roman"),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#03595B")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D5E3E4")),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tbl)

    story.append(Spacer(1, 12))
    story.append(Paragraph("Disclaimer", heading_st))
    story.append(Paragraph(REPORT_DISCLAIMER, italic_st))

    doc.build(story)
    return buf.getvalue()


def generate_detailed_html(analysis: dict, analysis_id: str = "LOCAL-PREVIEW") -> str:
    """Build standalone HTML version of Report B using Times New Roman."""
    settings = get_settings()
    scores = analysis["scores"]
    gated_matches = analysis.get("gated_matches") or []
    matches_html = "".join(
        f"<div style='border:1px solid #D5E3E4;padding:12px;margin-bottom:10px;'>"
        f"<strong>{html.escape(gm.record.match_id)}</strong> ({gm.record.method.value}, {gm.record.match_score}%) — "
        f"<code>{gm.record.evidence_status.value}</code><br/>"
        f"<strong>Source:</strong> {html.escape(gm.record.source.title)}<br/>"
        f"<p><strong>Submitted:</strong> {html.escape(gm.record.document_passage)}</p>"
        f"<p><strong>Source Passage:</strong> {html.escape(gm.record.source_passage or 'Unavailable')}</p>"
        "</div>"
        for gm in gated_matches
    ) or "<p>No textual matches identified.</p>"

    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
        f"<title>{settings.app_name} Detailed Report — {html.escape(analysis['filename'])}</title>"
        "<style>body{font-family:'Times New Roman',Times,serif;max-width:960px;margin:32px auto;color:#1E2E42;line-height:1.5;}"
        "h1,h2{color:#0B2C52;}</style></head><body>"
        f"<h1>{settings.app_name} — Detailed Similarity Report</h1>"
        f"<p><strong>Analysis ID:</strong> {html.escape(analysis_id)} | <strong>Document:</strong> {html.escape(analysis['filename'])} | "
        f"<strong>Overall:</strong> {scores.overall_similarity}% | <strong>Adjusted:</strong> {scores.adjusted_similarity}%</p>"
        f"<h2>Matches</h2>{matches_html}"
        f"<h2>Disclaimer</h2><p><em>{html.escape(REPORT_DISCLAIMER)}</em></p>"
        "</body></html>"
    )
