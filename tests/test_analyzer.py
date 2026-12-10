"""Unit tests for the competitor content gap analysis engine."""

from __future__ import annotations

from src.analyzer import analyze_content_gap
from src.extractor import extract_page_analysis
from src.fetcher import FetchedPage
from src.models import GeoSiteSignals


def _build_pages(sample_html_pages: dict[str, str]):
    target_geo = GeoSiteSignals(
        origin="https://myblog.example.com",
        robots_txt_found=True,
        ai_bots_allowed=["ClaudeBot"],
        ai_bots_blocked=["GPTBot", "PerplexityBot"],
        llms_txt_found=False,
    )
    target = extract_page_analysis(
        FetchedPage(
            requested_url="https://myblog.example.com/technical-seo",
            final_url="https://myblog.example.com/technical-seo",
            status_code=200,
            html=sample_html_pages["target"],
        ),
        role="target",
        target_keyword="technical seo checklist",
        geo_site_signals=target_geo,
    )

    competitors = [
        extract_page_analysis(
            FetchedPage(
                requested_url=f"https://comp{i}.example.com/page",
                final_url=f"https://comp{i}.example.com/page",
                status_code=200,
                html=sample_html_pages[f"comp{i}"],
            ),
            role="competitor",
            target_keyword="technical seo checklist",
        )
        for i in (1, 2, 3)
    ]
    return target, competitors


def test_gap_analysis_detects_missing_subtopics_keywords_and_schemas(
    sample_html_pages: dict[str, str],
) -> None:
    target, competitors = _build_pages(sample_html_pages)
    report = analyze_content_gap(
        target=target,
        competitors=competitors,
        target_keyword="technical seo checklist",
        top_keywords_limit=25,
    )

    assert report.mode == "gap_analysis"
    assert report.analyzed_competitors == 3
    assert report.failed_competitors == 0

    # Target covers crawling/indexing, but misses Core Web Vitals, Schema Markup, Internal Linking
    missing_topics_text = " ".join(
        c.representative_heading.lower() for c in report.missing_subtopics
    )
    assert "core web vitals" in missing_topics_text or "page speed" in missing_topics_text
    assert "schema" in missing_topics_text or "structured data" in missing_topics_text
    assert "internal linking" in missing_topics_text

    # Missing high-consensus competitor phrases
    missing_terms = {k.term for k in report.keyword_gaps if k.status == "missing"}
    assert "core web vitals" in missing_terms or "structured data" in missing_terms
    assert "schema markup" in missing_terms or "internal linking" in missing_terms

    # Missing schemas adopted by >= 2 competitors (FAQPage, BreadcrumbList)
    schema_map = {s.schema_type: s for s in report.schema_gaps}
    assert schema_map["Article"].present_on_target is True
    assert schema_map["FAQPage"].present_on_target is False
    assert schema_map["BreadcrumbList"].present_on_target is False

    # Priority actions should flag content depth, missing subtopics, GEO, and links
    categories = {a.category for a in report.priority_actions}
    assert "content_depth" in categories
    assert "subtopics" in categories
    assert "geo" in categories
    assert "links" in categories

    # Verify cross-competitor GEO & link gap summaries
    assert report.geo_summary is not None
    assert len(report.geo_summary.page_matrix) == 4
    assert "GPTBot" in report.geo_summary.target_blocked_ai_bots

    assert report.link_summary is not None
    shared_domains = {d.domain: d for d in report.link_summary.shared_external_domains}
    assert "developers.google.com" in shared_domains
    assert shared_domains["developers.google.com"].is_authority is True
    assert shared_domains["developers.google.com"].present_on_target is False

    # Outline should include mined competitor FAQ questions
    assert len(report.recommended_outline.suggested_faq_questions) >= 2
    assert len(report.recommended_outline.suggested_h2_sections) >= 3


def test_blueprint_mode_without_target_url(sample_html_pages: dict[str, str]) -> None:
    _, competitors = _build_pages(sample_html_pages)
    report = analyze_content_gap(
        target=None,
        competitors=competitors,
        target_keyword="technical seo checklist",
    )

    assert report.mode == "blueprint"
    assert report.target_url is None
    assert report.analyzed_competitors == 3
    assert len(report.missing_subtopics) >= 3
    assert all(k.status == "benchmark_core" for k in report.keyword_gaps)
    assert all(b.status == "benchmark_only" for b in report.benchmarks)


def test_partial_competitor_failure_is_handled_gracefully(
    sample_html_pages: dict[str, str],
) -> None:
    target, competitors = _build_pages(sample_html_pages)
    failed = extract_page_analysis(
        FetchedPage(
            requested_url="https://down.example.com/blocked",
            status_code=403,
            error="HTTP 403",
        ),
        role="competitor",
    )
    report = analyze_content_gap(
        target=target,
        competitors=competitors + [failed],
    )

    assert report.analyzed_competitors == 3
    assert report.failed_competitors == 1
    assert len(report.failed_urls) == 1
    assert report.failed_urls[0]["url"] == "https://down.example.com/blocked"
