"""Stage 5 tests: SSRF-safe URL checks, HTML cleaning, and SourceVerificationService."""

from discovery.base_provider import DiscoveryCandidate
from retrieval.html_retriever import extract_clean_html_text, is_safe_public_url
from retrieval.source_verifier import SourceVerificationService


def test_url_safety_blocks_private_and_non_http():
    assert is_safe_public_url("http://127.0.0.1:8501") is False
    assert is_safe_public_url("http://localhost/admin") is False
    assert is_safe_public_url("http://169.254.169.254/latest/meta-data/") is False
    assert is_safe_public_url("file:///etc/passwd") is False
    assert is_safe_public_url("https://api.openalex.org/works") is True


def test_html_cleaner_strips_scripts_and_nav():
    html_doc = (
        "<html><body>"
        "<nav>Home | About</nav>"
        "<script>alert('x')</script>"
        "<p>Urban plastic waste governance requires coordinated municipal enforcement across cities.</p>"
        "<footer>Copyright 2027</footer>"
        "</body></html>"
    )
    cleaned = extract_clean_html_text(html_doc)
    assert "Urban plastic waste governance" in cleaned
    assert "alert" not in cleaned
    assert "Home | About" not in cleaned


def test_source_verification_abstract_fallback_and_inaccessible():
    svc = SourceVerificationService()
    cands = [
        DiscoveryCandidate(
            provider="openalex",
            title="Paper With Deposited Abstract",
            url=None,
            doi="10.1000/abs",
            abstract="Cities generate substantial municipal solid waste across growing urban regions.",
        ),
        DiscoveryCandidate(
            provider="crossref",
            title="Inaccessible Paywalled Paper",
            url="http://127.0.0.1/blocked",  # rejected safely without network call
            doi="10.1000/closed",
            abstract=None,
        ),
    ]
    batch = svc.verify_candidates(cands)
    assert len(batch.source_records) == 2
    assert batch.source_records[0].retrieval_status == "abstract_only"
    assert batch.source_records[0].passage_count >= 1
    assert batch.source_records[1].retrieval_status == "source_inaccessible"
    assert batch.source_records[1].passage_count == 0
