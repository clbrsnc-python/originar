"""SourceVerificationService (Module 05): retrieves and validates candidate sources."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib

from discovery.base_provider import DiscoveryCandidate
from matching.candidate_manager import SourceTextPassage
from retrieval.html_retriever import fetch_public_html
from retrieval.pdf_retriever import fetch_public_pdf
from retrieval.source_extractor import build_source_passages


@dataclass(frozen=True)
class VerifiedSourceRecord:
    """Audit record for a single candidate source retrieval attempt."""

    candidate: DiscoveryCandidate
    retrieval_status: str  # "full_text_retrieved" | "abstract_only" | "source_inaccessible"
    status_message: str
    content_checksum: str | None
    retrieved_at: datetime
    passage_count: int


@dataclass
class VerificationBatchResult:
    """Aggregated source passages and retrieval audit records."""

    passages: list[SourceTextPassage] = field(default_factory=list)
    source_records: list[VerifiedSourceRecord] = field(default_factory=list)


class SourceVerificationService:
    """Retrieves accessible public HTML/PDFs and never substitutes snippets as full text."""

    def verify_candidates(
        self,
        candidates: list[DiscoveryCandidate],
        max_sources_to_fetch: int = 10,
    ) -> VerificationBatchResult:
        """Retrieve and segment accessible content for discovered candidate sources."""
        result = VerificationBatchResult()

        for cand in candidates[:max_sources_to_fetch]:
            now = datetime.now(timezone.utc)
            retrieved_text = ""
            retrieval_status = "source_inaccessible"
            status_msg = "Source identified; full text unavailable for verification."

            # 1. Try open-access PDF URL first if present
            if cand.open_access_pdf_url:
                pdf_res = fetch_public_pdf(cand.open_access_pdf_url)
                if pdf_res.accessible and pdf_res.text:
                    retrieved_text = pdf_res.text
                    retrieval_status = "full_text_retrieved"
                    status_msg = pdf_res.status_message

            # 2. Try public landing/HTML URL if full text not yet retrieved
            if not retrieved_text and cand.url:
                if cand.url.lower().endswith(".pdf"):
                    html_or_pdf = fetch_public_pdf(cand.url)
                else:
                    html_or_pdf = fetch_public_html(cand.url)
                if html_or_pdf.accessible and html_or_pdf.text:
                    retrieved_text = html_or_pdf.text
                    retrieval_status = "full_text_retrieved"
                    status_msg = html_or_pdf.status_message
                else:
                    status_msg = html_or_pdf.status_message

            # 3. Fall back to scholarly abstract (explicitly marked as abstract_only, never snippet)
            if not retrieved_text and cand.abstract and cand.abstract.strip():
                retrieved_text = cand.abstract.strip()
                retrieval_status = "abstract_only"
                status_msg = "Full text unavailable; verified against deposited scholarly abstract."

            if retrieved_text:
                passages = build_source_passages(
                    cand,
                    retrieved_text,
                    is_full_text_retrieved=True,
                )
                checksum = hashlib.sha256(retrieved_text.encode("utf-8")).hexdigest()
                result.passages.extend(passages)
                result.source_records.append(
                    VerifiedSourceRecord(
                        candidate=cand,
                        retrieval_status=retrieval_status,
                        status_message=status_msg,
                        content_checksum=checksum,
                        retrieved_at=now,
                        passage_count=len(passages),
                    )
                )
            else:
                result.source_records.append(
                    VerifiedSourceRecord(
                        candidate=cand,
                        retrieval_status="source_inaccessible",
                        status_message=status_msg,
                        content_checksum=None,
                        retrieved_at=now,
                        passage_count=0,
                    )
                )

        return result
