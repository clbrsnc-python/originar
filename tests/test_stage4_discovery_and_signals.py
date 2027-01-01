"""Stage 4 tests: reference synonyms, structural AI-style signals, and discovery providers."""

from core.schemas import AnalysisConfig
from discovery.base_provider import BaseDiscoveryProvider, DiscoveryCandidate
from discovery.crossref import CrossrefProvider
from discovery.discovery_manager import DiscoveryManager
from discovery.openalex import OpenAlexProvider, reconstruct_abstract
from discovery.query_builder import build_search_queries
from discovery.semantic_scholar import SemanticScholarProvider
from discovery.web_search import BraveSearchProvider
from document.classifier import classify_sections
from document.segmenter import segment_document
from evidence.structural_signals import analyze_structural_signals
from scoring.exclusions import compute_exclusions


def test_reference_synonyms_excluded():
    text = (
        "Introduction\n\n"
        "Urban waste management requires municipal coordination.\n\n"
        "List of Documents\n\n"
        "Smith, J. (2020). Urban Policy."
    )
    paras, sents = segment_document(text)
    secs = classify_sections(paras)
    assert any(s.section_type == "References" for s in secs)

    excluded_idx, _ = compute_exclusions(sents, secs, AnalysisConfig(exclude_bibliography=True))
    queries = build_search_queries(sents, excluded_idx, min_words=4)
    assert all("Smith" not in q for q in queries)


def test_structural_signals_detects_ai_style_tells():
    text = (
        "Scope and Approach\n\n"
        "Priority is given to work published from 2015 to 2026 in this review (Geyer et al., 2017). "
        "Suggested search terms include urban plastic waste governance. "
        "Taken together, this work suggests not only policy design matters, not only infrastructure matters, "
        "but also enforcement capacity (Behuria, 2020). Taken together, a reasonable reading is clear. "
        "A reasonable reading shows not only local rules matter."
    )
    paras, sents = segment_document(text)
    result = analyze_structural_signals(paras, sents)
    assert result.classification == "AI_STYLE_SIGNALS_DETECTED"
    categories = {o.category for o in result.observations}
    assert "Scope vs. Citation Gap" in categories
    assert "Prompt-Style Artifact" in categories


def test_provider_normalisation_and_graceful_failure():
    oa = OpenAlexProvider()
    assert reconstruct_abstract({"Urban": [0], "plastic": [1], "waste": [2]}) == "Urban plastic waste"
    oa_cands = oa.normalise_results(
        {
            "results": [
                {
                    "id": "https://openalex.org/W123",
                    "title": "Plastic Waste Governance",
                    "doi": "https://doi.org/10.1000/xyz",
                    "publication_year": 2021,
                    "primary_location": {"landing_page_url": "https://example.org/oa", "pdf_url": "https://example.org/oa.pdf"},
                    "abstract_inverted_index": {"Plastic": [0], "waste": [1]},
                }
            ]
        }
    )
    assert len(oa_cands) == 1
    assert oa_cands[0].doi == "10.1000/xyz"
    assert oa_cands[0].abstract == "Plastic waste"

    cr = CrossrefProvider()
    cr_cands = cr.normalise_results(
        {
            "message": {
                "items": [
                    {
                        "title": ["Municipal Waste Policy"],
                        "DOI": "10.1000/cr",
                        "issued": {"date-parts": [[2020]]},
                        "container-title": ["Waste Journal"],
                    }
                ]
            }
        }
    )
    assert len(cr_cands) == 1
    assert cr_cands[0].publisher == "Waste Journal"

    s2 = SemanticScholarProvider()
    s2_cands = s2.normalise_results(
        {
            "data": [
                {
                    "paperId": "abc",
                    "title": "Informal Recycling",
                    "year": 2019,
                    "externalIds": {"DOI": "10.1000/s2"},
                    "openAccessPdf": {"url": "https://example.org/s2.pdf"},
                }
            ]
        }
    )
    assert len(s2_cands) == 1
    assert s2_cands[0].open_access_pdf_url == "https://example.org/s2.pdf"

    # Unconfigured Brave search returns [] cleanly
    assert BraveSearchProvider().search("urban plastic waste") == []


class _FailingProvider(BaseDiscoveryProvider):
    provider_name = "failing_test"

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        raise RuntimeError("Simulated outage")

    def normalise_results(self, raw_payload):
        return []


class _WorkingProvider(BaseDiscoveryProvider):
    provider_name = "working_test"

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        self.status.requests_made += 1
        self.status.successes += 1
        return [DiscoveryCandidate(provider="working_test", title="Verified Paper", doi="10.1000/ok")]

    def normalise_results(self, raw_payload):
        return []


def test_discovery_manager_continues_on_provider_failure():
    mgr = DiscoveryManager(scholarly_providers=[_FailingProvider(), _WorkingProvider()])
    summary = mgr.discover(["urban plastic waste"], enable_scholarly=True, enable_web=False)
    assert len(summary.candidates) == 1
    assert summary.candidates[0].doi == "10.1000/ok"
    assert any("failing_test" in w for w in summary.warnings)
