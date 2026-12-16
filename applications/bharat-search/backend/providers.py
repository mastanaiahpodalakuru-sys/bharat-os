"""Configurable search providers for Bharat Search Phase 1.

Strict compliance rules:
- Uses only authorized/licensed external APIs over HTTPS or the curated Indian public directory.
- Never scrapes websites or claims an independent crawled index before Phase 4.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Any

import httpx


CATEGORIES = [
    "all",
    "images",
    "videos",
    "news",
    "maps",
    "shopping",
    "jobs",
    "education",
    "government",
    "technology",
]


@dataclass
class SearchResultItem:
    title: str
    url: str
    snippet: str
    source_domain: str
    category: str
    is_indian_focus: bool = False


@dataclass
class SearchResponse:
    query: str
    category: str
    language: str
    region: str
    safe_search: str
    provider_used: str
    disclosure: str
    results: list[dict[str, Any]]


class SearchProvider(ABC):
    provider_key: str
    display_name: str
    disclosure_text: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required credentials/config are present."""

    @abstractmethod
    async def search(
        self,
        query: str,
        category: str,
        language: str,
        region: str,
        safe_search: str,
    ) -> SearchResponse:
        """Execute search query and return normalized SearchResponse."""

    @abstractmethod
    async def suggest(self, prefix: str, language: str) -> list[str]:
        """Return autocomplete suggestions."""


CURATED_INDIA_DIRECTORY: list[SearchResultItem] = [
    SearchResultItem("National Portal of India", "https://www.india.gov.in/", "Single-window access to Indian central & state government citizen services.", "india.gov.in", "government", True),
    SearchResultItem("DigiLocker", "https://www.digilocker.gov.in/", "Official digital document wallet for Aadhaar, PAN, academic certificates, and driving licenses.", "digilocker.gov.in", "government", True),
    SearchResultItem("UIDAI (Aadhaar)", "https://uidai.gov.in/", "Unique Identification Authority of India official portal and citizen services.", "uidai.gov.in", "government", True),
    SearchResultItem("MyGov India", "https://www.mygov.in/", "Citizen engagement platform for public policy discussions and initiatives.", "mygov.in", "government", True),
    SearchResultItem("NPTEL", "https://nptel.ac.in/", "Free engineering, science, and humanities courses from IITs and IISc.", "nptel.ac.in", "education", True),
    SearchResultItem("NCERT Textbooks & ePathshala", "https://ncert.nic.in/", "Official school textbooks, syllabi, and multilingual educational materials.", "ncert.nic.in", "education", True),
    SearchResultItem("SWAYAM India", "https://swayam.gov.in/", "National MOOCs platform offering free online courses across India.", "swayam.gov.in", "education", True),
    SearchResultItem("National Career Service (NCS)", "https://www.ncs.gov.in/", "Government of India employment portal for job seekers and skill training.", "ncs.gov.in", "jobs", True),
    SearchResultItem("ISRO — Indian Space Research Organisation", "https://www.isro.gov.in/", "Space missions, scientific research updates, and satellite programs of India.", "isro.gov.in", "technology", True),
    SearchResultItem("Press Information Bureau (PIB)", "https://pib.gov.in/", "Official news releases and public announcements across Indian languages.", "pib.gov.in", "news", True),
    SearchResultItem("Survey of India — Bharat Maps", "https://bharatmaps.gov.in/", "Geospatial map services and geographic information for India.", "bharatmaps.gov.in", "maps", True),
    SearchResultItem("ONDC — Open Network for Digital Commerce", "https://ondc.org/", "Open digital commerce network empowering Indian local sellers and buyers.", "ondc.org", "shopping", True),
]


class CuratedIndiaDirectoryProvider(SearchProvider):
    provider_key = "curated_india_directory"
    display_name = "Curated Indian Public Directory"
    disclosure_text = (
        "Answered from Bharat Search's curated Indian public-service directory "
        "(no external web crawl index is claimed; configure an authorized Search API key for full web results)."
    )

    def is_configured(self) -> bool:
        return True

    async def search(
        self,
        query: str,
        category: str,
        language: str,
        region: str,
        safe_search: str,
    ) -> SearchResponse:
        terms = [t for t in query.lower().split() if t]
        scored: list[tuple[int, SearchResultItem]] = []
        for item in CURATED_INDIA_DIRECTORY:
            if category != "all" and item.category != category:
                continue
            haystack = f"{item.title} {item.snippet} {item.source_domain} {item.category}".lower()
            score = sum(2 if term in item.title.lower() else 1 for term in terms if term in haystack)
            if not terms or score > 0:
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return SearchResponse(
            query=query,
            category=category,
            language=language,
            region=region,
            safe_search=safe_search,
            provider_used=self.display_name,
            disclosure=self.disclosure_text,
            results=[asdict(item) for _, item in scored],
        )

    async def suggest(self, prefix: str, language: str) -> list[str]:
        p = prefix.strip().lower()
        if not p:
            return [item.title for item in CURATED_INDIA_DIRECTORY[:6]]
        matches = [
            item.title
            for item in CURATED_INDIA_DIRECTORY
            if p in item.title.lower() or p in item.category.lower() or p in item.snippet.lower()
        ]
        return matches[:8]


