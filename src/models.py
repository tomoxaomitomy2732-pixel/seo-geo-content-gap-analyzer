"""Pydantic data models for input validation, page extraction, and content gap reporting."""

from __future__ import annotations

import re
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _to_camel(snake: str) -> str:
    parts = snake.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


class CamelModel(BaseModel):
    """Base model exporting camelCase JSON while keeping snake_case Python attributes."""

    model_config = ConfigDict(
        alias_generator=_to_camel,
        populate_by_name=True,
        extra="ignore",
    )


def _normalize_url(url: str) -> str:
    cleaned = url.strip()
    if not cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid HTTP/HTTPS URL: {url}")
    return cleaned


class ActorInput(CamelModel):
    """Validated input contract for Apify Console, REST API, n8n, and MCP clients."""

    target_url: str | None = None
    competitor_urls: list[str] = Field(min_length=1, max_length=25)
    target_keyword: str | None = None
    check_geo_files: bool = True
    check_broken_links: bool = False
    include_page_details: bool = True
    include_markdown_brief: bool = True
    max_concurrency: int = Field(default=5, ge=1, le=15)
    timeout_seconds: int = Field(default=20, ge=5, le=60)
    top_keywords_limit: int = Field(default=30, ge=5, le=100)

    @model_validator(mode="before")
    @classmethod
    def pasted_results(cls, data):
        if not isinstance(data, dict) or not data.get("pastedLinks"):
            return data
        text = data["pastedLinks"]
        if not isinstance(text, str) or len(text) > 12000:
            raise ValueError("Paste at most 12000 characters")
        if not text.strip():
            return data
        urls = []
        target = str(data.get("targetUrl") or data.get("target_url") or "").strip()
        if target:
            target = _normalize_url(target).split("#")[0].rstrip("/")
        for line in text.splitlines():
            match = re.search(r"https?://[^\s<>\"']+", line)
            if not match:
                continue
            url = match.group().split("#")[0].rstrip(".,;")
            if "](" in line and url.endswith(")"):
                url = url[:-1]
            parsed = urlparse(url)
            if not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("Use public article URLs without credentials")
            if url.rstrip("/") != target and url not in urls:
                urls.append(url)
        if not urls:
            raise ValueError("Paste at least one different public article link")
        return {**data, "competitorUrls": urls}

    @field_validator("target_url", mode="before")
    @classmethod
    def validate_target_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        if not cleaned:
            return None
        return _normalize_url(cleaned)

    @field_validator("target_keyword", mode="before")
    @classmethod
    def validate_target_keyword(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    @field_validator("competitor_urls", mode="before")
    @classmethod
    def validate_competitor_urls(cls, value: list[str]) -> list[str]:
        if not isinstance(value, list):
            raise TypeError("competitorUrls must be a list of URLs")
        seen: set[str] = set()
        normalized: list[str] = []
        for raw in value:
            url = _normalize_url(str(raw))
            if url and url not in seen:
                seen.add(url)
                normalized.append(url)
        if not normalized:
            raise ValueError("At least one valid competitor URL is required")
        return normalized


class GeoSiteSignals(CamelModel):
    """Origin-level AI search (GEO) crawlability signals from robots.txt and llms.txt."""

    origin: str
    robots_txt_found: bool = False
    sitemaps: list[str] = Field(default_factory=list)
    ai_bots_allowed: list[str] = Field(default_factory=list)
    ai_bots_blocked: list[str] = Field(default_factory=list)
    llms_txt_found: bool = False
    llms_txt_url: str | None = None
    llms_txt_chars: int = 0
    llms_full_txt_found: bool = False
    llms_full_txt_url: str | None = None
    llms_full_txt_chars: int = 0


class GeoScoreBreakdown(CamelModel):
    """Component breakdown of the 0-100 GEO Readiness Score."""

    crawlability: int = 0  # max 25
    discovery_files: int = 0  # max 10
    structure_extractability: int = 0  # max 25
    citability_facts: int = 0  # max 20
    trust_eeat: int = 0  # max 20


class PageGeoAnalysis(CamelModel):
    """Page-level Generative Engine Optimization (AI Search) readiness signals."""

    answer_first_intro: bool = False
    lead_paragraph_words: int = 0
    concise_qa_blocks: int = 0
    stat_density_per_1000_words: float = 0.0
    has_author_signal: bool = False
    author_name: str | None = None
    published_date: str | None = None
    modified_date: str | None = None
    authority_citations_count: int = 0
    score_breakdown: GeoScoreBreakdown = Field(default_factory=GeoScoreBreakdown)


class LinkSample(CamelModel):
    anchor: str
    url: str
    count: int = 1


class DomainLinkStat(CamelModel):
    domain: str
    count: int
    is_authority: bool = False
    sample_anchors: list[str] = Field(default_factory=list)


class BrokenLinkItem(CamelModel):
    url: str
    link_type: Literal["internal", "external"]
    status_code: int | None = None
    error: str | None = None


class PageLinkAnalysis(CamelModel):
    """Detailed internal and external link intelligence for a single page."""

    internal_link_count: int = 0
    unique_internal_urls_count: int = 0
    internal_links_per_1000_words: float = 0.0
    generic_anchor_count: int = 0
    empty_anchor_count: int = 0
    generic_anchor_pct: float = 0.0
    top_internal_anchors: list[LinkSample] = Field(default_factory=list)
    internal_section_prefixes: dict[str, int] = Field(default_factory=dict)

    external_link_count: int = 0
    unique_external_domains_count: int = 0
    external_links_per_1000_words: float = 0.0
    dofollow_external_count: int = 0
    nofollow_external_count: int = 0
    sponsored_or_ugc_count: int = 0
    external_nofollow_pct: float = 0.0
    authority_citation_count: int = 0
    top_external_domains: list[DomainLinkStat] = Field(default_factory=list)

    checked_links_count: int = 0
    broken_links: list[BrokenLinkItem] = Field(default_factory=list)


class HeadingItem(CamelModel):
    level: int
    text: str


class KeywordPresence(CamelModel):
    keyword: str
    in_title: bool = False
    in_meta_description: bool = False
    in_h1: bool = False
    in_first_150_words: bool = False
    total_occurrences: int = 0


class PageAnalysis(CamelModel):
    """Complete SEO, content structure, and GEO analysis for a single page."""

    record_type: Literal["page"] = "page"
    role: Literal["target", "competitor"]
    url: str
    final_url: str | None = None
    status_code: int | None = None
    redirect_count: int = 0
    response_time_ms: int | None = None
    fetch_error: str | None = None

    # Meta & technical SEO
    title: str = ""
    title_length: int = 0
    meta_description: str = ""
    meta_description_length: int = 0
    canonical_url: str | None = None
    canonical_is_self: bool | None = None
    meta_robots: str | None = None
    html_lang: str | None = None
    has_viewport: bool = False
    og_title: str | None = None
    og_description: str | None = None

    # Headings & content structure
    h1_list: list[str] = Field(default_factory=list)
    headings: list[HeadingItem] = Field(default_factory=list)
    h1_count: int = 0
    h2_count: int = 0
    h3_count: int = 0
    h4_count: int = 0
    heading_hierarchy_issues: list[str] = Field(default_factory=list)

    # Content depth & formatting
    word_count: int = 0
    paragraph_count: int = 0
    avg_words_per_paragraph: float = 0.0
    reading_time_minutes: float = 0.0
    text_to_html_ratio: float = 0.0
    uses_semantic_main: bool = False
    table_count: int = 0
    list_count: int = 0
    code_block_count: int = 0
    blockquote_count: int = 0
    faq_count: int = 0
    question_headings: list[str] = Field(default_factory=list)
    stat_mentions_count: int = 0

    # Structured data & links/media
    schema_types: list[str] = Field(default_factory=list)
    internal_link_count: int = 0
    external_link_count: int = 0
    nofollow_external_count: int = 0
    image_count: int = 0
    images_missing_alt: int = 0
    image_alt_coverage_pct: float = 100.0

    # Optional keyword, GEO & link intelligence
    keyword_presence: KeywordPresence | None = None
    geo_site_signals: GeoSiteSignals | None = None
    geo_analysis: PageGeoAnalysis = Field(default_factory=PageGeoAnalysis)
    link_analysis: PageLinkAnalysis = Field(default_factory=PageLinkAnalysis)

    # Scores & diagnostics
    technical_seo_score: int = 0
    geo_readiness_score: int = 0
    issues: list[str] = Field(default_factory=list)

    # Internal fields excluded from exported JSON to keep payload light
    main_text: str = Field(default="", exclude=True)
    candidate_check_links: list[tuple[str, Literal["internal", "external"]]] = Field(
        default_factory=list, exclude=True
    )


class MetricBenchmark(CamelModel):
    metric: str
    target_value: float | None = None
    competitor_median: float
    competitor_avg: float
    competitor_min: float
    competitor_max: float
    delta_vs_median: float | None = None
    status: Literal["below_benchmark", "on_par", "above_benchmark", "benchmark_only"]


class TopicCluster(CamelModel):
    topic: str
    representative_heading: str
    heading_level: int = 2
    competitor_coverage: int
    total_competitors: int
    coverage_pct: float
    covered_by_target: bool = False
    example_headings: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)


