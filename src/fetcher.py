"""Lightweight async HTTP fetcher for public web pages, robots.txt, and llms.txt."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Literal, Self
from urllib.parse import urlparse

import httpx

from .models import BrokenLinkItem, GeoSiteSignals

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; ContentGapSEOAnalyzer/0.1; +https://apify.com)"
)

TRACKED_AI_BOTS = [
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "PerplexityBot",
    "Google-Extended",
    "Applebot-Extended",
    "CCBot",
    "Bytespider",
]

MAX_HTML_BYTES = 5 * 1024 * 1024  # 5 MB safety cap to keep memory low


@dataclass
class FetchedPage:
    requested_url: str
    final_url: str | None = None
    status_code: int | None = None
    redirect_count: int = 0
    response_time_ms: int | None = None
    content_type: str | None = None
    html: str = ""
    error: str | None = None


def extract_origin(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def parse_robots_txt_for_ai_bots(robots_text: str) -> tuple[list[str], list[str], list[str]]:
    """Parse robots.txt for sitemaps and allow/disallow status of major AI crawlers.

    Evaluates explicit user-agent rules first, then falls back to wildcard (*) rules.
    """
    sitemaps: list[str] = []
    # Map lowercase user-agent -> list of (directive, path)
    rules_by_agent: dict[str, list[tuple[str, str]]] = {}
    current_agents: list[str] = []
    seen_directive_in_group = False

    for raw_line in robots_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key_lower = key.strip().lower()
        val = value.strip()

        if key_lower == "sitemap" and val:
            if val not in sitemaps:
                sitemaps.append(val)
        elif key_lower == "user-agent":
            if seen_directive_in_group:
                current_agents = []
                seen_directive_in_group = False
            agent = val.lower()
            current_agents.append(agent)
            rules_by_agent.setdefault(agent, [])
        elif key_lower in ("disallow", "allow") and current_agents:
            seen_directive_in_group = True
            for agent in current_agents:
                rules_by_agent.setdefault(agent, []).append((key_lower, val))

    allowed_bots: list[str] = []
    blocked_bots: list[str] = []

    for bot in TRACKED_AI_BOTS:
        bot_lower = bot.lower()
        rules = rules_by_agent.get(bot_lower)
        if rules is None:
            rules = rules_by_agent.get("*", [])

        # Determine whether root "/" is blocked using longest-match precedence
        root_blocked = False
        best_match_len = -1
        for directive, path in rules:
            if not path:
                # Empty Disallow means allow all
                continue
            if path == "/" or path == "/*":
                match_len = len(path)
                if match_len > best_match_len or (
                    match_len == best_match_len and directive == "allow"
                ):
                    best_match_len = match_len
                    root_blocked = directive == "disallow"

        if root_blocked:
            blocked_bots.append(bot)
        else:
            allowed_bots.append(bot)

    return sitemaps, allowed_bots, blocked_bots


class AsyncPageFetcher:
    """Concurrent HTTPX client with origin-deduplicated GEO file checks."""

    def __init__(
        self,
        *,
        timeout_seconds: int = 20,
        max_concurrency: int = 5,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.headers = {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
        }
        self._transport = transport
        self._geo_cache: dict[str, GeoSiteSignals] = {}
        self._geo_locks: dict[str, asyncio.Lock] = {}
        self._link_status_cache: dict[str, tuple[int | None, str | None]] = {}
        self._link_locks: dict[str, asyncio.Lock] = {}

    async def __aenter__(self) -> Self:
        self._client = httpx.AsyncClient(
            headers=self.headers,
            follow_redirects=True,
            timeout=httpx.Timeout(self.timeout_seconds),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            transport=self._transport,
        )
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self._client.aclose()

    async def fetch_page(self, url: str) -> FetchedPage:
        """Fetch a single URL with bounded retries for transient network errors."""
        start = time.perf_counter()
        last_error: str | None = None

        async with self.semaphore:
            for attempt in range(2):
                try:
                    response = await self._client.get(url)
                    elapsed_ms = int((time.perf_counter() - start) * 1000)
                    content_type = response.headers.get("content-type", "")
                    if response.status_code >= 400:
                        return FetchedPage(
                            requested_url=url,
                            final_url=str(response.url),
                            status_code=response.status_code,
                            redirect_count=len(response.history),
                            response_time_ms=elapsed_ms,
                            content_type=content_type,
                            error=f"HTTP {response.status_code}",
                        )

                    if "html" not in content_type.lower() and "xml" not in content_type.lower():
                        # Still allow empty content-type if body looks like HTML
                        sample = response.text[:512].lstrip().lower()
                        if content_type and not (
                            sample.startswith("<!doctype") or "<html" in sample
                        ):
                            return FetchedPage(
                                requested_url=url,
                                final_url=str(response.url),
                                status_code=response.status_code,
                                redirect_count=len(response.history),
                                response_time_ms=elapsed_ms,
                                content_type=content_type,
                                error=f"Unsupported content-type: {content_type}",
                            )

                    raw_bytes = response.content[:MAX_HTML_BYTES]
                    encoding = response.encoding or "utf-8"
                    html = raw_bytes.decode(encoding, errors="replace")

                    return FetchedPage(
                        requested_url=url,
                        final_url=str(response.url),
                        status_code=response.status_code,
                        redirect_count=len(response.history),
                        response_time_ms=elapsed_ms,
                        content_type=content_type,
                        html=html,
                    )
                except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError) as exc:
                    last_error = f"{type(exc).__name__}: {exc}"
                    if attempt == 0:
                        await asyncio.sleep(0.5)
                        continue
                except Exception as exc:  # noqa: BLE001
                    last_error = f"{type(exc).__name__}: {exc}"
                    break

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return FetchedPage(
            requested_url=url,
            response_time_ms=elapsed_ms,
            error=last_error or "Unknown fetch error",
        )

    async def fetch_geo_signals(self, url: str) -> GeoSiteSignals:
        """Fetch /robots.txt, /llms.txt, and /llms-full.txt once per unique origin."""
        origin = extract_origin(url)
        if origin in self._geo_cache:
            return self._geo_cache[origin]

        lock = self._geo_locks.setdefault(origin, asyncio.Lock())
        async with lock:
            if origin in self._geo_cache:
                return self._geo_cache[origin]

            signals = GeoSiteSignals(origin=origin)

            robots_url = f"{origin}/robots.txt"
            llms_url = f"{origin}/llms.txt"
            llms_full_url = f"{origin}/llms-full.txt"

            async with self.semaphore:
                robots_res, llms_res, llms_full_res = await asyncio.gather(
                    self._safe_get_text(robots_url),
                    self._safe_get_text(llms_url),
                    self._safe_get_text(llms_full_url),
                )

            if robots_res is not None:
                status, content_type, text = robots_res
                if status == 200 and "html" not in content_type.lower():
                    signals.robots_txt_found = True
                    sitemaps, allowed, blocked = parse_robots_txt_for_ai_bots(text)
                    signals.sitemaps = sitemaps[:20]
                    signals.ai_bots_allowed = allowed
                    signals.ai_bots_blocked = blocked
                else:
                    signals.ai_bots_allowed = list(TRACKED_AI_BOTS)
            else:
                signals.ai_bots_allowed = list(TRACKED_AI_BOTS)

            def _is_valid_llms_file(res: tuple[int, str, str] | None) -> int:
                if res is None:
                    return 0
                status, _ctype, text = res
                stripped = text.strip()
                looks_like_html = stripped.lower().startswith(("<!doctype html", "<html"))
                if status == 200 and len(stripped) >= 20 and not looks_like_html:
                    return len(stripped)
                return 0

            llms_chars = _is_valid_llms_file(llms_res)
            if llms_chars > 0:
                signals.llms_txt_found = True
                signals.llms_txt_url = llms_url
                signals.llms_txt_chars = llms_chars

            llms_full_chars = _is_valid_llms_file(llms_full_res)
            if llms_full_chars > 0:
                signals.llms_full_txt_found = True
                signals.llms_full_txt_url = llms_full_url
                signals.llms_full_txt_chars = llms_full_chars

            self._geo_cache[origin] = signals
            return signals

    async def check_links_batch(
        self,
        links: list[tuple[str, Literal["internal", "external"]]],
        *,
        max_links: int = 15,
    ) -> tuple[int, list[BrokenLinkItem]]:
        """Run lightweight HEAD checks (cached across pages) on up to max_links URLs."""
        sample = links[:max_links]
        if not sample:
            return 0, []

        async def _check_one(
            url: str, link_type: Literal["internal", "external"]
        ) -> BrokenLinkItem | None:
            status_code, err = await self._probe_link_status(url)
            if err is not None or (status_code is not None and status_code >= 400):
                return BrokenLinkItem(
                    url=url,
                    link_type=link_type,
                    status_code=status_code,
                    error=err or f"HTTP {status_code}",
                )
            return None

        results = await asyncio.gather(*(_check_one(u, lt) for u, lt in sample))
        broken = [item for item in results if item is not None]
        return len(sample), broken

    async def _probe_link_status(self, url: str) -> tuple[int | None, str | None]:
        if url in self._link_status_cache:
            return self._link_status_cache[url]

        lock = self._link_locks.setdefault(url, asyncio.Lock())
        async with lock:
            if url in self._link_status_cache:
                return self._link_status_cache[url]

            probe_timeout = httpx.Timeout(min(8, self.timeout_seconds))
            async with self.semaphore:
                try:
                    resp = await self._client.head(url, timeout=probe_timeout)
                    # Some servers reject HEAD with 405; retry once with GET
                    if resp.status_code == 405:
                        resp = await self._client.get(url, timeout=probe_timeout)
                    outcome = (resp.status_code, None)
                except Exception as exc:  # noqa: BLE001
                    outcome = (None, f"{type(exc).__name__}")

            self._link_status_cache[url] = outcome
            return outcome

    async def _safe_get_text(self, url: str) -> tuple[int, str, str] | None:
        try:
            resp = await self._client.get(url, timeout=httpx.Timeout(min(10, self.timeout_seconds)))
            return (
                resp.status_code,
                resp.headers.get("content-type", ""),
                resp.text[:200_000],
            )
        except Exception:  # noqa: BLE001
            return None
