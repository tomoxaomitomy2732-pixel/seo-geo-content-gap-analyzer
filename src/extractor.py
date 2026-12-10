"""Fast HTML parser extracting technical SEO, content structure, GEO readiness, and link intelligence."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from typing import Any, Literal
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag

from .fetcher import FetchedPage
from .models import (
    DomainLinkStat,
    GeoScoreBreakdown,
    GeoSiteSignals,
    HeadingItem,
    KeywordPresence,
    LinkSample,
    PageAnalysis,
    PageGeoAnalysis,
    PageLinkAnalysis,
)

NOISE_TAGS = [
    "script",
    "style",
    "noscript",
    "svg",
    "iframe",
    "canvas",
    "template",
    "button",
    "form",
]
BOILERPLATE_TAGS = ["nav", "header", "footer", "aside"]
BOILERPLATE_CLASS_RE = re.compile(
    r"(cookie|consent|popup|modal|sidebar|breadcrumb|newsletter|share|social|comment|footer|navbar|menu)",
    re.IGNORECASE,
)

QUESTION_START_RE = re.compile(
    r"^(what|how|why|when|where|who|which|can|does|do|is|are|should|will)\b",
    re.IGNORECASE,
)
ANSWER_FIRST_RE = re.compile(
    r"\b(is a|is an|is the|refers to|means|defined as|helps you|in short|tl;dr|summary:)\b",
    re.IGNORECASE,
)
STAT_MENTION_RE = re.compile(
    r"(\b\d+(?:\.\d+)?\s?%|\$\d[\d,]*(?:\.\d+)?[kKmMbB]?|\b\d+(?:\.\d+)?x\b|\b20[12]\d\b)"
)
WORD_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*|[\u4e00-\u9fff]")

GENERIC_ANCHORS = {
    "here",
    "click here",
    "read more",
    "learn more",
    "more",
    "this",
    "link",
    "this link",
    "this page",
    "this article",
    "this post",
    "this guide",
    "website",
    "site",
    "source",
    "details",
    "view more",
    "see more",
    "continue reading",
    "check it out",
    "visit",
    "download",
    "info",
}

AUTHORITY_DOMAINS = {
    "wikipedia.org",
    "developers.google.com",
    "support.google.com",
    "search.google.com",
    "schema.org",
    "w3.org",
    "ietf.org",
    "developer.mozilla.org",
    "web.dev",
    "github.com",
    "arxiv.org",
    "nature.com",
    "sciencedirect.com",
    "pubmed.ncbi.nlm.nih.gov",
    "who.int",
    "oecd.org",
    "worldbank.org",
    "statista.com",
    "hbr.org",
    "nist.gov",
    "owasp.org",
    "rfc-editor.org",
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _count_words(text: str) -> int:
    return len(WORD_TOKEN_RE.findall(text))


def _canonical_host(netloc: str) -> str:
    host = netloc.lower().split(":", 1)[0]
    return host.removeprefix("www.")


def _is_authority_domain(host: str) -> bool:
    clean = _canonical_host(host)
    if clean.endswith((".gov", ".edu", ".gov.uk", ".edu.au", ".ac.uk")):
        return True
    return any(clean == dom or clean.endswith(f".{dom}") for dom in AUTHORITY_DOMAINS)


def _normalize_url_for_compare(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{path}"


def _extract_schema_types_from_obj(obj: Any, found: list[str]) -> None:
    """Extract top-level and @graph Schema.org @types without noisy sub-nodes like Question/ListItem."""
    if isinstance(obj, dict):
        schema_type = obj.get("@type")
        if isinstance(schema_type, str):
            clean = schema_type.split("/")[-1].strip()
            if clean and clean not in found:
                found.append(clean)
        elif isinstance(schema_type, list):
            for item in schema_type:
                if isinstance(item, str):
                    clean = item.split("/")[-1].strip()
                    if clean and clean not in found:
                        found.append(clean)
        graph = obj.get("@graph")
        if isinstance(graph, list):
            for node in graph:
                _extract_schema_types_from_obj(node, found)
    elif isinstance(obj, list):
        for item in obj:
            _extract_schema_types_from_obj(item, found)


def _extract_eeat_from_json_ld(obj: Any, info: dict[str, str | None]) -> None:
    """Extract author name, datePublished, and dateModified from JSON-LD objects."""
    if isinstance(obj, dict):
        if not info.get("published") and isinstance(obj.get("datePublished"), str):
            info["published"] = obj["datePublished"].strip()[:32]
        if not info.get("modified") and isinstance(obj.get("dateModified"), str):
            info["modified"] = obj["dateModified"].strip()[:32]
        if not info.get("author") and "author" in obj:
            author = obj["author"]
            if isinstance(author, str) and author.strip():
                info["author"] = author.strip()[:80]
            elif isinstance(author, dict) and isinstance(author.get("name"), str):
                info["author"] = author["name"].strip()[:80]
            elif isinstance(author, list):
                for entry in author:
                    if isinstance(entry, dict) and isinstance(entry.get("name"), str):
                        info["author"] = entry["name"].strip()[:80]
                        break
                    if isinstance(entry, str) and entry.strip():
                        info["author"] = entry.strip()[:80]
                        break
        for value in obj.values():
            if isinstance(value, (dict, list)):
                _extract_eeat_from_json_ld(value, info)
    elif isinstance(obj, list):
        for item in obj:
            _extract_eeat_from_json_ld(item, info)


def _count_faq_schema_entries(obj: Any) -> int:
    count = 0
    if isinstance(obj, dict):
        t = obj.get("@type")
        is_faq = t == "FAQPage" or (isinstance(t, list) and "FAQPage" in t)
        if is_faq:
            main_entity = obj.get("mainEntity")
            if isinstance(main_entity, list):
                count += len(main_entity)
            elif isinstance(main_entity, dict):
                count += 1
        for value in obj.values():
            count += _count_faq_schema_entries(value)
    elif isinstance(obj, list):
        for item in obj:
            count += _count_faq_schema_entries(item)
    return count


def _extract_json_ld_metadata(soup: BeautifulSoup) -> tuple[list[str], int, dict[str, str | None]]:
    """Return deduplicated Schema.org @types, FAQPage question count, and E-E-A-T info."""
    schema_types: list[str] = []
    faq_schema_questions = 0
    eeat: dict[str, str | None] = {"author": None, "published": None, "modified": None}

    for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.IGNORECASE)}):
        raw = script.string or script.get_text()
        if not raw or not raw.strip():
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue

        _extract_schema_types_from_obj(parsed, schema_types)
        faq_schema_questions += _count_faq_schema_entries(parsed)
        _extract_eeat_from_json_ld(parsed, eeat)

    return schema_types, faq_schema_questions, eeat


def _select_main_container(soup: BeautifulSoup) -> tuple[Tag, bool]:
    """Select the primary content container, preferring semantic <main>/<article>."""
    for tag_name in ("article", "main"):
        candidates = soup.find_all(tag_name)
        best: Tag | None = None
        best_words = 0
        for cand in candidates:
            words = _count_words(cand.get_text(" ", strip=True))
            if words > best_words:
                best = cand
                best_words = words
        if best is not None and best_words >= 80:
            return best, True

    body = soup.body if soup.body is not None else soup
    return body, False


def _clone_and_prune(container: Tag, *, drop_boilerplate: bool) -> BeautifulSoup:
    """Create an isolated copy of container with scripts/noise removed."""
    fragment = BeautifulSoup(str(container), "lxml")
    for tag in fragment.find_all(NOISE_TAGS):
        tag.decompose()

    if drop_boilerplate:
        for tag in fragment.find_all(BOILERPLATE_TAGS):
            tag.decompose()
        for tag in list(fragment.find_all(["div", "section"])):
            if tag.parent is None or tag.name in ("body", "html"):
                continue
            attrs_text = " ".join(
                [
                    " ".join(tag.get("class", [])),
                    str(tag.get("id", "")),
                    str(tag.get("role", "")),
                ]
            )
            if attrs_text and BOILERPLATE_CLASS_RE.search(attrs_text):
                tag_words = _count_words(tag.get_text(" ", strip=True))
                if tag_words < 250:
                    tag.decompose()
    return fragment


def _check_heading_hierarchy(headings: list[HeadingItem]) -> list[str]:
    issues: list[str] = []
    h1s = [h for h in headings if h.level == 1]
    if len(h1s) == 0:
        issues.append("Missing H1 heading")
    elif len(h1s) > 1:
        issues.append(f"Multiple H1 headings found ({len(h1s)})")

    prev_level: int | None = None
    for heading in headings:
        if prev_level is not None and heading.level > prev_level + 1:
            issues.append(
                f"Skipped heading level: H{prev_level} -> H{heading.level} ('{heading.text[:50]}')"
            )
            break
        prev_level = heading.level
    return issues


def _compute_keyword_presence(
    keyword: str,
    *,
    title: str,
    meta_description: str,
    h1_list: list[str],
    main_text: str,
) -> KeywordPresence:
    kw_lower = keyword.lower().strip()
    pattern = re.compile(re.escape(kw_lower), re.IGNORECASE)
    first_150 = " ".join(main_text.split()[:150])

    return KeywordPresence(
        keyword=keyword,
        in_title=bool(pattern.search(title)),
        in_meta_description=bool(pattern.search(meta_description)),
        in_h1=any(pattern.search(h) for h in h1_list),
        in_first_150_words=bool(pattern.search(first_150)),
        total_occurrences=len(pattern.findall(main_text)),
    )


def _extract_link_intelligence(
    clean_fragment: BeautifulSoup,
    *,
    base_url: str,
    word_count: int,
) -> tuple[PageLinkAnalysis, list[tuple[str, Literal["internal", "external"]]]]:
    """Analyze internal/external links, anchor quality, domain distribution, and authority citations."""
    base_host = _canonical_host(urlparse(base_url).netloc)

    internal_count = 0
    external_count = 0
    dofollow_external = 0
    nofollow_external = 0
    sponsored_or_ugc = 0
    generic_anchor_count = 0
    empty_anchor_count = 0

    unique_internal_urls: set[str] = set()
    internal_anchor_counter: Counter[tuple[str, str]] = Counter()
    internal_section_counter: Counter[str] = Counter()

    external_domain_counts: Counter[str] = Counter()
    external_domain_anchors: dict[str, list[str]] = defaultdict(list)
    authority_external_urls: set[str] = set()

    candidate_internal: list[str] = []
    candidate_external: list[str] = []
    seen_candidates: set[str] = set()

    for a_tag in clean_fragment.find_all("a", href=True):
        href = str(a_tag["href"]).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue

        resolved = urljoin(base_url, href)
        parsed = urlparse(resolved)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            continue

        target_host = _canonical_host(parsed.netloc)
        anchor = _clean_text(a_tag.get_text(" ", strip=True))
        if not anchor:
            img = a_tag.find("img", alt=True)
            if img and str(img.get("alt") or "").strip():
                anchor = _clean_text(str(img["alt"]))

        if not anchor:
            empty_anchor_count += 1
        elif anchor.lower().strip(" .!?:") in GENERIC_ANCHORS:
            generic_anchor_count += 1

        clean_url_key = f"{parsed.scheme}://{parsed.netloc}{parsed.path or '/'}"
        is_internal = target_host == base_host or target_host.endswith(f".{base_host}")

        if is_internal:
            internal_count += 1
            unique_internal_urls.add(clean_url_key)
            if anchor and anchor.lower() not in GENERIC_ANCHORS:
                internal_anchor_counter[(anchor[:80], clean_url_key)] += 1

            path_parts = [seg for seg in parsed.path.split("/") if seg]
            prefix = f"/{path_parts[0]}/" if path_parts else "/"
            internal_section_counter[prefix] += 1

            if clean_url_key not in seen_candidates:
                seen_candidates.add(clean_url_key)
                candidate_internal.append(resolved)
        else:
            external_count += 1
            rel = a_tag.get("rel") or []
            rel_tokens = {
                r.lower() for r in (rel if isinstance(rel, list) else str(rel).split())
            }
            if "sponsored" in rel_tokens or "ugc" in rel_tokens:
                sponsored_or_ugc += 1
            if "nofollow" in rel_tokens or "sponsored" in rel_tokens or "ugc" in rel_tokens:
                nofollow_external += 1
            else:
                dofollow_external += 1

            external_domain_counts[target_host] += 1
            if (
                anchor
                and len(external_domain_anchors[target_host]) < 3
                and anchor not in external_domain_anchors[target_host]
            ):
                external_domain_anchors[target_host].append(anchor[:80])

            if _is_authority_domain(target_host):
                authority_external_urls.add(clean_url_key)

            if clean_url_key not in seen_candidates:
                seen_candidates.add(clean_url_key)
                candidate_external.append(resolved)

    total_links = internal_count + external_count
    words_k = max(word_count, 1) / 1000.0
    int_per_1k = round(internal_count / words_k, 1) if word_count > 0 else 0.0
    ext_per_1k = round(external_count / words_k, 1) if word_count > 0 else 0.0
    generic_pct = (
        round(((generic_anchor_count + empty_anchor_count) / total_links) * 100.0, 1)
        if total_links > 0
        else 0.0
    )
    nofollow_pct = (
        round((nofollow_external / external_count) * 100.0, 1) if external_count > 0 else 0.0
    )

    top_internal = [
        LinkSample(anchor=anchor, url=url, count=cnt)
        for (anchor, url), cnt in internal_anchor_counter.most_common(12)
    ]
    top_external = [
        DomainLinkStat(
            domain=dom,
            count=cnt,
            is_authority=_is_authority_domain(dom),
            sample_anchors=external_domain_anchors.get(dom, []),
        )
        for dom, cnt in external_domain_counts.most_common(12)
    ]

    # Build balanced sample of up to 15 links (mix of internal & external) for optional broken-link check
    candidates: list[tuple[str, Literal["internal", "external"]]] = []
    for u in candidate_internal[:8]:
        candidates.append((u, "internal"))
    for u in candidate_external[:7]:
        candidates.append((u, "external"))
    if len(candidates) < 15:
        for u in candidate_internal[8 : 15 - len(candidates) + 8]:
            candidates.append((u, "internal"))

    link_analysis = PageLinkAnalysis(
        internal_link_count=internal_count,
        unique_internal_urls_count=len(unique_internal_urls),
        internal_links_per_1000_words=int_per_1k,
        generic_anchor_count=generic_anchor_count,
        empty_anchor_count=empty_anchor_count,
        generic_anchor_pct=generic_pct,
        top_internal_anchors=top_internal,
        internal_section_prefixes=dict(internal_section_counter.most_common(8)),
        external_link_count=external_count,
        unique_external_domains_count=len(external_domain_counts),
        external_links_per_1000_words=ext_per_1k,
        dofollow_external_count=dofollow_external,
        nofollow_external_count=nofollow_external,
        sponsored_or_ugc_count=sponsored_or_ugc,
        external_nofollow_pct=nofollow_pct,
        authority_citation_count=len(authority_external_urls),
        top_external_domains=top_external,
    )
    return link_analysis, candidates[:15]


def _extract_geo_page_signals(
    soup: BeautifulSoup,
    clean_fragment: BeautifulSoup,
    *,
    paragraphs: list[str],
    main_text: str,
    word_count: int,
    stat_mentions_count: int,
    eeat_json_ld: dict[str, str | None],
    authority_citations_count: int,
) -> PageGeoAnalysis:
    """Extract page-level GEO citability, concise Q&A blocks, and E-E-A-T signals."""
    lead_para = paragraphs[0] if paragraphs else ""
    lead_words = _count_words(lead_para)
    first_120 = " ".join(main_text.split()[:120])
    answer_first = (15 <= lead_words <= 85) or bool(ANSWER_FIRST_RE.search(first_120))

    # Count concise Q&A blocks: question heading followed immediately by a 15-110 word answer paragraph
    concise_qa = len(clean_fragment.find_all("details"))
    for h_tag in clean_fragment.find_all(["h2", "h3", "h4"]):
        h_text = _clean_text(h_tag.get_text(" ", strip=True))
        if h_text.endswith("?") or QUESTION_START_RE.match(h_text):
            nxt = h_tag.find_next_sibling()
            if nxt is not None and nxt.name == "p":
                ans_words = _count_words(nxt.get_text(" ", strip=True))
                if 15 <= ans_words <= 110:
                    concise_qa += 1

    stat_density = (
        round((stat_mentions_count / max(word_count, 1)) * 1000.0, 1) if word_count > 0 else 0.0
    )

    # E-E-A-T: Author & published/modified dates (JSON-LD first, then meta/HTML fallbacks)
    author_name = eeat_json_ld.get("author")
    if not author_name:
        meta_author = soup.find("meta", attrs={"name": re.compile(r"^author$", re.IGNORECASE)})
        if meta_author and meta_author.get("content"):
            author_name = _clean_text(str(meta_author["content"]))[:80]
    if not author_name:
        rel_author = soup.find("a", attrs={"rel": lambda v: v and "author" in [x.lower() for x in (v if isinstance(v, list) else [v])]})
        if rel_author:
            cand = _clean_text(rel_author.get_text(" ", strip=True))
            if cand:
                author_name = cand[:80]

    published_date = eeat_json_ld.get("published")
    if not published_date:
        meta_pub = soup.find(
            "meta", attrs={"property": re.compile(r"published_time|datePublished", re.IGNORECASE)}
        )
        if meta_pub and meta_pub.get("content"):
            published_date = str(meta_pub["content"]).strip()[:32]

    modified_date = eeat_json_ld.get("modified")
    if not modified_date:
        meta_mod = soup.find(
            "meta", attrs={"property": re.compile(r"modified_time|updated_time", re.IGNORECASE)}
        )
        if meta_mod and meta_mod.get("content"):
            modified_date = str(meta_mod["content"]).strip()[:32]

    if not published_date and not modified_date:
        time_tag = soup.find("time", attrs={"datetime": True})
        if time_tag and time_tag.get("datetime"):
            published_date = str(time_tag["datetime"]).strip()[:32]

    return PageGeoAnalysis(
        answer_first_intro=answer_first,
        lead_paragraph_words=lead_words,
        concise_qa_blocks=concise_qa,
        stat_density_per_1000_words=stat_density,
        has_author_signal=bool(author_name),
        author_name=author_name,
        published_date=published_date,
        modified_date=modified_date,
        authority_citations_count=authority_citations_count,
    )


def _score_page(analysis: PageAnalysis) -> tuple[int, int, GeoScoreBreakdown, list[str]]:
    """Compute transparent 0-100 Technical SEO Score and 5-pillar GEO Readiness Score."""
    issues: list[str] = []
    seo_score = 0

    # 1. Title (15 pts)
    if 30 <= analysis.title_length <= 65:
        seo_score += 15
    elif analysis.title_length > 0:
        seo_score += 8
        issues.append(
            f"Title length ({analysis.title_length} chars) outside ideal 30-65 char window"
        )
    else:
        issues.append("Missing <title> tag")

    # 2. Meta description (15 pts)
    if 100 <= analysis.meta_description_length <= 165:
        seo_score += 15
    elif analysis.meta_description_length > 0:
        seo_score += 8
        issues.append(
            f"Meta description length ({analysis.meta_description_length} chars) outside ideal 100-165 chars"
        )
    else:
        issues.append("Missing meta description")

    # 3. Single H1 & clean heading hierarchy (15 pts)
    if analysis.h1_count == 1 and not analysis.heading_hierarchy_issues:
        seo_score += 15
    elif analysis.h1_count >= 1:
        seo_score += 7
    issues.extend(analysis.heading_hierarchy_issues)

    # 4. Canonical & viewport & lang (15 pts)
    if analysis.canonical_url:
        seo_score += 8
    else:
        issues.append("Missing canonical link tag")
    if analysis.has_viewport:
        seo_score += 4
    if analysis.html_lang:
        seo_score += 3

    # 5. Structured data (15 pts)
    if analysis.schema_types:
        seo_score += 15
    else:
        issues.append("No Schema.org JSON-LD structured data detected")

    # 6. Content depth & subheadings (15 pts)
    if analysis.word_count >= 600 and analysis.h2_count >= 2:
        seo_score += 15
    elif analysis.word_count >= 300:
        seo_score += 8
    else:
        issues.append(f"Thin content detected ({analysis.word_count} words)")

    # 7. Image alt coverage (10 pts)
    if analysis.image_count == 0 or analysis.image_alt_coverage_pct >= 90:
        seo_score += 10
    elif analysis.image_alt_coverage_pct >= 60:
        seo_score += 5
        issues.append(
            f"{analysis.images_missing_alt}/{analysis.image_count} images missing alt text"
        )
    else:
        issues.append(f"Low image alt coverage ({analysis.image_alt_coverage_pct:.0f}%)")

    # Link quality diagnostic warnings
    la = analysis.link_analysis
    if la.generic_anchor_pct >= 25.0 and (la.internal_link_count + la.external_link_count) >= 4:
        issues.append(
            f"High generic/empty anchor ratio ({la.generic_anchor_pct:.0f}%): replace 'read more'/'click here' with descriptive anchors"
        )
    if la.internal_link_count == 0 and analysis.word_count >= 300:
        issues.append("No internal links found inside main content")

    # --- 5-Pillar GEO Readiness Score (0-100) ---
    ga = analysis.geo_analysis

    # Pillar 1: Crawlability (max 25)
    crawl_pts = 0
    discovery_pts = 0
    if analysis.geo_site_signals is not None:
        blocked = analysis.geo_site_signals.ai_bots_blocked
        key_bots = {"GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot"}
        blocked_key = [b for b in blocked if b in key_bots]
        if not blocked_key:
            crawl_pts = 25
        elif len(blocked_key) == 1:
            crawl_pts = 15
            issues.append(f"robots.txt blocks key AI crawler: {', '.join(blocked_key)}")
        else:
            crawl_pts = 5
            issues.append(f"robots.txt blocks multiple AI crawlers: {', '.join(blocked_key)}")

        # Pillar 2: Discovery files (max 10)
        if analysis.geo_site_signals.llms_txt_found:
            discovery_pts += 6
        else:
            issues.append("No /llms.txt found on domain (emerging AI discovery signal)")
        if analysis.geo_site_signals.llms_full_txt_found:
            discovery_pts += 2
        if analysis.geo_site_signals.sitemaps:
            discovery_pts += 2
    else:
        crawl_pts = 20
        discovery_pts = 5

    # Pillar 3: Structure & extractability (max 25)
    struct_pts = 0
    if analysis.uses_semantic_main:
        struct_pts += 6
    if analysis.h2_count >= 3 and not analysis.heading_hierarchy_issues:
        struct_pts += 6
    elif analysis.h2_count >= 1:
        struct_pts += 3
    if analysis.list_count >= 2:
        struct_pts += 5
    elif analysis.list_count == 1:
        struct_pts += 2
    if analysis.table_count >= 1:
        struct_pts += 4
    if analysis.faq_count >= 1 or ga.concise_qa_blocks >= 1:
        struct_pts += 4

    # Pillar 4: Citability & factual density (max 20)
    cite_pts = 0
    if ga.answer_first_intro:
        cite_pts += 6
    if ga.stat_density_per_1000_words >= 4.0:
        cite_pts += 7
    elif ga.stat_density_per_1000_words >= 1.5:
        cite_pts += 4
    if la.authority_citation_count >= 1:
        cite_pts += 7
    elif la.external_link_count >= 2:
        cite_pts += 5
    elif la.external_link_count >= 1:
        cite_pts += 3

    # Pillar 5: Trust & E-E-A-T (max 20)
    trust_pts = 0
    if len(analysis.schema_types) >= 2:
        trust_pts += 10
    elif len(analysis.schema_types) == 1:
        trust_pts += 6
    if ga.has_author_signal:
        trust_pts += 5
    if ga.published_date or ga.modified_date:
        trust_pts += 5

    breakdown = GeoScoreBreakdown(
        crawlability=crawl_pts,
        discovery_files=discovery_pts,
        structure_extractability=struct_pts,
        citability_facts=cite_pts,
        trust_eeat=trust_pts,
    )
    geo_total = min(
        100,
        crawl_pts + discovery_pts + struct_pts + cite_pts + trust_pts,
    )
    return min(100, seo_score), geo_total, breakdown, issues


def extract_page_analysis(
    fetched: FetchedPage,
    *,
    role: Literal["target", "competitor"],
    target_keyword: str | None = None,
    geo_site_signals: GeoSiteSignals | None = None,
) -> PageAnalysis:
    """Parse a fetched HTML page into a structured PageAnalysis object."""
    base_url = fetched.final_url or fetched.requested_url

    if fetched.error or not fetched.html:
        return PageAnalysis(
            role=role,
            url=fetched.requested_url,
            final_url=fetched.final_url,
            status_code=fetched.status_code,
            redirect_count=fetched.redirect_count,
            response_time_ms=fetched.response_time_ms,
            fetch_error=fetched.error or "Empty HTML response",
            geo_site_signals=geo_site_signals,
            issues=[f"Failed to fetch page: {fetched.error or 'Empty HTML'}"],
        )

    soup = BeautifulSoup(fetched.html, "lxml")

    title = _clean_text(soup.title.get_text(" ", strip=True)) if soup.title else ""

    def _meta_content(attr: str, value: str) -> str:
        tag = soup.find("meta", attrs={attr: re.compile(f"^{re.escape(value)}$", re.IGNORECASE)})
        if tag and tag.get("content"):
            return _clean_text(str(tag["content"]))
        return ""

    meta_description = _meta_content("name", "description")
    meta_robots = _meta_content("name", "robots") or None
    og_title = _meta_content("property", "og:title") or None
    og_description = _meta_content("property", "og:description") or None
    has_viewport = bool(soup.find("meta", attrs={"name": re.compile("^viewport$", re.IGNORECASE)}))

    html_tag = soup.find("html")
    html_lang = str(html_tag.get("lang")).strip() if html_tag and html_tag.get("lang") else None

    canonical_tag = soup.find(
        "link",
        attrs={
            "rel": lambda v: v
            and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])]
        },
    )
    canonical_url = (
        urljoin(base_url, str(canonical_tag["href"]).strip())
        if canonical_tag and canonical_tag.get("href")
        else None
    )
    canonical_is_self = (
        _normalize_url_for_compare(canonical_url) == _normalize_url_for_compare(base_url)
        if canonical_url
        else None
    )

    schema_types, faq_schema_count, eeat_json_ld = _extract_json_ld_metadata(soup)

    container, uses_semantic_main = _select_main_container(soup)
    clean_fragment = _clone_and_prune(container, drop_boilerplate=not uses_semantic_main)

    headings: list[HeadingItem] = []
    for h_tag in clean_fragment.find_all(["h1", "h2", "h3", "h4"]):
        text = _clean_text(h_tag.get_text(" ", strip=True))
        if text:
            headings.append(HeadingItem(level=int(h_tag.name[1]), text=text))

    if not any(h.level == 1 for h in headings):
        full_h1s = [
            _clean_text(h.get_text(" ", strip=True))
            for h in soup.find_all("h1")
            if _clean_text(h.get_text(" ", strip=True))
        ]
        if full_h1s:
            headings = [HeadingItem(level=1, text=t) for t in full_h1s] + headings

    h1_list = [h.text for h in headings if h.level == 1]
    h2_count = sum(1 for h in headings if h.level == 2)
    h3_count = sum(1 for h in headings if h.level == 3)
    h4_count = sum(1 for h in headings if h.level == 4)
    heading_issues = _check_heading_hierarchy(headings)

    paragraphs = [
        _clean_text(p.get_text(" ", strip=True))
        for p in clean_fragment.find_all("p")
        if _count_words(p.get_text(" ", strip=True)) >= 4
    ]
    main_text = _clean_text(clean_fragment.get_text(" ", strip=True))
    word_count = _count_words(main_text)
    paragraph_count = len(paragraphs)
    avg_words_per_paragraph = (
        round(sum(_count_words(p) for p in paragraphs) / paragraph_count, 1)
        if paragraph_count > 0
        else 0.0
    )
    reading_time_minutes = round(word_count / 225.0, 1) if word_count > 0 else 0.0
    text_to_html_ratio = (
        round(len(main_text) / len(fetched.html), 3) if len(fetched.html) > 0 else 0.0
    )

    table_count = len(clean_fragment.find_all("table"))
    list_count = len(clean_fragment.find_all(["ul", "ol"]))
    code_block_count = len(clean_fragment.find_all("pre"))
    blockquote_count = len(clean_fragment.find_all("blockquote"))

    details_count = len(clean_fragment.find_all("details"))
    question_headings = [
        h.text
        for h in headings
        if h.level in (2, 3, 4)
        and (h.text.endswith("?") or bool(QUESTION_START_RE.match(h.text)))
    ]
    faq_count = max(faq_schema_count, details_count, len(question_headings))
    stat_mentions_count = len(STAT_MENTION_RE.findall(main_text))

    # Deep internal & external link analysis
    link_analysis, candidate_links = _extract_link_intelligence(
        clean_fragment,
        base_url=base_url,
        word_count=word_count,
    )

    # Deep GEO analysis
    geo_analysis = _extract_geo_page_signals(
        soup,
        clean_fragment,
        paragraphs=paragraphs,
        main_text=main_text,
        word_count=word_count,
        stat_mentions_count=stat_mentions_count,
        eeat_json_ld=eeat_json_ld,
        authority_citations_count=link_analysis.authority_citation_count,
    )

    images = clean_fragment.find_all("img")
    image_count = len(images)
    images_missing_alt = sum(
        1 for img in images if not str(img.get("alt") or "").strip()
    )
    image_alt_coverage_pct = (
        round(((image_count - images_missing_alt) / image_count) * 100.0, 1)
        if image_count > 0
        else 100.0
    )

    keyword_presence = (
        _compute_keyword_presence(
            target_keyword,
            title=title,
            meta_description=meta_description,
            h1_list=h1_list,
            main_text=main_text,
        )
        if target_keyword
        else None
    )

    analysis = PageAnalysis(
        role=role,
        url=fetched.requested_url,
        final_url=fetched.final_url,
        status_code=fetched.status_code,
        redirect_count=fetched.redirect_count,
        response_time_ms=fetched.response_time_ms,
        title=title,
        title_length=len(title),
        meta_description=meta_description,
        meta_description_length=len(meta_description),
        canonical_url=canonical_url,
        canonical_is_self=canonical_is_self,
        meta_robots=meta_robots,
        html_lang=html_lang,
        has_viewport=has_viewport,
        og_title=og_title,
        og_description=og_description,
        h1_list=h1_list,
        headings=headings,
        h1_count=len(h1_list),
        h2_count=h2_count,
        h3_count=h3_count,
        h4_count=h4_count,
        heading_hierarchy_issues=heading_issues,
        word_count=word_count,
        paragraph_count=paragraph_count,
        avg_words_per_paragraph=avg_words_per_paragraph,
        reading_time_minutes=reading_time_minutes,
        text_to_html_ratio=text_to_html_ratio,
        uses_semantic_main=uses_semantic_main,
        table_count=table_count,
        list_count=list_count,
        code_block_count=code_block_count,
        blockquote_count=blockquote_count,
        faq_count=faq_count,
        question_headings=question_headings[:20],
        stat_mentions_count=stat_mentions_count,
        schema_types=schema_types,
        internal_link_count=link_analysis.internal_link_count,
        external_link_count=link_analysis.external_link_count,
        nofollow_external_count=link_analysis.nofollow_external_count,
        image_count=image_count,
        images_missing_alt=images_missing_alt,
        image_alt_coverage_pct=image_alt_coverage_pct,
        keyword_presence=keyword_presence,
        geo_site_signals=geo_site_signals,
        geo_analysis=geo_analysis,
        link_analysis=link_analysis,
        main_text=main_text[:150_000],
        candidate_check_links=candidate_links,
    )

    seo_score, geo_score, breakdown, issues = _score_page(analysis)
    analysis.technical_seo_score = seo_score
    analysis.geo_readiness_score = geo_score
    analysis.geo_analysis.score_breakdown = breakdown
    analysis.issues = issues
    return analysis
