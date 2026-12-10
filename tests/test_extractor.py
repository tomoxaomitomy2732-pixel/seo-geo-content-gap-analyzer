"""Unit tests for robots.txt parsing and HTML SEO/GEO extraction."""

from __future__ import annotations

from src.extractor import extract_page_analysis
from src.fetcher import FetchedPage, parse_robots_txt_for_ai_bots
from src.models import GeoSiteSignals


def test_parse_robots_txt_ai_bot_rules() -> None:
    robots = """
    # Global rule
    User-agent: *
    Allow: /

    User-agent: GPTBot
    Disallow: /

    User-agent: ClaudeBot
    Disallow: /private/

    Sitemap: https://example.com/sitemap.xml
    Sitemap: https://example.com/sitemap-blog.xml
    """
    sitemaps, allowed, blocked = parse_robots_txt_for_ai_bots(robots)
    assert sitemaps == [
        "https://example.com/sitemap.xml",
        "https://example.com/sitemap-blog.xml",
    ]
    assert "GPTBot" in blocked
    assert "ClaudeBot" in allowed
    assert "PerplexityBot" in allowed


def test_extract_page_analysis_seo_and_geo_signals(sample_html_pages: dict[str, str]) -> None:
    fetched = FetchedPage(
        requested_url="https://comp1.example.com/technical-seo-checklist",
        final_url="https://comp1.example.com/technical-seo-checklist",
        status_code=200,
        response_time_ms=120,
        html=sample_html_pages["comp1"],
    )
    geo = GeoSiteSignals(
        origin="https://comp1.example.com",
        robots_txt_found=True,
        ai_bots_allowed=["GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot"],
        ai_bots_blocked=[],
        llms_txt_found=True,
        llms_txt_url="https://comp1.example.com/llms.txt",
        llms_txt_chars=420,
    )

    page = extract_page_analysis(
        fetched,
        role="competitor",
        target_keyword="technical seo checklist",
        geo_site_signals=geo,
    )

    assert page.fetch_error is None
    assert page.h1_count == 1
    assert page.h2_count == 4
    assert page.h3_count == 1
    assert page.table_count == 1
    assert page.list_count == 1
    assert page.faq_count >= 2
    assert set(page.schema_types) == {"Article", "BreadcrumbList", "FAQPage"}
    assert page.canonical_is_self is True
    assert page.uses_semantic_main is True
    assert page.internal_link_count == 2
    assert page.external_link_count == 2
    assert page.link_analysis.unique_internal_urls_count == 2
    assert page.link_analysis.unique_external_domains_count == 2
    assert page.link_analysis.authority_citation_count == 2
    assert page.geo_analysis.has_author_signal is True
    assert page.geo_analysis.author_name == "Jane Doe"
    assert page.geo_analysis.published_date == "2026-01-15"
    assert page.geo_analysis.answer_first_intro is True
    assert page.geo_analysis.score_breakdown.crawlability == 25
    assert page.geo_analysis.score_breakdown.trust_eeat == 20
    assert page.image_alt_coverage_pct == 100.0
    assert page.keyword_presence is not None
    assert page.keyword_presence.in_title is True
    assert page.keyword_presence.in_h1 is True
    assert page.keyword_presence.in_first_150_words is True
    assert page.technical_seo_score >= 80
    assert page.geo_readiness_score >= 80


def test_extract_page_analysis_handles_fetch_error() -> None:
    fetched = FetchedPage(
        requested_url="https://broken.example.com/404",
        status_code=404,
        error="HTTP 404",
    )
    page = extract_page_analysis(fetched, role="competitor")
    assert page.fetch_error == "HTTP 404"
    assert page.word_count == 0
    assert page.technical_seo_score == 0
    assert any("Failed to fetch" in issue for issue in page.issues)