class KeywordGapItem(CamelModel):
    term: str
    ngram_size: int
    competitor_doc_freq: int
    total_competitors: int
    coverage_pct: float
    competitor_median_count: float
    target_count: int = 0
    in_competitor_headings: bool = False
    gap_score: float
    status: Literal["missing", "underused", "benchmark_core"]


class SchemaGapItem(CamelModel):
    schema_type: str
    competitor_count: int
    total_competitors: int
    adoption_pct: float
    present_on_target: bool = False


class PriorityAction(CamelModel):
    priority: Literal["high", "medium", "low"]
    category: Literal[
        "content_depth",
        "subtopics",
        "keywords",
        "schema",
        "formatting",
        "geo",
        "links",
        "technical_seo",
    ]
    title: str
    recommendation: str


class GeoCompetitorRow(CamelModel):
    role: Literal["target", "competitor"]
    url: str
    geo_score: int
    llms_txt_found: bool = False
    llms_full_txt_found: bool = False
    ai_bots_blocked: list[str] = Field(default_factory=list)
    answer_first_intro: bool = False
    has_author_signal: bool = False
    has_date_signal: bool = False
    stat_density_per_1000_words: float = 0.0
    authority_citations_count: int = 0


class GeoGapSummary(CamelModel):
    """Cross-competitor AI Search (GEO) readiness comparison."""

    target_geo_score: int | None = None
    competitor_median_geo_score: float = 0.0
    llms_txt_adoption_pct: float = 0.0
    llms_full_txt_adoption_pct: float = 0.0
    author_signal_adoption_pct: float = 0.0
    date_signal_adoption_pct: float = 0.0
    answer_first_adoption_pct: float = 0.0
    competitor_median_stat_density: float = 0.0
    target_blocked_ai_bots: list[str] = Field(default_factory=list)
    geo_gaps: list[str] = Field(default_factory=list)
    page_matrix: list[GeoCompetitorRow] = Field(default_factory=list)


