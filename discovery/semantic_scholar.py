"""Semantic Scholar Graph API adapter."""

from typing import Any

from config import get_settings
from discovery.base_provider import BaseDiscoveryProvider, DiscoveryCandidate


class SemanticScholarProvider(BaseDiscoveryProvider):
    """Adapter for Semantic Scholar paper search."""

    provider_name = "semantic_scholar"
    BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        cleaned = query.strip()
        if not cleaned:
            return []
        cached = self._get_cached(cleaned, limit)
        if cached is not None:
            return cached

        settings = get_settings()
        headers: dict[str, str] = {}
        if settings.semantic_scholar_api_key:
            headers["x-api-key"] = settings.semantic_scholar_api_key

        params = {
            "query": cleaned,
            "limit": limit,
            "fields": "title,url,abstract,year,venue,externalIds,openAccessPdf",
        }
        payload = self._request_json(self.BASE_URL, params=params, headers=headers)
        if not payload:
            return []

        results = self.normalise_results(payload)
        self._set_cached(cleaned, limit, results)
        return results

    def normalise_results(self, raw_payload: Any) -> list[DiscoveryCandidate]:
        candidates: list[DiscoveryCandidate] = []
        for item in raw_payload.get("data", []):
            title = (item.get("title") or "").strip()
            if not title:
                continue
            ext_ids = item.get("externalIds") or {}
            oa_pdf = item.get("openAccessPdf") or {}
            candidates.append(
                DiscoveryCandidate(
                    provider=self.provider_name,
                    external_id=item.get("paperId"),
                    title=title,
                    url=item.get("url"),
                    doi=ext_ids.get("DOI"),
                    abstract=item.get("abstract"),
                    open_access_pdf_url=oa_pdf.get("url"),
                    publisher=item.get("venue"),
                    publication_date=str(item.get("year") or ""),
                )
            )
        return candidates
