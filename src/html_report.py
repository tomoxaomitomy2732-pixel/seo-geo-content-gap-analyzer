"""Zero-dependency single-file interactive HTML + inline SVG dashboard renderer."""

from __future__ import annotations

import html
import math

from .models import ContentGapReport, PageAnalysis


def _esc(value: object) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _svg_score_ring(score: int | None, label: str, accent: str) -> str:
    val = max(0, min(100, int(score))) if score is not None else 0
    display = str(val) if score is not None else "—"
    radius = 40
    circumference = 2 * math.pi * radius
    offset = circumference * (1.0 - (val / 100.0 if score is not None else 0.0))
    return (
        f'<div class="ring-card">'
        f'<svg viewBox="0 0 100 100" class="ring-svg" aria-label="{_esc(label)}">'
        f'<circle cx="50" cy="50" r="{radius}" class="ring-track"/>'
        f'<circle cx="50" cy="50" r="{radius}" class="ring-fill" '
        f'stroke="{accent}" stroke-dasharray="{circumference:.1f}" '
        f'stroke-dashoffset="{offset:.1f}" transform="rotate(-90 50 50)"/>'
        f'<text x="50" y="54" text-anchor="middle" class="ring-value">{display}</text>'
        f'<text x="50" y="68" text-anchor="middle" class="ring-sub">/100</text>'
        f"</svg>"
        f'<div class="ring-label">{_esc(label)}</div>'
        f"</div>"
    )


def _svg_benchmark_bars(report: ContentGapReport) -> str:
    """Render horizontal grouped SVG bars comparing Target vs Competitor Median."""
    selected_metrics = [
        ("wordCount", "Word Count"),
        ("h2Count", "H2 Headings"),
        ("listCount", "Lists"),
        ("faqCount", "FAQ Signals"),
        ("internalLinkCount", "Internal Links"),
        ("externalLinkCount", "External Links"),
        ("geoReadinessScore", "GEO Score"),
    ]
    bm_map = {b.metric: b for b in report.benchmarks}
    rows = [(bm_map[key], label) for key, label in selected_metrics if key in bm_map]
    if not rows:
        return '<p class="muted">No benchmark metrics available.</p>'

    row_height = 44
    top_pad = 26
    svg_height = top_pad + len(rows) * row_height + 10
    label_x = 122
    bar_x = 132
    max_bar_w = 270

    parts = [
        f'<svg viewBox="0 0 470 {svg_height}" class="bar-chart-svg" role="img" aria-label="Target vs Competitor Median">',
        '<g font-size="11" fill="#64748b">',
        f'<rect x="{bar_x}" y="4" width="10" height="10" rx="2" fill="#4f46e5"/>'
        f'<text x="{bar_x + 15}" y="13">Target Page</text>'
        if report.mode == "gap_analysis"
        else "",
        (
            f'<rect x="{bar_x + (95 if report.mode == "gap_analysis" else 0)}" y="4" width="10" height="10" rx="2" fill="#94a3b8"/>'
            f'<text x="{bar_x + (110 if report.mode == "gap_analysis" else 15)}" y="13">Competitor Median</text>'
        ),
        "</g>",
    ]

    for idx, (bm, label) in enumerate(rows):
        y = top_pad + idx * row_height
        t_val = bm.target_value if bm.target_value is not None else 0.0
        c_val = bm.competitor_median
        scale_max = max(t_val, c_val, 1.0)
        t_w = max(3.0, (t_val / scale_max) * max_bar_w) if t_val > 0 else 2.0
        c_w = max(3.0, (c_val / scale_max) * max_bar_w) if c_val > 0 else 2.0

        t_color = (
            "#10b981"
            if bm.status == "above_benchmark"
            else ("#f59e0b" if bm.status == "below_benchmark" else "#4f46e5")
        )

        parts.append(
            f'<text x="{label_x}" y="{y + 18}" text-anchor="end" font-size="12" '
            f'font-weight="600" fill="#1e293b">{_esc(label)}</text>'
        )
        if report.mode == "gap_analysis":
            parts.append(
                f'<rect x="{bar_x}" y="{y + 3}" width="{t_w:.1f}" height="12" rx="4" fill="{t_color}"/>'
            )
            parts.append(
                f'<text x="{bar_x + t_w + 6:.1f}" y="{y + 13}" font-size="11" '
                f'font-weight="600" fill="#0f172a">{t_val:.0f}</text>'
            )
            parts.append(
                f'<rect x="{bar_x}" y="{y + 18}" width="{c_w:.1f}" height="11" rx="4" fill="#cbd5e1"/>'
            )
            parts.append(
                f'<text x="{bar_x + c_w + 6:.1f}" y="{y + 27}" font-size="10.5" '
                f'fill="#64748b">{c_val:.0f}</text>'
            )
        else:
            parts.append(
                f'<rect x="{bar_x}" y="{y + 8}" width="{c_w:.1f}" height="14" rx="4" fill="#4f46e5"/>'
            )
            parts.append(
                f'<text x="{bar_x + c_w + 6:.1f}" y="{y + 19}" font-size="11" '
                f'font-weight="600" fill="#0f172a">{c_val:.0f}</text>'
            )

    parts.append("</svg>")
    return "\n".join(parts)


