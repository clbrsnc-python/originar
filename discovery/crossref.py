"""Crossref REST API adapter (https://api.crossref.org/)."""

from typing import Any

from config import get_settings
from discovery.base_provider import BaseDiscoveryProvider, DiscoveryCandidate


class CrossrefProvider(BaseDiscoveryProvider):
    """Adapter for Crossref metadata search and DOI verification."""

    provider_name = "crossref"
    BASE_URL = "https://api.crossref.org/works"

    def _headers(self) -> dict[str, str]:
        settings = get_settings()
        contact = f"mailto:{settings.openalex_mailto}" if settings.openalex_mailto else "https://github.com/originar"
        return {"User-Agent": f"Originar/{settings.app_version} ({contact})"}

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        cleaned = query.strip()
        if not cleaned:
            return []
        cached = self._get_cached(cleaned, limit)
        if cached is not None:
            return cached

        payload = self._request_json(
            self.BASE_URL,
            params={"query": cleaned, "rows": limit},
            headers=self._headers(),
        )
        if not payload:
            return []

        results = self.normalise_results(payload)
        self._set_cached(cleaned, limit, results)
        return results

    def lookup_doi(self, doi: str) -> DiscoveryCandidate | None:
        """Verify whether a DOI resolves in Crossref metadata."""
        clean_doi = doi.strip().lstrip("https://doi.org/").lstrip("http://doi.org/")
        if not clean_doi:
            return None
        payload = self._request_json(
            f"{self.BASE_URL}/{clean_doi}",
            headers=self._headers(),
        )
        if not payload or "message" not in payload:
            return None
        items = self.normalise_results({"message": {"items": [payload["message"]]}})
        return items[0] if items else None

    def normalise_results(self, raw_payload: Any) -> list[DiscoveryCandidate]:
        candidates: list[DiscoveryCandidate] = []
        items = (raw_payload.get("message") or {}).get("items", [])
        for item in items:
            titles = item.get("title") or []
            title = titles[0].strip() if titles else ""
            if not title:
                continue
            doi = item.get("DOI")
            issued = (item.get("issued") or {}).get("date-parts") or [[]]
            pub_year = str(issued[0][0]) if issued and issued[0] else ""
            container = item.get("container-title") or []
            publisher = container[0] if container else item.get("publisher")

            candidates.append(
                DiscoveryCandidate(
                    provider=self.provider_name,
                    external_id=doi,
                    title=title,
                    url=item.get("URL") or (f"https://doi.org/{doi}" if doi else None),
                    doi=doi,
                    abstract=item.get("abstract"),
                    publisher=publisher,
                    publication_date=pub_year,
                )
            )
        return candidates
