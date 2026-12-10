"""Markdown Content Gap Brief renderer for SEO teams and LLM writing pipelines."""

from __future__ import annotations

from .models import ContentGapReport, PageAnalysis


def render_markdown_brief(
    report: ContentGapReport,
    *,
    target: PageAnalysis | None = None,
    competitors: list[PageAnalysis] | None = None,
) -> str:
    """Render an actionable, human- and LLM-readable Markdown brief from a ContentGapReport."""
    lines: list[str] = []

    mode_label = (
        "Competitor Content Gap, GEO & Link Analysis"
        if report.mode == "gap_analysis"
        else "Competitor SEO, GEO & Link Content Blueprint"
    )
    lines.append(f"# {mode_label}")
    lines.append("")

    if report.target_keyword:
        lines.append(f"- **Target Keyword:** `{report.target_keyword}`")
    if report.target_url:
        lines.append(f"- **Target URL:** {report.target_url}")
    lines.append(
        f"- **Competitors Analyzed:** {report.analyzed_competitors}"
        + (f" ({report.failed_competitors} failed)" if report.failed_competitors else "")
    )
    if target and target.fetch_error is None:
        bd = target.geo_analysis.score_breakdown
        lines.append(
            f"- **Target Scores:** Technical SEO `{target.technical_seo_score}/100` | "
            f"GEO Readiness `{target.geo_readiness_score}/100` "
            f"(Crawl `{bd.crawlability}/25`, Discovery `{bd.discovery_files}/10`, "
            f"Structure `{bd.structure_extractability}/25`, Citability `{bd.citability_facts}/20`, "
            f"E-E-A-T `{bd.trust_eeat}/20`)"
        )
    lines.append("")

    # 1. Priority Actions
    if report.priority_actions:
        lines.append("## 1. Priority Action Plan")
        lines.append("")
        for idx, action in enumerate(report.priority_actions, 1):
            badge = action.priority.upper()
            lines.append(f"{idx}. **[{badge}] {action.title}** — {action.recommendation}")
        lines.append("")

    # 2. Quantitative Benchmarks
    if report.benchmarks:
        lines.append("## 2. Quantitative SEO & GEO Benchmarks")
        lines.append("")
        if report.mode == "gap_analysis":
            lines.append("| Metric | Target | Comp. Median | Comp. Range | Delta | Status |")
            lines.append("| :--- | :---: | :---: | :---: | :---: | :--- |")
            for bm in report.benchmarks:
                delta_str = (
                    f"{bm.delta_vs_median:+.1f}" if bm.delta_vs_median is not None else "—"
                )
                target_str = f"{bm.target_value:.1f}" if bm.target_value is not None else "—"
                lines.append(
                    f"| `{bm.metric}` | {target_str} | {bm.competitor_median:.1f} | "
                    f"{bm.competitor_min:.0f}–{bm.competitor_max:.0f} | {delta_str} | {bm.status} |"
                )
        else:
            lines.append("| Metric | Comp. Median | Comp. Average | Comp. Range |")
            lines.append("| :--- | :---: | :---: | :---: |")
            for bm in report.benchmarks:
                lines.append(
                    f"| `{bm.metric}` | {bm.competitor_median:.1f} | {bm.competitor_avg:.1f} | "
                    f"{bm.competitor_min:.0f}–{bm.competitor_max:.0f} |"
                )
        lines.append("")

    # 3. Missing / Consensus Subtopics
    subtopic_heading = (
        "## 3. Missing Competitor Subtopics (H2/H3 Gaps)"
        if report.mode == "gap_analysis"
        else "## 3. High-Consensus Competitor Subtopics"
    )
    lines.append(subtopic_heading)
    lines.append("")
    if report.missing_subtopics:
        lines.append("| Suggested Section | Level | Competitor Coverage | Example Competitor Headings |")
        lines.append("| :--- | :---: | :---: | :--- |")
        for topic in report.missing_subtopics[:15]:
            examples = "; ".join(topic.example_headings[:2]).replace("|", "\\|")
            rep = topic.representative_heading.replace("|", "\\|")
            lines.append(
                f"| {rep} | H{topic.heading_level} | "
                f"{topic.competitor_coverage}/{topic.total_competitors} ({topic.coverage_pct:.0f}%) | {examples} |"
            )
    else:
        lines.append("No major missing consensus subtopics detected.")
    lines.append("")

    # 4. Keyword & Entity Gaps
    kw_heading = (
        "## 4. Missing & Underused Competitor Keywords"
        if report.mode == "gap_analysis"
        else "## 4. Core Competitor Keywords & Entities"
    )
    lines.append(kw_heading)
    lines.append("")
    if report.keyword_gaps:
        lines.append("| Keyword / Entity | Status | Comp. Coverage | Comp. Median | Target Count | In Headings |")
        lines.append("| :--- | :--- | :---: | :---: | :---: | :---: |")
        for kw in report.keyword_gaps[:20]:
            in_h = "Yes" if kw.in_competitor_headings else "No"
            lines.append(
                f"| `{kw.term}` | {kw.status} | "
                f"{kw.competitor_doc_freq}/{kw.total_competitors} ({kw.coverage_pct:.0f}%) | "
                f"{kw.competitor_median_count:.1f} | {kw.target_count} | {in_h} |"
            )
    else:
        lines.append("No significant keyword gaps identified.")
    lines.append("")

    # 5. Schema.org Gaps
    lines.append("## 5. Schema.org (JSON-LD) Structured Data")
    lines.append("")
    if report.schema_gaps:
        lines.append("| Schema Type | Competitor Adoption | Present on Target |")
        lines.append("| :--- | :---: | :---: |")
        for sg in report.schema_gaps[:12]:
            present = (
                ("Yes" if sg.present_on_target else "Missing")
                if report.mode == "gap_analysis"
                else "—"
            )
            lines.append(
                f"| `{sg.schema_type}` | {sg.competitor_count}/{sg.total_competitors} ({sg.adoption_pct:.0f}%) | {present} |"
            )
    else:
        lines.append("No Schema.org JSON-LD markup detected among competitors.")
    lines.append("")

    # 6. AI Search / GEO Readiness Matrix
    if report.geo_summary:
        gs = report.geo_summary
        lines.append("## 6. AI Search (GEO) Readiness Analysis")
        lines.append("")
        lines.append(
            f"- **Competitor Adoption:** `/llms.txt` `{gs.llms_txt_adoption_pct:.0f}%` | "
            f"`/llms-full.txt` `{gs.llms_full_txt_adoption_pct:.0f}%` | "
            f"Author E-E-A-T `{gs.author_signal_adoption_pct:.0f}%` | "
            f"Freshness Dates `{gs.date_signal_adoption_pct:.0f}%` | "
            f"Answer-First Intro `{gs.answer_first_adoption_pct:.0f}%`"
        )
        lines.append(
            f"- **Fact/Stat Density (Competitor Median):** `{gs.competitor_median_stat_density}` mentions / 1,000 words"
        )
        if gs.geo_gaps:
            lines.append("- **Key GEO Gaps Detected:**")
            for gap in gs.geo_gaps:
                lines.append(f"  - {gap}")
        lines.append("")
        if gs.page_matrix:
            lines.append(
                "| Role | URL | GEO | llms.txt | Blocked AI Bots | Answer-First | Author | Date | Stats/1k | Auth Cites |"
            )
            lines.append("| :--- | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |")
            for row in gs.page_matrix:
                llms_flag = (
                    "Full"
                    if row.llms_full_txt_found
                    else ("Yes" if row.llms_txt_found else "No")
                )
                blocked_str = ", ".join(row.ai_bots_blocked) if row.ai_bots_blocked else "None"
                lines.append(
                    f"| {row.role} | {row.url} | {row.geo_score} | {llms_flag} | {blocked_str} | "
                    f"{'Yes' if row.answer_first_intro else 'No'} | "
                    f"{'Yes' if row.has_author_signal else 'No'} | "
                    f"{'Yes' if row.has_date_signal else 'No'} | "
                    f"{row.stat_density_per_1000_words:.1f} | {row.authority_citations_count} |"
                )
            lines.append("")

    # 7. Internal & External Link Analysis
    if report.link_summary:
        ls = report.link_summary
        lines.append("## 7. Internal & External Link Intelligence")
        lines.append("")
        if report.mode == "gap_analysis":
            lines.append("| Link Metric | Target | Comp. Median |")
            lines.append("| :--- | :---: | :---: |")
            lines.append(
                f"| Total Internal Links | {ls.target_internal_links} | {ls.competitor_median_internal_links:.1f} |"
            )
            lines.append(
                f"| Unique Internal URLs | {ls.target_unique_internal_urls} | {ls.competitor_median_unique_internal_urls:.1f} |"
            )
            lines.append(
                f"| Internal Links / 1,000 Words | {ls.target_internal_links_per_1000_words} | {ls.competitor_median_internal_links_per_1000_words:.1f} |"
            )
            lines.append(
                f"| Generic / Empty Anchor % | {ls.target_generic_anchor_pct}% | {ls.competitor_median_generic_anchor_pct:.1f}% |"
            )
            lines.append(
                f"| Total External Links | {ls.target_external_links} | {ls.competitor_median_external_links:.1f} |"
            )
            lines.append(
                f"| Unique External Domains | {ls.target_unique_external_domains} | {ls.competitor_median_unique_external_domains:.1f} |"
            )
            lines.append(
                f"| External Nofollow % | {ls.target_external_nofollow_pct}% | {ls.competitor_median_external_nofollow_pct:.1f}% |"
            )
            lines.append(
                f"| Authority Source Citations | {ls.target_authority_citations} | {ls.competitor_median_authority_citations:.1f} |"
            )
        else:
            lines.append(
                f"- **Competitor Medians:** Internal Links `{ls.competitor_median_internal_links:.1f}` "
                f"(`{ls.competitor_median_unique_internal_urls:.1f}` unique, `{ls.competitor_median_internal_links_per_1000_words:.1f}`/1k words) | "
                f"External Links `{ls.competitor_median_external_links:.1f}` "
                f"(`{ls.competitor_median_unique_external_domains:.1f}` domains, `{ls.competitor_median_authority_citations:.1f}` authority citations)"
            )
        lines.append("")

        if ls.link_gaps:
            lines.append("**Detected Link Gaps:**")
            for lg in ls.link_gaps:
                lines.append(f"- {lg}")
            lines.append("")

        if ls.shared_external_domains:
            lines.append("### Competitor Cited External Domains")
            lines.append("")
            lines.append("| Domain | Authority | Competitor Citations | Cited by Target | Sample Anchors |")
            lines.append("| :--- | :---: | :---: | :---: | :--- |")
            for dom in ls.shared_external_domains[:10]:
                present = (
                    ("Yes" if dom.present_on_target else "Missing")
                    if report.mode == "gap_analysis"
                    else "—"
                )
                anchors = "; ".join(dom.sample_anchors[:2]).replace("|", "\\|") or "—"
                lines.append(
                    f"| `{dom.domain}` | {'Yes' if dom.is_authority else 'No'} | "
                    f"{dom.competitor_count}/{dom.total_competitors} ({dom.adoption_pct:.0f}%) | "
                    f"{present} | {anchors} |"
                )
            lines.append("")

        if ls.common_internal_sections:
            sec_str = ", ".join(
                f"`{sec}` ({cnt})" for sec, cnt in list(ls.common_internal_sections.items())[:6]
            )
            lines.append(f"- **Competitor Internal Hub Directories:** {sec_str}")
            lines.append("")

        if ls.broken_links_found_total > 0:
            lines.append(f"- **Sampled Broken Links Detected:** `{ls.broken_links_found_total}`")
            lines.append("")

    # 8. Recommended Outline (LLM-ready)
    outline = report.recommended_outline
    lines.append("## 8. Recommended SEO/GEO Content Outline")
    lines.append("")
    lines.append(
        f"- **Target Word Count:** {outline.recommended_word_count_min:,} – "
        f"{outline.recommended_word_count_max:,} words"
    )
    lines.append(f"- **Target H2 Count:** ~{outline.recommended_h2_count}")
    if outline.recommended_schema_types:
        lines.append(
            f"- **Recommended Schema.org Types:** {', '.join(f'`{s}`' for s in outline.recommended_schema_types)}"
        )
    if outline.target_format_targets:
        fmt = ", ".join(f"{k}: {v}" for k, v in outline.target_format_targets.items())
        lines.append(f"- **Formatting Targets:** {fmt}")
    lines.append("")

    if outline.suggested_h2_sections:
        lines.append("### Suggested Sections")
        for idx, section in enumerate(outline.suggested_h2_sections, 1):
            lines.append(f"{idx}. {section}")
        lines.append("")

    if outline.suggested_faq_questions:
        lines.append("### Suggested FAQ Questions (Mined from Competitors)")
        for question in outline.suggested_faq_questions:
            lines.append(f"- {question}")
        lines.append("")

    # 9. Analyzed Pages Table
    if competitors:
        lines.append("## 9. Analyzed Competitor Pages")
        lines.append("")
        lines.append("| URL | HTTP | Words | H2s | Int. Links | Ext. Domains | SEO | GEO |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for comp in competitors:
            if comp.fetch_error:
                lines.append(f"| {comp.url} | ERR | — | — | — | — | — | — |")
            else:
                lines.append(
                    f"| {comp.url} | {comp.status_code or '—'} | {comp.word_count} | "
                    f"{comp.h2_count} | {comp.internal_link_count} | "
                    f"{comp.link_analysis.unique_external_domains_count} | "
                    f"{comp.technical_seo_score} | {comp.geo_readiness_score} |"
                )
        lines.append("")

    return "\n".join(lines).strip() + "\n"
