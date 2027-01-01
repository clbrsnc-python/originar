"""Public HTML source retriever with URL validation and SSRF protection."""

from dataclasses import dataclass
import ipaddress
import socket
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import httpx

from config import get_settings


@dataclass(frozen=True)
class RetrievedContent:
    """Raw text and metadata retrieved from an accessible URL."""

    url: str
    content_type: str
    text: str
    accessible: bool
    status_message: str


def is_safe_public_url(url: str) -> bool:
    """Validate URL scheme and reject loopback/private network targets."""
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False

    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1"):
        return False

    try:
        addr = ipaddress.ip_address(host)
        if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved:
            return False
    except ValueError:
        try:
            resolved = socket.gethostbyname(host)
            addr = ipaddress.ip_address(resolved)
            if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved:
                return False
        except Exception:
            # Allow DNS failure to be handled cleanly by HTTP client
            pass

    return True


def extract_clean_html_text(html_body: str) -> str:
    """Extract readable body paragraphs from HTML, stripping scripts and navigation."""
    soup = BeautifulSoup(html_body, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside"]):
        tag.decompose()

    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all(["p", "article", "section"])]
    cleaned = [p for p in paragraphs if len(p.split()) >= 5]
    if cleaned:
        return "\n\n".join(cleaned)
    return soup.get_text("\n", strip=True)


def fetch_public_html(url: str, timeout_seconds: float = 10.0) -> RetrievedContent:
    """Fetch public HTML content without bypassing paywalls, logins, or CAPTCHAs."""
    if not is_safe_public_url(url):
        return RetrievedContent(
            url=url,
            content_type="",
            text="",
            accessible=False,
            status_message="Invalid or non-public URL rejected.",
        )

    settings = get_settings()
    headers = {"User-Agent": f"Originar/{settings.app_version} (Academic Verification)"}

    try:
        with httpx.Client(timeout=timeout_seconds, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)

        if resp.status_code in (401, 403, 407, 451):
            return RetrievedContent(
                url=str(resp.url),
                content_type=resp.headers.get("content-type", ""),
                text="",
                accessible=False,
                status_message="Source identified; full text unavailable for verification (access restricted).",
            )
        if resp.status_code >= 400:
            return RetrievedContent(
                url=str(resp.url),
                content_type=resp.headers.get("content-type", ""),
                text="",
                accessible=False,
                status_message=f"Source identified; full text unavailable (HTTP {resp.status_code}).",
            )

        ctype = (resp.headers.get("content-type") or "").lower()
        if "html" not in ctype and "text/plain" not in ctype:
            return RetrievedContent(
                url=str(resp.url),
                content_type=ctype,
                text="",
                accessible=False,
                status_message=f"Non-HTML content type ({ctype or 'unknown'}).",
            )

        text = extract_clean_html_text(resp.text) if "html" in ctype else resp.text.strip()
        if not text:
            return RetrievedContent(
                url=str(resp.url),
                content_type=ctype,
                text="",
                accessible=False,
                status_message="Source identified; no readable body text extracted.",
            )

        return RetrievedContent(
            url=str(resp.url),
            content_type=ctype,
            text=text,
            accessible=True,
            status_message="Retrieved public HTML text.",
        )
    except Exception as exc:
        return RetrievedContent(
            url=url,
            content_type="",
            text="",
            accessible=False,
            status_message=f"Source identified; retrieval failed ({type(exc).__name__}).",
        )
