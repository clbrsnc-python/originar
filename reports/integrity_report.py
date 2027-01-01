"""Report C: Academic Integrity Review PDF (citations, claim alignment, and structural signals)."""

from datetime import datetime, timezone
import io

from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from config import get_settings
from reports.summary_report import REPORT_DISCLAIMER, _times_styles


def generate_integrity_pdf(analysis: dict, analysis_id: str = "LOCAL-PREVIEW") -> bytes:
    """Build Report C (Academic Integrity Review PDF)."""
    settings = get_settings()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=44, rightMargin=44, topMargin=42, bottomMargin=42)
    title_st, heading_st, body_st, italic_st = _times_styles()

    citation_res = analysis.get("citation_analysis")
    structural = analysis.get("structural_review")
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    story = [
        Paragraph(f"{settings.app_name} — Academic Integrity Review", title_st),
        Paragraph(
            f"Analysis ID: {analysis_id} | Document: {analysis['filename']} | "
            f"Checksum: {analysis['checksum'][:16]}... | Generated: {now_str}",
            italic_st,
        ),
        Spacer(1, 10),
        Paragraph("1. Citation & Reference-Claim Alignment", heading_st),
    ]

    if citation_res and citation_res.checked_claims:
        story.append(
            Paragraph(
                f"Parsed {citation_res.parsed_references_count} reference entry(ies); "
                f"evaluated {len(citation_res.checked_claims)} in-text cited claim(s).",
                body_st,
            )
        )
        story.append(Spacer(1, 6))
        for chk in citation_res.checked_claims:
            score_txt = f"{chk.overlap_score}%" if chk.overlap_score is not None else "N/A"
            story.append(
                Paragraph(
                    f"<b>{chk.citation_marker}</b> → <i>{chk.reference_title}</i> "
                    f"[{chk.alignment_status} | Overlap: {score_txt}]<br/>"
                    f"<b>Claim:</b> {chk.citing_sentence}<br/>"
                    f"<b>Note:</b> {chk.note}",
                    body_st,
                )
            )
            story.append(Spacer(1, 6))
    else:
        story.append(
            Paragraph(
                "No in-text cited claims could be matched to structured reference entries in this run.",
                body_st,
            )
        )

    story.append(Spacer(1, 8))
    story.append(Paragraph("2. Structural & AI-Style Observations (Non-Plagiarism)", heading_st))
    if structural:
        story.append(Paragraph(f"<b>Assessment:</b> {structural.label}", body_st))
        for obs in structural.observations:
            story.append(Paragraph(f"• <b>{obs.category} ({obs.severity}):</b> {obs.summary}", body_st))
        story.append(Paragraph(structural.disclaimer, italic_st))

    story.append(Spacer(1, 10))
    story.append(Paragraph("3. Disclaimer", heading_st))
    story.append(Paragraph(REPORT_DISCLAIMER, italic_st))

    doc.build(story)
    return buf.getvalue()