class BraveSearchProvider(SearchProvider):
    provider_key = "brave_api"
    display_name = "Brave Search API"
    disclosure_text = "Web search results provided via authorized Brave Search API over HTTPS."

    def __init__(self) -> None:
        self.api_key = os.environ.get("BHARAT_BRAVE_API_KEY", "").strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def search(
        self,
        query: str,
        category: str,
        language: str,
        region: str,
        safe_search: str,
    ) -> SearchResponse:
        if not self.is_configured():
            raise RuntimeError("BHARAT_BRAVE_API_KEY is not configured")

        endpoint = "https://api.search.brave.com/res/v1/web/search"
        if category == "news":
            endpoint = "https://api.search.brave.com/res/v1/news/search"
        elif category == "images":
            endpoint = "https://api.search.brave.com/res/v1/images/search"
        elif category == "videos":
            endpoint = "https://api.search.brave.com/res/v1/videos/search"

        lang_short = language.split("-")[0] if "-" in language else language
        params = {
            "q": f"{query} site:.gov.in" if category == "government" else query,
            "country": region.lower(),
            "search_lang": lang_short,
            "safesearch": safe_search,
            "count": 15,
        }
        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self.api_key,
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(endpoint, params=params, headers=headers)
            resp.raise_for_status()
            payload = resp.json()

        raw_items = payload.get("web", {}).get("results") or payload.get("results") or []
        normalized: list[dict[str, Any]] = []
        for entry in raw_items:
            url = entry.get("url", "")
            domain = url.split("/")[2] if "://" in url else ""
            normalized.append(
                asdict(
                    SearchResultItem(
                        title=entry.get("title", "Untitled"),
                        url=url,
                        snippet=entry.get("description", ""),
                        source_domain=domain,
                        category=category,
                        is_indian_focus=domain.endswith(".in"),
                    )
                )
            )
        return SearchResponse(
            query=query,
            category=category,
            language=language,
            region=region,
            safe_search=safe_search,
            provider_used=self.display_name,
            disclosure=self.disclosure_text,
            results=normalized,
        )

    async def suggest(self, prefix: str, language: str) -> list[str]:
        return await CuratedIndiaDirectoryProvider().suggest(prefix, language)


class GoogleCSEProvider(SearchProvider):
    provider_key = "google_cse"
    display_name = "Google Custom Search JSON API"
    disclosure_text = "Web search results provided via authorized Google Custom Search JSON API over HTTPS."

    def __init__(self) -> None:
        self.api_key = os.environ.get("BHARAT_GOOGLE_API_KEY", "").strip()
        self.cx = os.environ.get("BHARAT_GOOGLE_CX", "").strip()

    def is_configured(self) -> bool:
        return bool(self.api_key and self.cx)

    async def search(
        self,
        query: str,
        category: str,
        language: str,
        region: str,
        safe_search: str,
    ) -> SearchResponse:
        if not self.is_configured():
            raise RuntimeError("BHARAT_GOOGLE_API_KEY and BHARAT_GOOGLE_CX must be configured")

        params: dict[str, Any] = {
            "key": self.api_key,
            "cx": self.cx,
            "q": f"{query} site:.gov.in" if category == "government" else query,
            "gl": region.lower(),
            "safe": "active" if safe_search == "strict" else "off",
        }
        if category == "images":
            params["searchType"] = "image"

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get("https://www.googleapis.com/customsearch/v1", params=params)
            resp.raise_for_status()
            payload = resp.json()

        normalized: list[dict[str, Any]] = []
        for entry in payload.get("items", []):
            url = entry.get("link", "")
            domain = entry.get("displayLink", "")
            normalized.append(
                asdict(
                    SearchResultItem(
                        title=entry.get("title", "Untitled"),
                        url=url,
                        snippet=entry.get("snippet", ""),
                        source_domain=domain,
                        category=category,
                        is_indian_focus=domain.endswith(".in"),
                    )
                )
            )
        return SearchResponse(
            query=query,
            category=category,
            language=language,
            region=region,
            safe_search=safe_search,
            provider_used=self.display_name,
            disclosure=self.disclosure_text,
            results=normalized,
        )

    async def suggest(self, prefix: str, language: str) -> list[str]:
        return await CuratedIndiaDirectoryProvider().suggest(prefix, language)


def select_provider(requested: str | None = None) -> SearchProvider:
    """Select requested provider if configured, else best configured API, else curated directory."""
    providers: dict[str, SearchProvider] = {
        "brave_api": BraveSearchProvider(),
        "google_cse": GoogleCSEProvider(),
        "curated_india_directory": CuratedIndiaDirectoryProvider(),
    }
    if requested and requested in providers and providers[requested].is_configured():
        return providers[requested]
    for key in ("brave_api", "google_cse", "curated_india_directory"):
        if providers[key].is_configured():
            return providers[key]
    return providers["curated_india_directory"]
