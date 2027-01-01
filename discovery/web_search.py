"""Abstract WebSearchProvider interface with DuckDuckGo (zero-key) and Brave adapters."""

from abc import ABC
from typing import Any
from urllib.parse import urlparse

from config import get_settings
from discovery.base_provider import BaseDiscoveryProvider, DiscoveryCandidate


class WebSearchProvider(BaseDiscoveryProvider, ABC):
    """Replaceable public web search provider interface (Module 04-D)."""


class DuckDuckGoWebProvider(WebSearchProvider):
    """Zero-API-key public web discovery using duckduckgo-search."""

    provider_name = "duckduckgo_web"

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        cleaned = query.strip()
        if not cleaned:
            return []
        cached = self._get_cached(cleaned, limit)
        if cached is not None:
            return cached

        self.status.requests_made += 1
        try:
            from duckduckgo_search import DDGS

            with DDGS() as ddgs:
                raw_items = list(ddgs.text(cleaned, max_results=limit))

            results = self.normalise_results(raw_items)
            self.status.successes += 1
            self.status.available = True
            self.status.last_error = None
            self._set_cached(cleaned, limit, results)
            return results
        except Exception as exc:
            self.status.failures += 1
            self.status.available = False
            self.status.last_error = f"{type(exc).__name__}: {exc}"
            return []

    def normalise_results(self, raw_payload: Any) -> list[DiscoveryCandidate]:
        candidates: list[DiscoveryCandidate] = []
        for item in raw_payload or []:
            title = (item.get("title") or "").strip()
            url = item.get("href") or item.get("url")
            if not title or not url:
                continue
            candidates.append(
                DiscoveryCandidate(
                    provider=self.provider_name,
                    title=title,
                    url=url,
                    snippet=item.get("body") or item.get("snippet"),
                    domain=urlparse(url).netloc,
                )
            )
        return candidates


class BraveSearchProvider(WebSearchProvider):
    """Optional Brave Search API adapter (disabled when BRAVE_SEARCH_API_KEY is unset)."""

    provider_name = "brave_web"
    BASE_URL = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self, timeout_seconds: float = 10.0) -> None:
        super().__init__(timeout_seconds=timeout_seconds)
        self.status.configured = bool(get_settings().brave_search_api_key.strip())
        self.status.available = self.status.configured

    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        settings = get_settings()
        if not settings.brave_search_api_key.strip():
            self.status.configured = False
            self.status.available = False
            return []

        cleaned = query.strip()
        if not cleaned:
            return []
        cached = self._get_cached(cleaned, limit)
        if cached is not None:
            return cached

        payload = self._request_json(
            self.BASE_URL,
            params={"q": cleaned, "count": limit},
            headers={
                "Accept": "application/json",
                "X-Subscription-Token": settings.brave_search_api_key.strip(),
            },
        )
        if not payload:
            return []

        results = self.normalise_results(payload)
        self._set_cached(cleaned, limit, results)
        return results

    def normalise_results(self, raw_payload: Any) -> list[DiscoveryCandidate]:
        candidates: list[DiscoveryCandidate] = []
        web_items = (raw_payload.get("web") or {}).get("results", [])
        for item in web_items:
            title = (item.get("title") or "").strip()
            url = item.get("url")
            if not title or not url:
                continue
            candidates.append(
                DiscoveryCandidate(
                    provider=self.provider_name,
                    title=title,
                    url=url,
                    snippet=item.get("description"),
                    domain=urlparse(url).netloc,
                )
            )
        return candidates


def get_default_web_provider() -> WebSearchProvider:
    """Return BraveSearchProvider if configured, else zero-key DuckDuckGoWebProvider."""
    if get_settings().brave_search_api_key.strip():
        return BraveSearchProvider()
    return DuckDuckGoWebProvider()
