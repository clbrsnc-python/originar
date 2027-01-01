"""OpenAlex scholarly discovery adapter (https://api.openalex.org/)."""

from typing import Any

from config import get_settings
from discovery.base_provider import BaseDiscoveryProvider, DiscoveryCandidate


def reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str | None:
    """Reconstruct plain-text abstract from OpenAlex inverted index format."""
    if not inverted_index:
        return None
    positions: dict[int, str] = {}
    for word, idxs in inverted_index.items():
        for pos in idxs:
            positions[pos] = word
    if not positions:
        return None
    return " ".join(positions[i] for i in sorted(positions.keys()))


class OpenAlexProvider(BaseDiscoveryProvider):
    """Adapter for OpenAlex works search."""

    provider_name = "openalex"
    BASE_URL = "https://api.openalex.org/works"

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        cleaned = query.strip()
        if not cleaned:
            return []
        cached = self._get_cached(cleaned, limit)
        if cached is not None:
            return cached

        settings = get_settings()
        params: dict[str, Any] = {
            "search": cleaned,
            "per-page": limit,
        }
        if settings.openalex_api_key:
            params["api_key"] = settings.openalex_api_key
        if settings.openalex_mailto:
            params["mailto"] = settings.openalex_mailto

        payload = self._request_json(self.BASE_URL, params=params)
        if not payload:
            return []

        results = self.normalise_results(payload)
        self._set_cached(cleaned, limit, results)
        return results

    def normalise_results(self, raw_payload: Any) -> list[DiscoveryCandidate]:
        candidates: list[DiscoveryCandidate] = []
        for item in raw_payload.get("results", []):
            title = (item.get("title") or "").strip()
            if not title:
                continue
            primary_loc = item.get("primary_location") or {}
            source_obj = primary_loc.get("source") or {}
            oa_obj = item.get("open_access") or {}
            doi_raw = item.get("doi")
            doi = doi_raw.replace("https://doi.org/", "") if isinstance(doi_raw, str) else None

            candidates.append(
                DiscoveryCandidate(
                    provider=self.provider_name,
                    external_id=item.get("id"),
                    title=title,
                    url=primary_loc.get("landing_page_url") or item.get("id"),
                    doi=doi,
                    abstract=reconstruct_abstract(item.get("abstract_inverted_index")),
                    open_access_pdf_url=primary_loc.get("pdf_url") or oa_obj.get("oa_url"),
                    publisher=source_obj.get("display_name"),
                    publication_date=str(item.get("publication_year") or ""),
                )
            )
        return candidates
