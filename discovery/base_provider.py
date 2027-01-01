"""Base discovery provider interface with retry, backoff, 429 handling, and TTL caching."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import time
from typing import Any

import httpx


@dataclass(frozen=True)
class DiscoveryCandidate:
    """Normalised scholarly or web candidate source returned by a discovery provider."""

    provider: str
    title: str
    external_id: str | None = None
    url: str | None = None
    doi: str | None = None
    abstract: str | None = None
    open_access_pdf_url: str | None = None
    publisher: str | None = None
    publication_date: str | None = None
    snippet: str | None = None
    domain: str | None = None
    retrieved_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ProviderStatus:
    """Health and usage telemetry for a discovery provider."""

    provider_name: str
    available: bool = True
    configured: bool = True
    requests_made: int = 0
    successes: int = 0
    failures: int = 0
    last_error: str | None = None


class BaseDiscoveryProvider(ABC):
    """Abstract interface for scholarly and web discovery providers."""

    provider_name: str = "base"

    def __init__(self, timeout_seconds: float = 10.0, cache_ttl_seconds: int = 1800) -> None:
        self.timeout_seconds = timeout_seconds
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: dict[tuple[str, int], tuple[datetime, list[DiscoveryCandidate]]] = {}
        self.status = ProviderStatus(provider_name=self.provider_name)

    @abstractmethod
    def search(self, query: str, limit: int = 5) -> list[DiscoveryCandidate]:
        """Search provider for matching works or pages."""

    @abstractmethod
    def normalise_results(self, raw_payload: Any) -> list[DiscoveryCandidate]:
        """Convert provider-specific JSON into DiscoveryCandidate objects."""

    def get_provider_status(self) -> ProviderStatus:
        """Return current provider availability and request counts."""
        return self.status

    def _get_cached(self, query: str, limit: int) -> list[DiscoveryCandidate] | None:
        entry = self._cache.get((query, limit))
        if entry is None:
            return None
        cached_at, results = entry
        if datetime.now(timezone.utc) - cached_at > timedelta(seconds=self.cache_ttl_seconds):
            self._cache.pop((query, limit), None)
            return None
        return results

    def _set_cached(self, query: str, limit: int, results: list[DiscoveryCandidate]) -> None:
        self._cache[(query, limit)] = (datetime.now(timezone.utc), results)

    def _request_json(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        max_retries: int = 2,
    ) -> dict[str, Any] | None:
        """Perform an HTTP GET with exponential backoff and Retry-After respect."""
        self.status.requests_made += 1
        backoff = 1.0

        for attempt in range(max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                    resp = client.get(url, params=params, headers=headers)

                if resp.status_code == 429:
                    retry_after = resp.headers.get("Retry-After")
                    wait_s = float(retry_after) if retry_after and retry_after.isdigit() else backoff
                    if attempt < max_retries:
                        time.sleep(min(wait_s, 5.0))
                        backoff *= 2
                        continue
                    self.status.failures += 1
                    self.status.last_error = "HTTP 429 rate limit exceeded."
                    return None

                if resp.status_code >= 500 and attempt < max_retries:
                    time.sleep(backoff)
                    backoff *= 2
                    continue

                resp.raise_for_status()
                self.status.successes += 1
                self.status.available = True
                self.status.last_error = None
                return resp.json()
            except Exception as exc:
                if attempt < max_retries:
                    time.sleep(backoff)
                    backoff *= 2
                    continue
                self.status.failures += 1
                self.status.available = False
                self.status.last_error = f"{type(exc).__name__}: {exc}"
                return None

        return None
