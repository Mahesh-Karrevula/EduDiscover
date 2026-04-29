from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class FirecrawlResult:
    resources: list[dict[str, str]]
    combined_content: str
    source_status: str
    warning: str | None = None


class FirecrawlService:
    def __init__(
        self,
        *,
        api_key: str,
        api_url: str,
        timeout_ms: int,
        max_results: int,
    ) -> None:
        self.api_key = api_key
        self.api_url = api_url
        self.timeout_ms = timeout_ms
        self.max_results = max_results

    def search_resources(self, topic: str) -> FirecrawlResult:
        if not self.api_key:
            return self._fallback_result(
                topic,
                warning="Firecrawl API key is missing. Using local starter resources.",
            )

        payload = {
            "query": topic,
            "limit": self.max_results,
            "sources": ["web"],
            "ignoreInvalidURLs": True,
            "scrapeOptions": {
                "formats": ["markdown"],
            },
        }

        try:
            response = requests.post(
                self.api_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=self.timeout_ms / 1000,
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as exc:
            return self._fallback_result(
                topic,
                warning=f"Firecrawl request failed: {exc}. Using local starter resources.",
            )

        resources, combined_content = self._normalize_results(data)
        if not resources:
            return self._fallback_result(
                topic,
                warning="Firecrawl returned no usable resources. Using local starter resources.",
            )

        return FirecrawlResult(
            resources=resources,
            combined_content=combined_content,
            source_status="live",
            warning=None,
        )

    def _normalize_results(self, payload: dict[str, Any]) -> tuple[list[dict[str, str]], str]:
        data = payload.get("data", {})
        web_results = data.get("web", []) if isinstance(data, dict) else []

        resources: list[dict[str, str]] = []
        content_blocks: list[str] = []
        seen_urls: set[str] = set()

        for item in web_results:
            metadata = item.get("metadata")
            if not isinstance(metadata, dict):
                metadata = {}

            url = (item.get("url") or "").strip()
            title = (item.get("title") or metadata.get("title") or "").strip()
            description = (item.get("description") or "").strip()
            markdown = (item.get("markdown") or "").strip()

            if not url or url in seen_urls:
                continue

            seen_urls.add(url)
            display_title = title or url
            excerpt = description or self._build_excerpt(markdown)

            resources.append(
                {
                    "title": display_title,
                    "url": url,
                    "description": excerpt,
                }
            )

            if markdown:
                content_blocks.append(f"# {display_title}\n{markdown[:4000]}")
            elif excerpt:
                content_blocks.append(f"# {display_title}\n{excerpt}")

        combined_content = "\n\n".join(content_blocks[: self.max_results])
        return resources[: self.max_results], combined_content

    def _fallback_result(self, topic: str, *, warning: str) -> FirecrawlResult:
        resources = [
            {
                "title": f"Starter Resource: {topic}",
                "url": "https://example.com/resource-1",
                "description": "Fallback resource used while Firecrawl is not configured.",
            },
            {
                "title": f"Reference Guide for {topic}",
                "url": "https://example.com/resource-2",
                "description": "Add a Firecrawl API key to replace this with live search results.",
            },
            {
                "title": f"Practice Path: {topic}",
                "url": "https://example.com/resource-3",
                "description": "This keeps the frontend usable while backend integrations are still being wired.",
            },
        ]
        combined_content = "\n\n".join(
            [
                f"# {resource['title']}\n{resource['description']}"
                for resource in resources
            ]
        )
        return FirecrawlResult(
            resources=resources,
            combined_content=combined_content,
            source_status="fallback",
            warning=warning,
        )

    @staticmethod
    def _build_excerpt(markdown: str, *, limit: int = 240) -> str:
        cleaned = " ".join(markdown.split())
        if len(cleaned) <= limit:
            return cleaned
        return f"{cleaned[:limit].rstrip()}..."
