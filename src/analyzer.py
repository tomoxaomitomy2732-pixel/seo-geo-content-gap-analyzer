"""Competitor Content Gap & SEO/GEO Benchmark Analysis Engine."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from statistics import mean, median

from .models import (
    ContentGapReport,
    GeoCompetitorRow,
    GeoGapSummary,
    KeywordGapItem,
    LinkGapSummary,
    MetricBenchmark,
    PageAnalysis,
    PriorityAction,
    RecommendedOutline,
    SchemaGapItem,
    SharedExternalDomainGap,
    TopicCluster,
)

SHORT_KEEP_TOKENS = {
    "ai",
    "bi",
    "db",
    "hr",
    "io",
    "ip",
    "it",
    "js",
    "ml",
    "pr",
    "qa",
    "ui",
    "ux",
    "api",
    "b2b",
    "b2c",
    "cdn",
    "cms",
    "cpc",
    "cpm",
    "crm",
    "css",
    "csv",
    "cta",
    "ctr",
    "dns",
    "dom",
    "erp",
    "faq",
    "geo",
    "gpu",
    "kpi",
    "llm",
    "mcp",
    "nlp",
    "pdf",
    "rag",
    "roi",
    "rss",
    "sdk",
    "sem",
    "seo",
    "sql",
    "ssl",
    "tls",
    "url",
    "vpn",
    "xml",
}

STOPWORDS = {
    "a",
    "about",
    "above",
    "after",
    "again",
    "against",
    "all",
    "also",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "being",
    "below",
    "between",
    "both",
    "but",
    "by",
    "can",
    "cannot",
    "could",
    "did",
    "do",
    "does",
    "doing",
    "done",
    "down",
    "during",
    "each",
    "even",
    "every",
    "few",
    "for",
    "from",
    "further",
    "get",
    "getting",
    "got",
    "had",
    "has",
    "have",
    "having",
    "he",
    "her",
    "here",
    "hers",
    "herself",
    "him",
    "himself",
    "his",
    "how",
    "however",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "itself",
    "just",
    "keep",
    "know",
    "let",
    "like",
    "likely",
    "make",
    "makes",
    "making",
    "many",
    "may",
    "me",
    "might",
    "more",
    "most",
    "much",
    "must",
    "my",
    "myself",
    "need",
    "needs",
    "new",
    "next",
    "no",
    "nor",
    "not",
    "now",
    "of",
    "off",
    "often",
    "on",
    "once",
    "one",
    "only",
    "or",
    "other",
    "our",
    "ours",
    "ourselves",
    "out",
    "over",
    "own",
    "part",
    "per",
    "put",
    "really",
    "right",
    "same",
    "say",
    "see",
    "she",
    "should",
    "since",
    "so",
    "some",
    "still",
    "such",
    "take",
    "than",
    "that",
    "the",
    "their",
    "theirs",
    "them",
    "themselves",
    "then",
    "there",
    "these",
    "they",
    "thing",
    "things",
    "think",
    "this",
    "those",
    "through",
    "time",
    "to",
    "too",
    "two",
    "under",
    "until",
    "up",
    "us",
    "use",
    "used",
    "using",
    "very",
    "want",
    "was",
    "way",
    "ways",
    "we",
    "well",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "whom",
    "why",
    "will",
    "with",
    "within",
    "without",
    "work",
    "works",
    "would",
    "you",
    "your",
    "yours",
    "yourself",
    "yourselves",
}

BOILERPLATE_HEADINGS = {
    "table of contents",
    "contents",
    "conclusion",
    "final thoughts",
    "summary",
    "wrapping up",
    "related posts",
    "related articles",
    "leave a reply",
    "leave a comment",
    "comments",
    "share this",
    "subscribe",
    "newsletter",
    "references",
    "sources",
    "about the author",
    "recent posts",
    "more from",
}

BOILERPLATE_PHRASES = {
    "privacy policy",
    "terms service",
    "terms conditions",
    "cookie policy",
    "all rights reserved",
    "rights reserved",
    "sign up",
    "log in",
    "read more",
    "click here",
    "learn more",
    "table contents",
    "get started",
    "free trial",
    "contact us",
    "about us",
    "leave comment",
    "skip content",
}

# Generic single-word verbs/adjectives filtered from standalone 1-grams (kept inside 2-3 word phrases)
GENERIC_UNIGRAM_NOISE = {
    "able",
    "add",
    "adding",
    "already",
    "always",
    "another",
    "around",
    "available",
    "based",
    "basic",
    "basics",
    "become",
    "best",
    "better",
    "big",
    "build",
    "building",
    "called",
    "change",
    "check",
    "choose",
    "clear",
    "come",
    "common",
    "complete",
    "consider",
    "create",
    "creating",
    "current",
    "day",
    "different",
    "easy",
    "effective",
    "end",
    "ensure",
    "every",
    "example",
    "examples",
    "fast",
    "find",
    "finding",
    "first",
    "focus",
    "follow",
    "following",
    "free",
    "full",
    "give",
    "gives",
    "good",
    "great",
    "grow",
    "guide",
    "help",
    "helpful",
    "helps",
    "high",
    "higher",
    "important",
    "improve",
    "improving",
    "include",
    "includes",
    "including",
    "increase",
    "key",
    "large",
    "learn",
    "learning",
    "less",
    "level",
    "list",
    "long",
    "look",
    "looking",
    "lot",
    "low",
    "lower",
    "main",
    "major",
    "means",
    "might",
    "much",
    "need",
    "needed",
    "number",
    "offer",
    "often",
    "open",
    "order",
    "overview",
    "people",
    "place",
    "point",
    "possible",
    "provide",
    "provides",
    "quick",
    "read",
    "real",
    "relevant",
    "result",
    "results",
    "run",
    "running",
    "several",
    "share",
    "short",
    "show",
    "shows",
    "simple",
    "single",
    "small",
    "specific",
    "start",
    "starting",
    "step",
    "steps",
    "strong",
    "sure",
    "system",
    "things",
    "tip",
    "tips",
    "today",
    "top",
    "try",
    "type",
    "types",
    "understand",
    "understanding",
    "update",
    "useful",
    "users",
    "various",
    "want",
    "well",
    "without",
    "working",
    "write",
    "writing",
    "year",
    "years",
}

LEADING_NUMBER_RE = re.compile(
    r"^(?:step\s*\d+[:.\-\s]+|\d+[.)\-:\s]+|part\s*\d+[:.\-\s]+)", re.IGNORECASE
)
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}|[\u4e00-\u9fff]{2,}")


def _normalize_heading_text(text: str) -> str:
    cleaned = LEADING_NUMBER_RE.sub("", text.strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" :|-—–")
    return cleaned


def _tokenize_content(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(text.lower()):
        tok = raw.strip(".-")
        if not tok or tok.isdigit():
            continue
        if tok in STOPWORDS:
            continue
        if len(tok) < 3 and tok not in SHORT_KEEP_TOKENS and not ("\u4e00" <= tok[0] <= "\u9fff"):
            continue
        tokens.append(tok)
    return tokens


def _heading_token_set(text: str) -> set[str]:
    return set(_tokenize_content(_normalize_heading_text(text)))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _compute_benchmarks(
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
) -> list[MetricBenchmark]:
    metric_specs: list[tuple[str, str]] = [
        ("wordCount", "word_count"),
        ("h2Count", "h2_count"),
        ("h3Count", "h3_count"),
        ("tableCount", "table_count"),
        ("listCount", "list_count"),
        ("faqCount", "faq_count"),
        ("schemaCount", "schema_types"),
        ("internalLinkCount", "internal_link_count"),
        ("externalLinkCount", "external_link_count"),
        ("technicalSeoScore", "technical_seo_score"),
        ("geoReadinessScore", "geo_readiness_score"),
    ]

    def _val(page: PageAnalysis, attr: str) -> float:
        raw = getattr(page, attr)
        return float(len(raw)) if isinstance(raw, list) else float(raw)

    benchmarks: list[MetricBenchmark] = []
    for label, attr in metric_specs:
        values = [_val(p, attr) for p in competitors]
        comp_med = round(float(median(values)), 1)
        comp_avg = round(float(mean(values)), 1)
        comp_min = round(float(min(values)), 1)
        comp_max = round(float(max(values)), 1)

        if target is None:
            benchmarks.append(
                MetricBenchmark(
                    metric=label,
                    target_value=None,
                    competitor_median=comp_med,
                    competitor_avg=comp_avg,
                    competitor_min=comp_min,
                    competitor_max=comp_max,
                    delta_vs_median=None,
                    status="benchmark_only",
                )
            )
        else:
            t_val = round(_val(target, attr), 1)
            delta = round(t_val - comp_med, 1)
            if comp_med == 0:
                status = "above_benchmark" if t_val > 0 else "on_par"
            elif t_val < comp_med * 0.85:
                status = "below_benchmark"
            elif t_val > comp_med * 1.15:
                status = "above_benchmark"
            else:
                status = "on_par"
            benchmarks.append(
                MetricBenchmark(
                    metric=label,
                    target_value=t_val,
                    competitor_median=comp_med,
                    competitor_avg=comp_avg,
                    competitor_min=comp_min,
                    competitor_max=comp_max,
                    delta_vs_median=delta,
                    status=status,
                )
            )

    return benchmarks


def _cluster_competitor_subtopics(
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
) -> tuple[list[TopicCluster], list[TopicCluster]]:
    """Cluster H2/H3 headings across competitors and detect subtopics missing on target."""
    clusters: list[dict] = []

    for comp in competitors:
        seen_clusters_for_comp: set[int] = set()
        for heading in comp.headings:
            if heading.level not in (2, 3):
                continue
            normalized = _normalize_heading_text(heading.text)
            if not normalized or normalized.lower() in BOILERPLATE_HEADINGS:
                continue
            tokens = _heading_token_set(normalized)
            if not tokens:
                continue

            best_idx: int | None = None
            best_sim = 0.0
            for idx, cluster in enumerate(clusters):
                sim = _jaccard(tokens, cluster["tokens"])
                # Also merge if one meaningful multi-token heading is contained in another
                subset_match = (
                    min(len(tokens), len(cluster["tokens"])) >= 2
                    and (tokens.issubset(cluster["tokens"]) or cluster["tokens"].issubset(tokens))
                )
                effective_sim = max(sim, 0.65 if subset_match else 0.0)
                if effective_sim >= 0.45 and effective_sim > best_sim:
                    best_sim = effective_sim
                    best_idx = idx

            if best_idx is not None:
                cluster = clusters[best_idx]
                if best_idx not in seen_clusters_for_comp:
                    cluster["urls"].append(comp.url)
                    seen_clusters_for_comp.add(best_idx)
                if normalized not in cluster["examples"]:
                    cluster["examples"].append(normalized)
                cluster["levels"].append(heading.level)
                cluster["token_counts"].update(tokens)
            else:
                new_idx = len(clusters)
                clusters.append(
                    {
                        "tokens": set(tokens),
                        "token_counts": Counter(tokens),
                        "examples": [normalized],
                        "urls": [comp.url],
                        "levels": [heading.level],
                    }
                )
                seen_clusters_for_comp.add(new_idx)

    # Prepare target heading token sets and lowercase text for coverage checks
    target_heading_sets: list[set[str]] = []
    target_body_tokens: set[str] = set()
    if target is not None:
        target_heading_sets = [
            _heading_token_set(h.text)
            for h in target.headings
            if h.level in (1, 2, 3, 4)
        ]
        target_body_tokens = set(_tokenize_content(target.main_text))

    total_comps = len(competitors)
    all_clusters: list[TopicCluster] = []

    for cluster in clusters:
        coverage = len(cluster["urls"])
        coverage_pct = round((coverage / total_comps) * 100.0, 1)

        # Representative heading: prefer concise clear heading among examples
        rep = min(cluster["examples"], key=lambda s: (abs(len(s) - 36), len(s)))
        core_tokens = {
            tok for tok, _ in cluster["token_counts"].most_common(4)
        }
        topic_label = " ".join(tok for tok, _ in cluster["token_counts"].most_common(3))
        dominant_level = 2 if cluster["levels"].count(2) >= cluster["levels"].count(3) else 3

        covered = False
        if target is not None:
            for t_set in target_heading_sets:
                if _jaccard(core_tokens, t_set) >= 0.40 or (
                    len(core_tokens) >= 2 and core_tokens.issubset(t_set)
                ):
                    covered = True
                    break
            # Fallback: if multi-word topic appears verbatim in target headings
            if not covered:
                rep_lower = rep.lower()
                if any(rep_lower in h.text.lower() for h in target.headings):
                    covered = True
            # Secondary check: if every core token (>=2) is well represented in target body AND at least one in headings
            if not covered and len(core_tokens) >= 2:
                in_any_heading = any(core_tokens & t_set for t_set in target_heading_sets)
                if in_any_heading and core_tokens.issubset(target_body_tokens):
                    covered = True

        all_clusters.append(
            TopicCluster(
                topic=topic_label,
                representative_heading=rep,
                heading_level=dominant_level,
                competitor_coverage=coverage,
                total_competitors=total_comps,
                coverage_pct=coverage_pct,
                covered_by_target=covered,
                example_headings=cluster["examples"][:5],
                source_urls=cluster["urls"][:5],
            )
        )

    # Sort by coverage desc, H2 before H3, then representative length
    all_clusters.sort(
        key=lambda c: (-c.competitor_coverage, c.heading_level, len(c.representative_heading))
    )

    min_consensus = 2 if total_comps >= 3 else 1
    consensus_clusters = [c for c in all_clusters if c.competitor_coverage >= min_consensus][:25]
    if not consensus_clusters:
        consensus_clusters = all_clusters[:15]

    if target is not None:
        missing = [c for c in consensus_clusters if not c.covered_by_target]
    else:
        missing = list(consensus_clusters)

    return missing, consensus_clusters


def _extract_ngrams(tokens: list[str], n: int) -> Counter[str]:
    counts: Counter[str] = Counter()
    if len(tokens) < n:
        return counts
    for i in range(len(tokens) - n + 1):
        gram = " ".join(tokens[i : i + n])
        if gram in BOILERPLATE_PHRASES:
            continue
        # Avoid degenerate repeated tokens like "seo seo"
        if n > 1 and len(set(tokens[i : i + n])) == 1:
            continue
        counts[gram] += 1
    return counts


def _analyze_keyword_gaps(
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
    *,
    limit: int = 30,
) -> list[KeywordGapItem]:
    """Identify high-consensus competitor 1-3 gram keywords/entities missing or underused on target."""
    total_comps = len(competitors)
    doc_freq: Counter[str] = Counter()
    per_doc_counts: dict[str, list[int]] = defaultdict(list)
    heading_presence: set[str] = set()

    for comp in competitors:
        body_tokens = _tokenize_content(f"{comp.title} {comp.main_text}")
        heading_text = " ".join([comp.title] + [h.text for h in comp.headings])
        heading_tokens = _tokenize_content(heading_text)

        page_counts: Counter[str] = Counter()
        page_heading_grams: set[str] = set()
        for n in (1, 2, 3):
            page_counts.update(_extract_ngrams(body_tokens, n))
            page_heading_grams.update(_extract_ngrams(heading_tokens, n).keys())

        for term, cnt in page_counts.items():
            doc_freq[term] += 1
            per_doc_counts[term].append(cnt)
        heading_presence.update(page_heading_grams)

    target_counts: Counter[str] = Counter()
    if target is not None:
        t_tokens = _tokenize_content(f"{target.title} {target.main_text}")
        for n in (1, 2, 3):
            target_counts.update(_extract_ngrams(t_tokens, n))

    min_df = 2 if total_comps >= 3 else 1
    candidates: list[KeywordGapItem] = []

    for term, df in doc_freq.items():
        if df < min_df:
            continue
        ngram_size = len(term.split())
        if ngram_size == 1 and term in GENERIC_UNIGRAM_NOISE:
            continue
        counts = per_doc_counts[term]
        # Require meaningful frequency for unigrams to filter one-off noise
        comp_med = round(float(median(counts)), 1)
        if ngram_size == 1 and comp_med < 2 and term not in heading_presence:
            continue

        coverage_pct = round((df / total_comps) * 100.0, 1)
        in_headings = term in heading_presence
        t_cnt = int(target_counts.get(term, 0)) if target is not None else 0

        if target is None:
            status = "benchmark_core"
        elif t_cnt == 0:
            status = "missing"
        elif comp_med >= 3 and t_cnt < comp_med * 0.5:
            status = "underused"
        else:
            continue

        # Score favors broad competitor consensus, heading appearance, and multi-word phrases
        gap_score = round(
            coverage_pct
            * (1.0 + math.log1p(comp_med))
            * (1.35 if in_headings else 1.0)
            * (1.25 if ngram_size == 2 else (1.35 if ngram_size == 3 else 1.0))
            * (1.15 if status == "missing" else 1.0),
            2,
        )

        candidates.append(
            KeywordGapItem(
                term=term,
                ngram_size=ngram_size,
                competitor_doc_freq=df,
                total_competitors=total_comps,
                coverage_pct=coverage_pct,
                competitor_median_count=comp_med,
                target_count=t_cnt,
                in_competitor_headings=in_headings,
                gap_score=gap_score,
                status=status,
            )
        )

    candidates.sort(key=lambda item: (-item.gap_score, -item.competitor_doc_freq, item.term))

    # Light deduplication: skip unigram if already represented by a higher-ranked phrase with same df
    selected: list[KeywordGapItem] = []
    seen_phrase_tokens: dict[str, int] = {}
    for item in candidates:
        if len(selected) >= limit:
            break
        if (
            item.ngram_size == 1
            and item.term in seen_phrase_tokens
            and item.competitor_doc_freq <= seen_phrase_tokens[item.term]
        ):
            continue
        selected.append(item)
        if item.ngram_size >= 2:
            for tok in item.term.split():
                seen_phrase_tokens[tok] = max(seen_phrase_tokens.get(tok, 0), item.competitor_doc_freq)

    return selected


def _analyze_schema_gaps(
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
) -> list[SchemaGapItem]:
    total_comps = len(competitors)
    schema_counter: Counter[str] = Counter()
    for comp in competitors:
        for st in set(comp.schema_types):
            schema_counter[st] += 1

    target_schemas = set(target.schema_types) if target is not None else set()

    items: list[SchemaGapItem] = []
    for schema_type, count in schema_counter.most_common():
        items.append(
            SchemaGapItem(
                schema_type=schema_type,
                competitor_count=count,
                total_competitors=total_comps,
                adoption_pct=round((count / total_comps) * 100.0, 1),
                present_on_target=schema_type in target_schemas,
            )
        )
    return items


def _analyze_geo_gaps(
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
) -> GeoGapSummary:
    """Build cross-competitor AI Search (GEO) readiness comparison matrix and gaps."""
    total_comps = len(competitors)
    comp_geo_scores = [c.geo_readiness_score for c in competitors]
    comp_stat_densities = [c.geo_analysis.stat_density_per_1000_words for c in competitors]

    llms_count = sum(
        1 for c in competitors if c.geo_site_signals and c.geo_site_signals.llms_txt_found
    )
    llms_full_count = sum(
        1 for c in competitors if c.geo_site_signals and c.geo_site_signals.llms_full_txt_found
    )
    author_count = sum(1 for c in competitors if c.geo_analysis.has_author_signal)
    date_count = sum(
        1
        for c in competitors
        if c.geo_analysis.published_date or c.geo_analysis.modified_date
    )
    answer_first_count = sum(1 for c in competitors if c.geo_analysis.answer_first_intro)

    def _pct(n: int) -> float:
        return round((n / total_comps) * 100.0, 1) if total_comps else 0.0

    def _to_row(page: PageAnalysis) -> GeoCompetitorRow:
        gs = page.geo_site_signals
        ga = page.geo_analysis
        return GeoCompetitorRow(
            role=page.role,
            url=page.url,
            geo_score=page.geo_readiness_score,
            llms_txt_found=bool(gs and gs.llms_txt_found),
            llms_full_txt_found=bool(gs and gs.llms_full_txt_found),
            ai_bots_blocked=list(gs.ai_bots_blocked) if gs else [],
            answer_first_intro=ga.answer_first_intro,
            has_author_signal=ga.has_author_signal,
            has_date_signal=bool(ga.published_date or ga.modified_date),
            stat_density_per_1000_words=ga.stat_density_per_1000_words,
            authority_citations_count=ga.authority_citations_count,
        )

    matrix: list[GeoCompetitorRow] = []
    if target is not None:
        matrix.append(_to_row(target))
    matrix.extend(_to_row(c) for c in competitors)

    med_geo = round(float(median(comp_geo_scores)), 1)
    med_stat = round(float(median(comp_stat_densities)), 1)
    target_blocked = (
        list(target.geo_site_signals.ai_bots_blocked)
        if target and target.geo_site_signals
        else []
    )

    geo_gaps: list[str] = []
    if target is not None:
        ga = target.geo_analysis
        gs = target.geo_site_signals
        if target_blocked:
            geo_gaps.append(
                f"robots.txt blocks AI crawlers ({', '.join(target_blocked)}); unblock search-focused bots for AI search citations"
            )
        if gs and not gs.llms_txt_found:
            geo_gaps.append(
                f"Domain lacks /llms.txt (competitor adoption: {_pct(llms_count):.0f}%)"
            )
        if not ga.has_author_signal and _pct(author_count) >= 50.0:
            geo_gaps.append(
                f"Missing explicit author E-E-A-T signal ({_pct(author_count):.0f}% of competitors expose author metadata)"
            )
        if not (ga.published_date or ga.modified_date) and _pct(date_count) >= 50.0:
            geo_gaps.append(
                f"Missing published/modified date signal ({_pct(date_count):.0f}% of competitors expose freshness dates)"
            )
        if not ga.answer_first_intro and _pct(answer_first_count) >= 50.0:
            geo_gaps.append(
                "Opening paragraph is not answer-first; add a concise 40–75 word direct definition/summary lead for LLM extraction"
            )
        if med_stat >= 3.0 and ga.stat_density_per_1000_words < med_stat * 0.6:
            geo_gaps.append(
                f"Lower factual/stat density ({ga.stat_density_per_1000_words}/1k words vs competitor median {med_stat}/1k words)"
            )

    return GeoGapSummary(
        target_geo_score=target.geo_readiness_score if target else None,
        competitor_median_geo_score=med_geo,
        llms_txt_adoption_pct=_pct(llms_count),
        llms_full_txt_adoption_pct=_pct(llms_full_count),
        author_signal_adoption_pct=_pct(author_count),
        date_signal_adoption_pct=_pct(date_count),
        answer_first_adoption_pct=_pct(answer_first_count),
        competitor_median_stat_density=med_stat,
        target_blocked_ai_bots=target_blocked,
        geo_gaps=geo_gaps,
        page_matrix=matrix,
    )


def _analyze_link_gaps(
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
) -> LinkGapSummary:
    """Compare internal/external link density, anchor quality, and shared external citations."""
    total_comps = len(competitors)

    def _med(vals: list[float]) -> float:
        return round(float(median(vals)), 1) if vals else 0.0

    comp_int = [float(c.link_analysis.internal_link_count) for c in competitors]
    comp_uniq_int = [float(c.link_analysis.unique_internal_urls_count) for c in competitors]
    comp_int_1k = [float(c.link_analysis.internal_links_per_1000_words) for c in competitors]
    comp_gen_pct = [float(c.link_analysis.generic_anchor_pct) for c in competitors]
    comp_ext = [float(c.link_analysis.external_link_count) for c in competitors]
    comp_uniq_ext = [float(c.link_analysis.unique_external_domains_count) for c in competitors]
    comp_nf_pct = [float(c.link_analysis.external_nofollow_pct) for c in competitors]
    comp_auth = [float(c.link_analysis.authority_citation_count) for c in competitors]

    # Aggregate external domains cited across competitors
    domain_comp_count: Counter[str] = Counter()
    domain_is_auth: dict[str, bool] = {}
    domain_anchors: dict[str, list[str]] = defaultdict(list)

    for comp in competitors:
        seen_in_comp: set[str] = set()
        for dstat in comp.link_analysis.top_external_domains:
            if dstat.domain not in seen_in_comp:
                seen_in_comp.add(dstat.domain)
                domain_comp_count[dstat.domain] += 1
            domain_is_auth[dstat.domain] = dstat.is_authority
            for anch in dstat.sample_anchors:
                if anch not in domain_anchors[dstat.domain] and len(domain_anchors[dstat.domain]) < 3:
                    domain_anchors[dstat.domain].append(anch)

    target_ext_domains = (
        {d.domain for d in target.link_analysis.top_external_domains}
        if target is not None
        else set()
    )

    shared_domains: list[SharedExternalDomainGap] = []
    for dom, cnt in domain_comp_count.most_common(15):
        if total_comps >= 3 and cnt < 2 and not domain_is_auth.get(dom, False):
            continue
        shared_domains.append(
            SharedExternalDomainGap(
                domain=dom,
                competitor_count=cnt,
                total_competitors=total_comps,
                adoption_pct=round((cnt / total_comps) * 100.0, 1),
                is_authority=domain_is_auth.get(dom, False),
                present_on_target=dom in target_ext_domains,
                sample_anchors=domain_anchors.get(dom, []),
            )
        )
    shared_domains.sort(
        key=lambda d: (-d.competitor_count, not d.is_authority, d.present_on_target, d.domain)
    )

    # Aggregate competitor internal section prefixes (e.g. /blog/, /learn/, /docs/)
    section_counter: Counter[str] = Counter()
    for comp in competitors:
        for prefix, cnt in comp.link_analysis.internal_section_prefixes.items():
            section_counter[prefix] += cnt

    all_pages = ([target] if target else []) + competitors
    broken_total = sum(len(p.link_analysis.broken_links) for p in all_pages)

    med_int_1k = _med(comp_int_1k)
    med_uniq_int = _med(comp_uniq_int)
    med_uniq_ext = _med(comp_uniq_ext)
    med_auth = _med(comp_auth)

    link_gaps: list[str] = []
    if target is not None:
        tla = target.link_analysis
        if med_uniq_int >= 5 and tla.unique_internal_urls_count < med_uniq_int * 0.65:
            link_gaps.append(
                f"Under-linked internally: {tla.unique_internal_urls_count} unique internal URLs vs competitor median {med_uniq_int:.0f}"
            )
        if med_int_1k >= 4.0 and tla.internal_links_per_1000_words < med_int_1k * 0.6:
            link_gaps.append(
                f"Low internal link density ({tla.internal_links_per_1000_words}/1k words vs competitor median {med_int_1k}/1k words)"
            )
        if tla.generic_anchor_pct >= 20.0:
            link_gaps.append(
                f"High generic/empty anchor text ratio ({tla.generic_anchor_pct:.0f}%): replace generic anchors with keyword-rich descriptive text"
            )
        if med_uniq_ext >= 2 and tla.unique_external_domains_count == 0:
            link_gaps.append(
                f"No external source citations found (competitor median: {med_uniq_ext:.0f} unique external domains)"
            )
        missing_shared_auth = [
            d.domain for d in shared_domains if not d.present_on_target and d.competitor_count >= 2
        ]
        if missing_shared_auth:
            link_gaps.append(
                f"Competitors commonly cite external domain(s) missing on your page: {', '.join(missing_shared_auth[:5])}"
            )
        if tla.broken_links:
            link_gaps.append(
                f"Target page has {len(tla.broken_links)} broken link(s) in sampled links"
            )

    return LinkGapSummary(
        target_internal_links=target.link_analysis.internal_link_count if target else None,
        competitor_median_internal_links=_med(comp_int),
        target_unique_internal_urls=target.link_analysis.unique_internal_urls_count if target else None,
        competitor_median_unique_internal_urls=med_uniq_int,
        target_internal_links_per_1000_words=target.link_analysis.internal_links_per_1000_words
        if target
        else None,
        competitor_median_internal_links_per_1000_words=med_int_1k,
        target_generic_anchor_pct=target.link_analysis.generic_anchor_pct if target else None,
        competitor_median_generic_anchor_pct=_med(comp_gen_pct),
        target_external_links=target.link_analysis.external_link_count if target else None,
        competitor_median_external_links=_med(comp_ext),
        target_unique_external_domains=target.link_analysis.unique_external_domains_count
        if target
        else None,
        competitor_median_unique_external_domains=med_uniq_ext,
        target_external_nofollow_pct=target.link_analysis.external_nofollow_pct if target else None,
        competitor_median_external_nofollow_pct=_med(comp_nf_pct),
        target_authority_citations=target.link_analysis.authority_citation_count if target else None,
        competitor_median_authority_citations=med_auth,
        shared_external_domains=shared_domains[:10],
        common_internal_sections=dict(section_counter.most_common(8)),
        broken_links_found_total=broken_total,
        link_gaps=link_gaps,
    )


def _build_recommended_outline(
    benchmarks: list[MetricBenchmark],
    consensus_subtopics: list[TopicCluster],
    schema_gaps: list[SchemaGapItem],
    competitors: list[PageAnalysis],
) -> RecommendedOutline:
    bm_map = {b.metric: b for b in benchmarks}
    med_words = int(bm_map["wordCount"].competitor_median) if "wordCount" in bm_map else 1200
    rec_min = max(600, int(round(med_words * 0.9 / 50.0) * 50))
    rec_max = max(rec_min + 300, int(round(med_words * 1.2 / 50.0) * 50))
    rec_h2 = max(3, round(bm_map["h2Count"].competitor_median)) if "h2Count" in bm_map else 5

    rec_schemas = [s.schema_type for s in schema_gaps if s.adoption_pct >= 30.0][:6]
    if not rec_schemas:
        rec_schemas = [s.schema_type for s in schema_gaps[:4]]

    suggested_h2 = [c.representative_heading for c in consensus_subtopics[:10]]

    # Deduplicate competitor question headings semantically (Jaccard >= 0.60)
    seen_q_tokens: list[set[str]] = []
    suggested_faqs: list[str] = []
    for comp in competitors:
        for q in comp.question_headings:
            q_tokens = set(_tokenize_content(q))
            if not q_tokens:
                continue
            is_dup = any(_jaccard(q_tokens, prev) >= 0.60 for prev in seen_q_tokens)
            if not is_dup:
                seen_q_tokens.append(q_tokens)
                suggested_faqs.append(q if q.endswith("?") else f"{q}?")
            if len(suggested_faqs) >= 8:
                break
        if len(suggested_faqs) >= 8:
            break

    format_targets = {
        "tables": max(0, round(bm_map["tableCount"].competitor_median))
        if "tableCount" in bm_map
        else 0,
        "lists": max(1, round(bm_map["listCount"].competitor_median))
        if "listCount" in bm_map
        else 2,
        "faqs": max(0, round(bm_map["faqCount"].competitor_median))
        if "faqCount" in bm_map
        else 0,
        "internalLinks": max(2, round(bm_map["internalLinkCount"].competitor_median))
        if "internalLinkCount" in bm_map
        else 3,
    }

    return RecommendedOutline(
        recommended_word_count_min=rec_min,
        recommended_word_count_max=rec_max,
        recommended_h2_count=rec_h2,
        recommended_schema_types=rec_schemas,
        suggested_h2_sections=suggested_h2,
        suggested_faq_questions=suggested_faqs,
        target_format_targets=format_targets,
    )


def _build_priority_actions(
    target: PageAnalysis | None,
    benchmarks: list[MetricBenchmark],
    missing_subtopics: list[TopicCluster],
    keyword_gaps: list[KeywordGapItem],
    schema_gaps: list[SchemaGapItem],
    geo_summary: GeoGapSummary,
    link_summary: LinkGapSummary,
    target_keyword: str | None,
) -> list[PriorityAction]:
    actions: list[PriorityAction] = []
    bm_map = {b.metric: b for b in benchmarks}

    if target is None:
        # Blueprint mode recommendations
        wc = bm_map["wordCount"]
        actions.append(
            PriorityAction(
                priority="high",
                category="content_depth",
                title="Match or exceed competitor content depth",
                recommendation=(
                    f"Target {int(wc.competitor_median * 0.9)}–{int(wc.competitor_median * 1.2)} words "
                    f"(competitor median: {int(wc.competitor_median)}, range: {int(wc.competitor_min)}–{int(wc.competitor_max)})."
                ),
            )
        )
        if missing_subtopics:
            top_topics = ", ".join(c.representative_heading for c in missing_subtopics[:5])
            actions.append(
                PriorityAction(
                    priority="high",
                    category="subtopics",
                    title="Include high-consensus H2/H3 sections",
                    recommendation=f"Cover these core competitor subtopics: {top_topics}.",
                )
            )
        if schema_gaps:
            top_schemas = ", ".join(s.schema_type for s in schema_gaps[:4])
            actions.append(
                PriorityAction(
                    priority="medium",
                    category="schema",
                    title="Implement consensus Schema.org JSON-LD",
                    recommendation=f"Add structured data types widely adopted by competitors: {top_schemas}.",
                )
            )
        return actions

    # Gap analysis mode recommendations
    wc = bm_map.get("wordCount")
    if wc and wc.status == "below_benchmark":
        diff = int(abs(wc.delta_vs_median or 0))
        actions.append(
            PriorityAction(
                priority="high",
                category="content_depth",
                title="Expand page word count to match SERP benchmark",
                recommendation=(
                    f"Your page has {int(wc.target_value or 0)} words vs competitor median of "
                    f"{int(wc.competitor_median)} words (gap: -{diff} words)."
                ),
            )
        )

    if missing_subtopics:
        top_missing = ", ".join(c.representative_heading for c in missing_subtopics[:5])
        actions.append(
            PriorityAction(
                priority="high",
                category="subtopics",
                title=f"Add {len(missing_subtopics)} missing competitor subtopic(s)",
                recommendation=f"Prioritize adding H2/H3 sections covering: {top_missing}.",
            )
        )

    missing_kws = [k for k in keyword_gaps if k.status == "missing"]
    if missing_kws:
        top_kws = ", ".join(k.term for k in missing_kws[:8])
        actions.append(
            PriorityAction(
                priority="high",
                category="keywords",
                title=f"Close {len(missing_kws)} missing keyword/entity gap(s)",
                recommendation=f"Naturally incorporate high-consensus competitor terms: {top_kws}.",
            )
        )

    missing_schemas = [s for s in schema_gaps if not s.present_on_target and s.adoption_pct >= 30.0]
    if missing_schemas:
        names = ", ".join(f"{s.schema_type} ({s.adoption_pct:.0f}%)" for s in missing_schemas[:5])
        actions.append(
            PriorityAction(
                priority="medium",
                category="schema",
                title="Add missing Schema.org JSON-LD markup",
                recommendation=f"Competitors commonly deploy: {names}.",
            )
        )

    tbl = bm_map.get("tableCount")
    if tbl and tbl.competitor_median >= 1 and (tbl.target_value or 0) == 0:
        actions.append(
            PriorityAction(
                priority="medium",
                category="formatting",
                title="Add structured comparison table(s)",
                recommendation=(
                    f"Competitor median is {tbl.competitor_median:.0f} table(s), while your page has 0. "
                    "Tables improve both featured snippets and LLM citation extractability."
                ),
            )
        )

    faq = bm_map.get("faqCount")
    if faq and faq.competitor_median >= 2 and (faq.target_value or 0) == 0:
        actions.append(
            PriorityAction(
                priority="medium",
                category="formatting",
                title="Add an FAQ section with direct answers",
                recommendation=(
                    f"Competitors average {faq.competitor_avg:.1f} FAQ/question signals; "
                    "adding concise Q&A blocks boosts People Also Ask and AI Search (GEO) visibility."
                ),
            )
        )

    if target.geo_site_signals and target.geo_site_signals.ai_bots_blocked:
        blocked = ", ".join(target.geo_site_signals.ai_bots_blocked)
        actions.append(
            PriorityAction(
                priority="high",
                category="geo",
                title="Review robots.txt AI crawler restrictions",
                recommendation=f"Your domain's robots.txt blocks: {blocked}. Unblock search-oriented bots if you want AI search visibility.",
            )
        )

    other_geo_gaps = [g for g in geo_summary.geo_gaps if not g.startswith("robots.txt blocks")]
    if other_geo_gaps:
        actions.append(
            PriorityAction(
                priority="medium",
                category="geo",
                title="Strengthen AI Search (GEO) citability & E-E-A-T signals",
                recommendation="; ".join(other_geo_gaps[:3]) + ".",
            )
        )

    if link_summary.link_gaps:
        has_broken = bool(target.link_analysis.broken_links)
        actions.append(
            PriorityAction(
                priority="high" if has_broken else "medium",
                category="links",
                title="Optimize internal & external link profile",
                recommendation="; ".join(link_summary.link_gaps[:3]) + ".",
            )
        )

    if target_keyword and target.keyword_presence:
        kp = target.keyword_presence
        missing_spots = []
        if not kp.in_title:
            missing_spots.append("<title>")
        if not kp.in_h1:
            missing_spots.append("H1")
        if not kp.in_first_150_words:
            missing_spots.append("opening 150 words")
        if missing_spots:
            actions.append(
                PriorityAction(
                    priority="medium",
                    category="technical_seo",
                    title=f"Strengthen placement of target keyword '{target_keyword}'",
                    recommendation=f"Add '{target_keyword}' naturally into: {', '.join(missing_spots)}.",
                )
            )

    return actions


def analyze_content_gap(
    *,
    target: PageAnalysis | None,
    competitors: list[PageAnalysis],
    target_keyword: str | None = None,
    top_keywords_limit: int = 30,
) -> ContentGapReport:
    """Run full competitor content gap and SEO/GEO benchmark analysis."""
    successful_competitors = [c for c in competitors if c.fetch_error is None]
    failed_competitors = [c for c in competitors if c.fetch_error is not None]
    failed_urls = [
        {"url": c.url, "role": c.role, "error": c.fetch_error or "Fetch failed"}
        for c in failed_competitors
    ]

    valid_target = target if (target is not None and target.fetch_error is None) else None
    if target is not None and target.fetch_error is not None:
        failed_urls.insert(
            0,
            {"url": target.url, "role": "target", "error": target.fetch_error},
        )

    if not successful_competitors:
        empty_outline = RecommendedOutline(
            recommended_word_count_min=1000,
            recommended_word_count_max=1500,
            recommended_h2_count=5,
        )
        return ContentGapReport(
            mode="gap_analysis" if valid_target else "blueprint",
            target_url=target.url if target else None,
            target_keyword=target_keyword,
            analyzed_competitors=0,
            failed_competitors=len(failed_competitors),
            failed_urls=failed_urls,
            url=target.url if target else None,
            title=valid_target.title if valid_target else "Content Gap Summary (No Competitors Fetched)",
            recommended_outline=empty_outline,
        )

    mode = "gap_analysis" if valid_target is not None else "blueprint"
    benchmarks = _compute_benchmarks(valid_target, successful_competitors)
    missing_subtopics, consensus_subtopics = _cluster_competitor_subtopics(
        valid_target, successful_competitors
    )
    keyword_gaps = _analyze_keyword_gaps(
        valid_target, successful_competitors, limit=top_keywords_limit
    )
    schema_gaps = _analyze_schema_gaps(valid_target, successful_competitors)
    geo_summary = _analyze_geo_gaps(valid_target, successful_competitors)
    link_summary = _analyze_link_gaps(valid_target, successful_competitors)
    outline = _build_recommended_outline(
        benchmarks, consensus_subtopics, schema_gaps, successful_competitors
    )
    actions = _build_priority_actions(
        valid_target,
        benchmarks,
        missing_subtopics,
        keyword_gaps,
        schema_gaps,
        geo_summary,
        link_summary,
        target_keyword,
    )

    missing_schema_count = (
        sum(1 for s in schema_gaps if not s.present_on_target)
        if valid_target is not None
        else len(schema_gaps)
    )
    missing_kw_count = (
        sum(1 for k in keyword_gaps if k.status == "missing")
        if valid_target is not None
        else len(keyword_gaps)
    )

    return ContentGapReport(
        mode=mode,
        target_url=target.url if target else None,
        target_keyword=target_keyword,
        analyzed_competitors=len(successful_competitors),
        failed_competitors=len(failed_competitors),
        failed_urls=failed_urls,
        url=valid_target.url if valid_target else None,
        title=(
            valid_target.title
            if valid_target
            else f"SEO/GEO Content Blueprint ({target_keyword or f'{len(successful_competitors)} Competitors'})"
        ),
        word_count=valid_target.word_count if valid_target else outline.recommended_word_count_min,
        h2_count=valid_target.h2_count if valid_target else outline.recommended_h2_count,
        internal_link_count=(
            valid_target.internal_link_count
            if valid_target
            else round(link_summary.competitor_median_internal_links)
        ),
        external_link_count=(
            valid_target.external_link_count
            if valid_target
            else round(link_summary.competitor_median_external_links)
        ),
        table_count=valid_target.table_count if valid_target else outline.target_format_targets.get("tables"),
        faq_count=valid_target.faq_count if valid_target else outline.target_format_targets.get("faqs"),
        schema_types=valid_target.schema_types if valid_target else outline.recommended_schema_types,
        technical_seo_score=valid_target.technical_seo_score if valid_target else None,
        geo_readiness_score=valid_target.geo_readiness_score if valid_target else None,
        missing_subtopics_count=len(missing_subtopics),
        missing_keywords_count=missing_kw_count,
        missing_schemas_count=missing_schema_count,
        benchmarks=benchmarks,
        missing_subtopics=missing_subtopics,
        all_consensus_subtopics=consensus_subtopics,
        keyword_gaps=keyword_gaps,
        schema_gaps=schema_gaps,
        geo_summary=geo_summary,
        link_summary=link_summary,
        priority_actions=actions,
        recommended_outline=outline,
    )
