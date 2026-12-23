"""End-to-end async pipeline and Markdown brief tests using mocked HTTP transport."""

from __future__ import annotations

import httpx
import pytest

from src.models import ActorInput
from src.pipeline import run_analysis_pipeline


@pytest.mark.asyncio
async def test_full_pipeline_end_to_end_and_markdown_brief(
    sample_html_pages: dict[str, str],
) -> None:
    routes: dict[str, tuple[int, str, str]] = {
        "https://myblog.example.com/technical-seo": (200, "text/html", sample_html_pages["target"]),
        "https://myblog.example.com/seo-guide": (404, "text/html", "Not Found"),
        "https://myblog.example.com/robots.txt": (
            200,
            "text/plain",
            "User-agent: GPTBot\nDisallow: /\n",
        ),
        "https://myblog.example.com/llms.txt": (404, "text/plain", "Not Found"),
        "https://myblog.example.com/llms-full.txt": (404, "text/plain", "Not Found"),
        "https://comp1.example.com/checklist": (200, "text/html", sample_html_pages["comp1"]),
        "https://comp1.example.com/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /\n"),
        "https://comp1.example.com/llms.txt": (
            200,
            "text/markdown",
            "# Comp1\n> Authoritative technical SEO guides and documentation.\n",
        ),
        "https://comp1.example.com/llms-full.txt": (
            200,
            "text/markdown",
            "# Comp1 Full Documentation\nComplete reference for LLM ingestion.\n",
        ),
        "https://comp2.example.com/audit": (200, "text/html", sample_html_pages["comp2"]),
        "https://comp2.example.com/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /\n"),
        "https://comp2.example.com/llms.txt": (404, "text/plain", "Not Found"),
        "https://comp3.example.com/best-practices": (200, "text/html", sample_html_pages["comp3"]),
        "https://comp3.example.com/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /\n"),
        "https://comp3.example.com/llms.txt": (404, "text/plain", "Not Found"),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        status, ctype, body = routes.get(str(request.url), (200, "text/html", "OK"))
        return httpx.Response(status_code=status, headers={"content-type": ctype}, text=body)

    actor_input = ActorInput(
        targetUrl="https://myblog.example.com/technical-seo",
        competitorUrls=[
            "https://comp1.example.com/checklist",
            "https://comp2.example.com/audit",
            "https://comp3.example.com/best-practices",
        ],
        targetKeyword="technical seo checklist",
        checkGeoFiles=True,
        checkBrokenLinks=True,
        includeMarkdownBrief=True,
    )

    result = await run_analysis_pipeline(
        actor_input,
        transport=httpx.MockTransport(handler),
    )

    assert result.target is not None
    assert result.target.geo_site_signals is not None
    assert "GPTBot" in result.target.geo_site_signals.ai_bots_blocked
    assert len(result.target.link_analysis.broken_links) == 1
    assert result.target.link_analysis.broken_links[0].status_code == 404
    assert result.competitors[0].geo_site_signals is not None
    assert result.competitors[0].geo_site_signals.llms_txt_found is True
    assert result.competitors[0].geo_site_signals.llms_full_txt_found is True

    # Verify camelCase Apify JSON export contract
    exported = result.report.model_dump(by_alias=True)
    assert exported["recordType"] == "summary"
    assert exported["analyzedCompetitors"] == 3
    assert "missingSubtopics" in exported
    assert "keywordGaps" in exported
    assert "geoSummary" in exported
    assert "linkSummary" in exported
    assert "recommendedOutline" in exported

    # Verify Markdown brief quality (including GEO & Link sections)
    assert result.markdown_brief is not None
    assert "# Competitor Content Gap, GEO & Link Analysis" in result.markdown_brief
    assert "## 1. Priority Action Plan" in result.markdown_brief
    assert "## 6. AI Search (GEO) Readiness Analysis" in result.markdown_brief
    assert "## 7. Internal & External Link Intelligence" in result.markdown_brief
    assert "## 8. Recommended SEO/GEO Content Outline" in result.markdown_brief

    # Verify self-contained interactive HTML visual dashboard
    assert result.html_report is not None
    assert "<!doctype html>" in result.html_report
    assert "Target vs. Competitor Median Benchmark" in result.html_report
    assert "AI Search (GEO) Readiness Matrix" in result.html_report
    assert "Internal &amp; External Link Intelligence" in result.html_report
    assert "<svg" in result.html_report

    import csv
    import io
    from src.review_csv import review_csv
    data = review_csv(result.report.model_dump(by_alias=True)).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(data)))
    assert len(rows) > 1
    assert all(len(row) == len(rows[0]) for row in rows)


def test_safe_spreadsheet_text():
    from src.review_csv import cell
    assert cell(" =1") == "' =1"
    assert cell(["a","b"]) == "a | b"
    assert cell(0) == 0
