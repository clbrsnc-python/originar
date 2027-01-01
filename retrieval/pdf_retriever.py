"""Public open-access PDF source retriever."""

import httpx

from config import get_settings
from document.pdf_processor import extract_pdf_bytes
from retrieval.html_retriever import RetrievedContent, is_safe_public_url


MAX_SOURCE_PDF_BYTES = 15 * 1024 * 1024


def fetch_public_pdf(url: str, timeout_seconds: float = 15.0) -> RetrievedContent:
    """Download and extract text from a publicly accessible PDF URL."""
    if not is_safe_public_url(url):
        return RetrievedContent(
            url=url,
            content_type="",
            text="",
            accessible=False,
            status_message="Invalid or non-public PDF URL rejected.",
        )

    settings = get_settings()
    headers = {"User-Agent": f"Originar/{settings.app_version} (Academic Verification)"}

    try:
        with httpx.Client(timeout=timeout_seconds, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)

        if resp.status_code >= 400:
            return RetrievedContent(
                url=str(resp.url),
                content_type=resp.headers.get("content-type", ""),
                text="",
                accessible=False,
                status_message=f"Source identified; PDF unavailable (HTTP {resp.status_code}).",
            )

        if len(resp.content) > MAX_SOURCE_PDF_BYTES:
            return RetrievedContent(
                url=str(resp.url),
                content_type="application/pdf",
                text="",
                accessible=False,
                status_message="Source PDF exceeds 15 MB retrieval cap.",
            )

        if not resp.content.lstrip().startswith(b"%PDF"):
            return RetrievedContent(
                url=str(resp.url),
                content_type=resp.headers.get("content-type", ""),
                text="",
                accessible=False,
                status_message="URL did not return a valid PDF document.",
            )

        extracted = extract_pdf_bytes(resp.content)
        if not extracted.full_text.strip():
            return RetrievedContent(
                url=str(resp.url),
                content_type="application/pdf",
                text="",
                accessible=False,
                status_message="Source PDF contained no extractable text.",
            )

        return RetrievedContent(
            url=str(resp.url),
            content_type="application/pdf",
            text=extracted.full_text,
            accessible=True,
            status_message="Retrieved public open-access PDF text.",
        )
    except Exception as exc:
        return RetrievedContent(
            url=url,
            content_type="",
            text="",
            accessible=False,
            status_message=f"Source identified; PDF retrieval failed ({type(exc).__name__}).",
        )
