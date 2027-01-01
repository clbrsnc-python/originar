"""Orchestrates scholarly and web discovery providers in priority order."""

from dataclasses import dataclass, field

from discovery.base_provider import BaseDiscoveryProvider, DiscoveryCandidate, ProviderStatus
from discovery.crossref import CrossrefProvider
from discovery.openalex import OpenAlexProvider
from discovery.semantic_scholar import SemanticScholarProvider
from discovery.web_search import get_default_web_provider


@dataclass
class DiscoverySummary:
    """Deduplicated candidate sources and provider-level coverage report."""

    candidates: list[DiscoveryCandidate] = field(default_factory=list)
    provider_statuses: list[ProviderStatus] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class DiscoveryManager:
    """Runs enabled discovery providers gracefully without failing on single-provider errors."""

    def __init__(
        self,
        scholarly_providers: list[BaseDiscoveryProvider] | None = None,
        web_provider: BaseDiscoveryProvider | None = None,
    ) -> None:
        self.scholarly_providers = scholarly_providers or [
            OpenAlexProvider(),
            CrossrefProvider(),
            SemanticScholarProvider(),
        ]
        self.web_provider = web_provider or get_default_web_provider()

    def discover(
        self,
        queries: list[str],
        enable_scholarly: bool = True,
        enable_web: bool = False,
        per_query_limit: int = 5,
    ) -> DiscoverySummary:
        """Query enabled providers and deduplicate candidate sources by DOI/URL/title."""
        active_providers: list[BaseDiscoveryProvider] = []
        if enable_scholarly:
            active_providers.extend(self.scholarly_providers)
        if enable_web and self.web_provider is not None:
            active_providers.append(self.web_provider)

        seen_keys: set[str] = set()
        deduped: list[DiscoveryCandidate] = []
        warnings: list[str] = []

        if not enable_web:
            warnings.append(
                "Public web search is not enabled; discovery is limited to accessible scholarly repositories."
            )

        for provider in active_providers:
            for query in queries:
                try:
                    hits = provider.search(query, limit=per_query_limit)
                except Exception as exc:
                    provider.status.failures += 1
                    provider.status.last_error = f"{type(exc).__name__}: {exc}"
                    continue

                for cand in hits:
                    key = (
                        f"doi:{cand.doi.lower()}"
                        if cand.doi
                        else (f"url:{cand.url.lower()}" if cand.url else f"title:{cand.title.lower()}")
                    )
                    if key not in seen_keys:
                        seen_keys.add(key)
                        deduped.append(cand)

        statuses = [p.get_provider_status() for p in active_providers]
        for st in statuses:
            if st.failures > 0 and st.successes == 0:
                warnings.append(
                    f"Provider '{st.provider_name}' was unavailable during this run ({st.last_error or 'request failed'})."
                )

        return DiscoverySummary(
            candidates=deduped,
            provider_statuses=statuses,
            warnings=warnings,
        )