class SharedExternalDomainGap(CamelModel):
    domain: str
    competitor_count: int
    total_competitors: int
    adoption_pct: float
    is_authority: bool = False
    present_on_target: bool = False
    sample_anchors: list[str] = Field(default_factory=list)


class LinkGapSummary(CamelModel):
    """Cross-competitor internal & external link benchmark and citation gap report."""

    target_internal_links: int | None = None
    competitor_median_internal_links: float = 0.0
    target_unique_internal_urls: int | None = None
    competitor_median_unique_internal_urls: float = 0.0
    target_internal_links_per_1000_words: float | None = None
    competitor_median_internal_links_per_1000_words: float = 0.0
    target_generic_anchor_pct: float | None = None
    competitor_median_generic_anchor_pct: float = 0.0

    target_external_links: int | None = None
    competitor_median_external_links: float = 0.0
    target_unique_external_domains: int | None = None
    competitor_median_unique_external_domains: float = 0.0
    target_external_nofollow_pct: float | None = None
    competitor_median_external_nofollow_pct: float = 0.0
    target_authority_citations: int | None = None
    competitor_median_authority_citations: float = 0.0

    shared_external_domains: list[SharedExternalDomainGap] = Field(default_factory=list)
    common_internal_sections: dict[str, int] = Field(default_factory=dict)
    broken_links_found_total: int = 0
    link_gaps: list[str] = Field(default_factory=list)


class RecommendedOutline(CamelModel):
    recommended_word_count_min: int
    recommended_word_count_max: int
    recommended_h2_count: int
    recommended_schema_types: list[str] = Field(default_factory=list)
    suggested_h2_sections: list[str] = Field(default_factory=list)
    suggested_faq_questions: list[str] = Field(default_factory=list)
    target_format_targets: dict[str, int] = Field(default_factory=dict)


class ContentGapReport(CamelModel):
    """Top-level summary record pushed to Apify Dataset and Key-Value Store."""

    record_type: Literal["summary"] = "summary"
    mode: Literal["gap_analysis", "blueprint"]
    target_url: str | None = None
    target_keyword: str | None = None
    analyzed_competitors: int
    failed_competitors: int
    failed_urls: list[dict[str, str]] = Field(default_factory=list)

    # High-level KPIs (also rendered in Dataset Overview table)
    url: str | None = None
    title: str = ""
    word_count: int | None = None
    h2_count: int | None = None
    internal_link_count: int | None = None
    external_link_count: int | None = None
    table_count: int | None = None
    faq_count: int | None = None
    schema_types: list[str] = Field(default_factory=list)
    technical_seo_score: int | None = None
    geo_readiness_score: int | None = None
    missing_subtopics_count: int = 0
    missing_keywords_count: int = 0
    missing_schemas_count: int = 0

    # Deep gap breakdowns
    benchmarks: list[MetricBenchmark] = Field(default_factory=list)
    missing_subtopics: list[TopicCluster] = Field(default_factory=list)
    all_consensus_subtopics: list[TopicCluster] = Field(default_factory=list)
    keyword_gaps: list[KeywordGapItem] = Field(default_factory=list)
    schema_gaps: list[SchemaGapItem] = Field(default_factory=list)
    geo_summary: GeoGapSummary | None = None
    link_summary: LinkGapSummary | None = None
    priority_actions: list[PriorityAction] = Field(default_factory=list)
    recommended_outline: RecommendedOutline
    markdown_brief: str | None = None
