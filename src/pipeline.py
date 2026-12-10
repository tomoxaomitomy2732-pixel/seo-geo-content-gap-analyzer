"""End-to-end async pipeline shared by the Apify Actor and local CLI runner."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

import httpx

from .analyzer import analyze_content_gap
from .brief import render_markdown_brief
from .extractor import extract_page_analysis
from .fetcher import AsyncPageFetcher
from .html_report import render_html_report
from .models import ActorInput, ContentGapReport, PageAnalysis


@dataclass
class PipelineResult:
    target: PageAnalysis | None
    competitors: list[PageAnalysis]
    report: ContentGapReport
    markdown_brief: str | None
    html_report: str | None


async def run_analysis_pipeline(
    actor_input: ActorInput,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> PipelineResult:
    """Fetch all pages concurrently, extract SEO/GEO signals, and compute competitor gaps."""
    async with AsyncPageFetcher(
        timeout_seconds=actor_input.timeout_seconds,
        max_concurrency=actor_input.max_concurrency,
        transport=transport,
    ) as fetcher:

        async def _process_one(url: str, role: str) -> PageAnalysis:
            fetched = await fetcher.fetch_page(url)
            geo_signals = None
            if actor_input.check_geo_files:
                geo_signals = await fetcher.fetch_geo_signals(fetched.final_url or url)
            page = extract_page_analysis(
                fetched,
                role=role,  # type: ignore[arg-type]
                target_keyword=actor_input.target_keyword,
                geo_site_signals=geo_signals,
            )
            if (
                actor_input.check_broken_links
                and page.fetch_error is None
                and page.candidate_check_links
            ):
                checked, broken = await fetcher.check_links_batch(
                    page.candidate_check_links, max_links=15
                )
                page.link_analysis.checked_links_count = checked
                page.link_analysis.broken_links = broken
                if broken:
                    page.issues.append(
                        f"Detected {len(broken)} broken link(s) out of {checked} sampled"
                    )
            return page

        tasks = []
        if actor_input.target_url:
            tasks.append(_process_one(actor_input.target_url, "target"))
        for comp_url in actor_input.competitor_urls:
            tasks.append(_process_one(comp_url, "competitor"))

        all_pages = await asyncio.gather(*tasks)

    if actor_input.target_url:
        target_page: PageAnalysis | None = all_pages[0]
        competitor_pages = list(all_pages[1:])
    else:
        target_page = None
        competitor_pages = list(all_pages)

    report = analyze_content_gap(
        target=target_page,
        competitors=competitor_pages,
        target_keyword=actor_input.target_keyword,
        top_keywords_limit=actor_input.top_keywords_limit,
    )

    brief: str | None = None
    if actor_input.include_markdown_brief:
        brief = render_markdown_brief(
            report,
            target=target_page,
            competitors=competitor_pages,
        )
        report.markdown_brief = brief

    html_dashboard = render_html_report(
        report,
        target=target_page,
        competitors=competitor_pages,
    )

    return PipelineResult(
        target=target_page,
        competitors=competitor_pages,
        report=report,
        markdown_brief=brief,
        html_report=html_dashboard,
    )