def _geo_pillar_bars(target: PageAnalysis | None) -> str:
    if target is None or target.fetch_error is not None:
        return ""
    bd = target.geo_analysis.score_breakdown
    pillars = [
        ("AI Crawlability", bd.crawlability, 25),
        ("Discovery Files (llms.txt)", bd.discovery_files, 10),
        ("Extractable Structure", bd.structure_extractability, 25),
        ("Citability & Facts", bd.citability_facts, 20),
        ("Trust & E-E-A-T", bd.trust_eeat, 20),
    ]
    rows = []
    for name, score, cap in pillars:
        pct = round((score / cap) * 100.0, 1) if cap else 0.0
        bar_cls = "good" if pct >= 75 else ("warn" if pct >= 45 else "low")
        rows.append(
            f'<div class="pillar-row">'
            f'<div class="pillar-head"><span>{_esc(name)}</span><strong>{score}/{cap}</strong></div>'
            f'<div class="pillar-track"><div class="pillar-bar {bar_cls}" style="width:{pct}%"></div></div>'
            f"</div>"
        )
    return f'<div class="pillar-list">{"".join(rows)}</div>'


def _pill(text: str, variant: str = "neutral") -> str:
    return f'<span class="pill pill-{variant}">{_esc(text)}</span>'


def render_html_report(
    report: ContentGapReport,
    *,
    target: PageAnalysis | None = None,
    competitors: list[PageAnalysis] | None = None,
) -> str:
    """Render a self-contained visual HTML dashboard report with inline SVG charts."""
    mode_title = (
        "Competitor Content Gap, GEO & Link Intelligence Report"
        if report.mode == "gap_analysis"
        else "SEO, GEO & Link Content Blueprint Report"
    )
    seo_score = target.technical_seo_score if (target and target.fetch_error is None) else None
    geo_score = (
        target.geo_readiness_score
        if (target and target.fetch_error is None)
        else (
            round(report.geo_summary.competitor_median_geo_score)
            if report.geo_summary
            else None
        )
    )

    # Priority actions HTML
    action_items = []
    for action in report.priority_actions[:8]:
        prio_cls = (
            "danger"
            if action.priority == "high"
            else ("warn" if action.priority == "medium" else "neutral")
        )
        action_items.append(
            f'<li class="action-item">'
            f'<div class="action-top">{_pill(action.priority.upper(), prio_cls)}'
            f'{_pill(action.category.replace("_", " "), "indigo")}'
            f'<strong>{_esc(action.title)}</strong></div>'
            f'<p>{_esc(action.recommendation)}</p>'
            f"</li>"
        )
    actions_html = (
        f'<ul class="action-list">{"".join(action_items)}</ul>'
        if action_items
        else '<p class="muted">No critical issues detected.</p>'
    )

    # Missing subtopics table
    subtopic_rows = []
    for topic in report.missing_subtopics[:10]:
        examples = "; ".join(topic.example_headings[:2])
        subtopic_rows.append(
            f"<tr>"
            f"<td><strong>{_esc(topic.representative_heading)}</strong></td>"
            f'<td>{_pill(f"H{topic.heading_level}", "indigo")}</td>'
            f'<td><strong>{topic.competitor_coverage}/{topic.total_competitors}</strong> '
            f'<span class="muted">({topic.coverage_pct:.0f}%)</span></td>'
            f'<td class="muted">{_esc(examples)}</td>'
            f"</tr>"
        )
    subtopics_html = (
        "<table><thead><tr><th>Suggested Section</th><th>Level</th><th>Coverage</th>"
        f"<th>Competitor Headings</th></tr></thead><tbody>{''.join(subtopic_rows)}</tbody></table>"
        if subtopic_rows
        else '<p class="muted">No major missing consensus subtopics detected.</p>'
    )

    # Keyword chips
    kw_chips = []
    for kw in report.keyword_gaps[:24]:
        variant = "danger" if kw.status == "missing" else ("warn" if kw.status == "underused" else "indigo")
        kw_chips.append(
            f'<span class="kw-chip kw-{variant}">'
            f'<strong>{_esc(kw.term)}</strong>'
            f'<small>{kw.coverage_pct:.0f}% · med {kw.competitor_median_count:.0f}</small>'
            f"</span>"
        )
    keywords_html = (
        f'<div class="chip-grid">{"".join(kw_chips)}</div>'
        if kw_chips
        else '<p class="muted">No significant keyword gaps identified.</p>'
    )

    # Schema bars
    schema_rows = []
    for sg in report.schema_gaps[:10]:
        status_pill = (
            (_pill("Present", "good") if sg.present_on_target else _pill("Missing", "danger"))
            if report.mode == "gap_analysis"
            else _pill("Recommended", "indigo")
        )
        schema_rows.append(
            f"<tr>"
            f"<td><code>{_esc(sg.schema_type)}</code></td>"
            f'<td><div class="mini-bar-wrap"><div class="mini-bar" style="width:{sg.adoption_pct:.0f}%"></div></div> '
            f'<span class="muted">{sg.competitor_count}/{sg.total_competitors} ({sg.adoption_pct:.0f}%)</span></td>'
            f"<td>{status_pill}</td>"
            f"</tr>"
        )
    schema_html = (
        "<table><thead><tr><th>Schema.org Type</th><th>Competitor Adoption</th><th>Target Status</th></tr></thead>"
        f"<tbody>{''.join(schema_rows)}</tbody></table>"
        if schema_rows
        else '<p class="muted">No Schema.org JSON-LD markup found across competitors.</p>'
    )

    # GEO Matrix
    geo_rows = []
    if report.geo_summary and report.geo_summary.page_matrix:
        for row in report.geo_summary.page_matrix:
            role_pill = _pill("Target", "indigo") if row.role == "target" else _pill("Competitor", "neutral")
            llms_pill = (
                _pill("Full", "good")
                if row.llms_full_txt_found
                else (_pill("Yes", "good") if row.llms_txt_found else _pill("No", "muted"))
            )
            blocked_pill = (
                _pill(", ".join(row.ai_bots_blocked[:3]), "danger")
                if row.ai_bots_blocked
                else _pill("All Allowed", "good")
            )
            geo_rows.append(
                f"<tr>"
                f"<td>{role_pill}</td>"
                f'<td class="url-cell"><a href="{_esc(row.url)}" target="_blank" rel="noopener">{_esc(row.url)}</a></td>'
                f'<td><strong>{row.geo_score}</strong></td>'
                f"<td>{llms_pill}</td>"
                f"<td>{blocked_pill}</td>"
                f"<td>{_pill('Yes', 'good') if row.answer_first_intro else _pill('No', 'warn')}</td>"
                f"<td>{_pill('Yes', 'good') if row.has_author_signal else _pill('No', 'muted')}</td>"
                f"<td>{_pill('Yes', 'good') if row.has_date_signal else _pill('No', 'muted')}</td>"
                f"<td>{row.stat_density_per_1000_words:.1f}</td>"
                f"<td>{row.authority_citations_count}</td>"
                f"</tr>"
            )
    geo_matrix_html = (
        '<div class="table-scroll"><table><thead><tr>'
        "<th>Role</th><th>URL</th><th>GEO</th><th>llms.txt</th><th>AI Crawlers</th>"
        "<th>Answer-First</th><th>Author</th><th>Date</th><th>Stats/1k</th><th>Auth Cites</th>"
        f"</tr></thead><tbody>{''.join(geo_rows)}</tbody></table></div>"
        if geo_rows
        else '<p class="muted">GEO analysis unavailable.</p>'
    )

    # Link intelligence section
    link_cards_html = ""
    shared_domains_html = ""
    hub_dirs_html = ""
    if report.link_summary:
        ls = report.link_summary
        if report.mode == "gap_analysis":
            link_cards_html = (
                '<div class="mini-kpi-grid">'
                f'<div class="mini-kpi"><span class="muted">Internal Links / 1k Words</span>'
                f'<strong>{ls.target_internal_links_per_1000_words}</strong>'
                f'<small>Comp. median: {ls.competitor_median_internal_links_per_1000_words}</small></div>'
                f'<div class="mini-kpi"><span class="muted">Unique Internal URLs</span>'
                f'<strong>{ls.target_unique_internal_urls}</strong>'
                f'<small>Comp. median: {ls.competitor_median_unique_internal_urls:.0f}</small></div>'
                f'<div class="mini-kpi"><span class="muted">Generic / Empty Anchors</span>'
                f'<strong>{ls.target_generic_anchor_pct}%</strong>'
                f'<small>Comp. median: {ls.competitor_median_generic_anchor_pct}%</small></div>'
                f'<div class="mini-kpi"><span class="muted">External Domains (Authority)</span>'
                f'<strong>{ls.target_unique_external_domains} ({ls.target_authority_citations})</strong>'
                f'<small>Comp. median: {ls.competitor_median_unique_external_domains:.0f} ({ls.competitor_median_authority_citations:.0f})</small></div>'
                "</div>"
            )
        else:
            link_cards_html = (
                '<div class="mini-kpi-grid">'
                f'<div class="mini-kpi"><span class="muted">Median Internal Links / 1k</span>'
                f'<strong>{ls.competitor_median_internal_links_per_1000_words}</strong></div>'
                f'<div class="mini-kpi"><span class="muted">Median Unique Internal URLs</span>'
                f'<strong>{ls.competitor_median_unique_internal_urls:.0f}</strong></div>'
                f'<div class="mini-kpi"><span class="muted">Median External Domains</span>'
                f'<strong>{ls.competitor_median_unique_external_domains:.0f}</strong></div>'
                f'<div class="mini-kpi"><span class="muted">Median Authority Citations</span>'
                f'<strong>{ls.competitor_median_authority_citations:.0f}</strong></div>'
                "</div>"
            )

        if ls.shared_external_domains:
            dom_rows = []
            for dom in ls.shared_external_domains[:8]:
                present = (
                    (_pill("Cited", "good") if dom.present_on_target else _pill("Missing", "danger"))
                    if report.mode == "gap_analysis"
                    else _pill("Ref", "indigo")
                )
                dom_rows.append(
                    f"<tr>"
                    f"<td><code>{_esc(dom.domain)}</code> "
                    f"{_pill('Authority', 'good') if dom.is_authority else ''}</td>"
                    f"<td>{dom.competitor_count}/{dom.total_competitors} ({dom.adoption_pct:.0f}%)</td>"
                    f"<td>{present}</td>"
                    f'<td class="muted">{_esc("; ".join(dom.sample_anchors[:2]) or "—")}</td>'
                    f"</tr>"
                )
            shared_domains_html = (
                "<h3>Competitor Shared External Citations</h3>"
                "<table><thead><tr><th>External Domain</th><th>Competitor Citations</th>"
                f"<th>Target Status</th><th>Sample Anchors</th></tr></thead><tbody>{''.join(dom_rows)}</tbody></table>"
            )

        if ls.common_internal_sections:
            hub_pills = "".join(
                f'<span class="kw-chip kw-neutral"><code>{_esc(sec)}</code><small>{cnt} links</small></span>'
                for sec, cnt in list(ls.common_internal_sections.items())[:8]
            )
            hub_dirs_html = (
                f'<h3>Competitor Internal Hub Directories</h3><div class="chip-grid">{hub_pills}</div>'
            )

    # Recommended outline & FAQs
    outline = report.recommended_outline
    outline_sections_html = "".join(
        f"<li>{_esc(s)}</li>" for s in outline.suggested_h2_sections
    ) or '<li class="muted">No additional sections suggested.</li>'
    faq_html = "".join(
        f"<li>{_esc(q)}</li>" for q in outline.suggested_faq_questions
    ) or '<li class="muted">No competitor FAQ headings mined.</li>'

    target_meta_html = (
        f'<span><strong>Target:</strong> <a href="{_esc(report.target_url)}" target="_blank" rel="noopener">{_esc(report.target_url)}</a></span>'
        if report.target_url
        else "<span><strong>Mode:</strong> Content Blueprint (No Target URL)</span>"
    )
    kw_meta_html = (
        f'<span><strong>Keyword:</strong> <code>{_esc(report.target_keyword)}</code></span>'
        if report.target_keyword
        else ""
    )

    comp_count = len(competitors) if competitors is not None else report.analyzed_competitors

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{_esc(mode_title)}</title>
<style>
  :root {{
    --bg: #f8fafc;
    --card: #ffffff;
    --border: #e2e8f0;
    --text: #0f172a;
    --muted: #64748b;
    --indigo: #4f46e5;
    --emerald: #10b981;
    --amber: #f59e0b;
    --rose: #ef4444;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
    padding: 28px 20px 48px;
  }}
  .container {{ max-width: 1140px; margin: 0 auto; }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #312e81 100%);
    color: #f8fafc;
    border-radius: 16px;
    padding: 24px 28px;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    margin-bottom: 20px;
    box-shadow: 0 10px 25px -10px rgba(15, 23, 42, 0.35);
  }}
  .hero h1 {{ margin: 0 0 8px; font-size: 22px; letter-spacing: -0.02em; }}
  .hero-meta {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 13px; color: #cbd5e1; }}
  .hero-meta a {{ color: #7dd3fc; text-decoration: none; }}
  .hero-meta code {{ background: rgba(255,255,255,0.12); padding: 2px 7px; border-radius: 6px; color: #fff; }}
  .print-btn {{
    background: rgba(255,255,255,0.14);
    color: #fff;
    border: 1px solid rgba(255,255,255,0.28);
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }}
  .print-btn:hover {{ background: rgba(255,255,255,0.24); }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-bottom: 20px; }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; margin-bottom: 20px; }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 20px 22px;
    margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  }}
  .grid-2 > .card, .grid-4 > .card {{ margin-bottom: 0; }}
  h2 {{ margin: 0 0 14px; font-size: 16px; color: #0f172a; letter-spacing: -0.01em; }}
  h3 {{ margin: 18px 0 10px; font-size: 14px; color: #334155; }}
  .muted {{ color: var(--muted); font-size: 13px; }}
  .rings-wrap {{ display: flex; gap: 18px; align-items: center; justify-content: space-around; }}
  .ring-card {{ text-align: center; }}
  .ring-svg {{ width: 92px; height: 92px; }}
  .ring-track {{ fill: none; stroke: #e2e8f0; stroke-width: 9; }}
  .ring-fill {{ fill: none; stroke-width: 9; stroke-linecap: round; }}
  .ring-value {{ font-size: 23px; font-weight: 700; fill: #0f172a; }}
  .ring-sub {{ font-size: 10px; fill: #64748b; }}
  .ring-label {{ font-size: 12px; font-weight: 600; color: #334155; margin-top: 4px; }}
  .kpi-big {{ font-size: 30px; font-weight: 700; color: #0f172a; line-height: 1.15; margin: 6px 0 4px; }}
  .kpi-title {{ font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }}
  .pillar-list {{ display: flex; flex-direction: column; gap: 8px; margin-top: 8px; }}
  .pillar-head {{ display: flex; justify-content: space-between; font-size: 12px; color: #334155; margin-bottom: 3px; }}
  .pillar-track {{ height: 7px; background: #e2e8f0; border-radius: 99px; overflow: hidden; }}
  .pillar-bar {{ height: 100%; border-radius: 99px; }}
  .pillar-bar.good {{ background: var(--emerald); }}
  .pillar-bar.warn {{ background: var(--amber); }}
  .pillar-bar.low {{ background: var(--rose); }}
  .bar-chart-svg {{ width: 100%; height: auto; display: block; }}
  .action-list {{ list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }}
  .action-item {{ padding: 11px 13px; border: 1px solid var(--border); border-radius: 10px; background: #f8fafc; }}
  .action-top {{ display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 13.5px; margin-bottom: 4px; }}
  .action-item p {{ margin: 0; font-size: 12.5px; color: #475569; }}
  .pill {{
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    font-size: 11px; font-weight: 600; white-space: nowrap;
  }}
  .pill-good {{ background: #dcfce7; color: #166534; }}
  .pill-danger {{ background: #fee2e2; color: #991b1b; }}
  .pill-warn {{ background: #fef3c7; color: #92400e; }}
  .pill-indigo {{ background: #e0e7ff; color: #3730a3; }}
  .pill-neutral, .pill-muted {{ background: #f1f5f9; color: #475569; }}
  .chip-grid {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .kw-chip {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 5px 10px; border-radius: 8px; font-size: 12.5px; border: 1px solid var(--border);
  }}
  .kw-chip small {{ color: var(--muted); font-size: 11px; }}
  .kw-danger {{ background: #fff1f2; border-color: #fecdd3; }}
  .kw-warn {{ background: #fffbeb; border-color: #fde68a; }}
  .kw-indigo {{ background: #eef2ff; border-color: #c7d2fe; }}
  .kw-neutral {{ background: #f8fafc; }}
  .table-scroll {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }}
  th {{ font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.03em; color: var(--muted); background: #f8fafc; }}
  .url-cell {{ max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .url-cell a {{ color: var(--indigo); text-decoration: none; }}
  .mini-bar-wrap {{ display: inline-block; width: 70px; height: 7px; background: #e2e8f0; border-radius: 99px; overflow: hidden; vertical-align: middle; }}
  .mini-bar {{ height: 100%; background: var(--indigo); border-radius: 99px; }}
  .mini-kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 12px; }}
  .mini-kpi {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; display: flex; flex-direction: column; gap: 3px; }}
  .mini-kpi strong {{ font-size: 20px; color: #0f172a; }}
  .mini-kpi small {{ font-size: 11.5px; color: var(--muted); }}
  ol, ul {{ padding-left: 20px; margin: 6px 0; font-size: 13.5px; }}
  code {{ background: #f1f5f9; padding: 1px 6px; border-radius: 5px; font-size: 12px; }}
  .footer {{ text-align: center; font-size: 12px; color: var(--muted); margin-top: 24px; }}
  @media (max-width: 900px) {{
    .grid-4, .grid-2, .mini-kpi-grid {{ grid-template-columns: 1fr; }}
    .hero {{ flex-direction: column; }}
  }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .print-btn {{ display: none; }}
    .card {{ break-inside: avoid; box-shadow: none; }}
  }}
</style>
</head>
<body>
<div class="container">
  <header class="hero">
    <div>
      <h1>{_esc(mode_title)}</h1>
      <div class="hero-meta">
        {target_meta_html}
        {kw_meta_html}
        <span><strong>Competitors Analyzed:</strong> {report.analyzed_competitors}/{comp_count}</span>
      </div>
    </div>
    <button class="print-btn" onclick="window.print()">Print / Save PDF</button>
  </header>

  <section class="grid-4">
    <div class="card">
      <div class="kpi-title">SEO &amp; GEO Scores</div>
      <div class="rings-wrap">
        {_svg_score_ring(seo_score, "Technical SEO", "#4f46e5")}
        {_svg_score_ring(geo_score, "GEO Readiness", "#10b981")}
      </div>
    </div>
    <div class="card">
      <div class="kpi-title">GEO 5-Pillar Breakdown</div>
      {_geo_pillar_bars(target) or '<p class="muted" style="margin-top:16px">Provide a Target URL to see per-pillar GEO score breakdown.</p>'}
    </div>
    <div class="card">
      <div class="kpi-title">Content &amp; Schema Gaps</div>
      <div class="kpi-big">{report.missing_subtopics_count} <span class="muted">topics</span></div>
      <div class="muted"><strong>{report.missing_keywords_count}</strong> missing keywords · <strong>{report.missing_schemas_count}</strong> missing schemas</div>
      <div style="margin-top:12px;">
        {_pill(f"Word Target: {outline.recommended_word_count_min:,}–{outline.recommended_word_count_max:,}", "indigo")}
      </div>
    </div>
    <div class="card">
      <div class="kpi-title">Recommended Format Targets</div>
      <div class="kpi-big">~{outline.recommended_h2_count} <span class="muted">H2s</span></div>
      <div class="muted">
        Lists: <strong>{outline.target_format_targets.get("lists", 0)}</strong> ·
        Tables: <strong>{outline.target_format_targets.get("tables", 0)}</strong> ·
        FAQs: <strong>{outline.target_format_targets.get("faqs", 0)}</strong>
      </div>
      <div style="margin-top:12px;">
        {_pill(f"Int. Links Target: {outline.target_format_targets.get('internalLinks', 0)}", "good")}
      </div>
    </div>
  </section>

  <section class="grid-2">
    <div class="card">
      <h2>Target vs. Competitor Median Benchmark</h2>
      {_svg_benchmark_bars(report)}
    </div>
    <div class="card">
      <h2>Priority Action Plan</h2>
      {actions_html}
    </div>
  </section>

  <section class="card">
    <h2>AI Search (GEO) Readiness Matrix</h2>
    {geo_matrix_html}
  </section>

  <section class="grid-2">
    <div class="card">
      <h2>Missing Competitor Subtopics (H2/H3)</h2>
      {subtopics_html}
    </div>
    <div class="card">
      <h2>Schema.org (JSON-LD) Adoption</h2>
      {schema_html}
    </div>
  </section>

  <section class="card">
    <h2>Missing &amp; Underused Competitor Keywords</h2>
    {keywords_html}
  </section>

  <section class="card">
    <h2>Internal &amp; External Link Intelligence</h2>
    {link_cards_html}
    {shared_domains_html}
    {hub_dirs_html}
  </section>

  <section class="grid-2">
    <div class="card">
      <h2>Recommended H2 Outline</h2>
      <ol>{outline_sections_html}</ol>
    </div>
    <div class="card">
      <h2>Mined Competitor FAQ Questions</h2>
      <ul>{faq_html}</ul>
    </div>
  </section>

  <div class="footer">
    Generated by <strong>Competitor Content Gap, GEO &amp; Link Structure Analyzer</strong> · Zero-browser async SEO &amp; GEO intelligence
  </div>
</div>
</body>
</html>
"""
