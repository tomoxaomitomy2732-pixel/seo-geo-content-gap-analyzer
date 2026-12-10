"""Local CLI runner to test the analyzer directly without an Apify account."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .models import ActorInput
from .pipeline import run_analysis_pipeline


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Competitor Content Gap & SEO/GEO Analyzer locally."
    )
    parser.add_argument(
        "--target",
        dest="target_url",
        default=None,
        help="Optional target URL to compare against competitors.",
    )
    parser.add_argument(
        "--competitors",
        nargs="+",
        required=True,
        help="One or more competitor page URLs.",
    )
    parser.add_argument(
        "--keyword",
        dest="target_keyword",
        default=None,
        help="Optional primary target keyword.",
    )
    parser.add_argument(
        "--no-geo",
        action="store_true",
        help="Skip fetching /robots.txt, /llms.txt, and /llms-full.txt.",
    )
    parser.add_argument(
        "--check-broken-links",
        action="store_true",
        help="Run lightweight HEAD checks on up to 15 sampled links per page.",
    )
    parser.add_argument(
        "--out-dir",
        default="local_output",
        help="Directory to write report.json and brief.md (default: local_output).",
    )
    return parser


async def _run_cli(args: argparse.Namespace) -> None:
    actor_input = ActorInput(
        target_url=args.target_url,
        competitor_urls=args.competitors,
        target_keyword=args.target_keyword,
        check_geo_files=not args.no_geo,
        check_broken_links=args.check_broken_links,
    )
    result = await run_analysis_pipeline(actor_input)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report_path = out_dir / "CONTENT_GAP_REPORT.json"
    pages_path = out_dir / "PAGES_DETAIL.json"
    brief_path = out_dir / "CONTENT_GAP_BRIEF.md"
    html_path = out_dir / "CONTENT_GAP_REPORT.html"

    report_payload = result.report.model_dump(by_alias=True)
    report_path.write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    pages_payload = [
        p.model_dump(by_alias=True)
        for p in ([result.target] if result.target else []) + result.competitors
    ]
    pages_path.write_text(
        json.dumps(pages_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if result.markdown_brief:
        brief_path.write_text(result.markdown_brief, encoding="utf-8")
    if result.html_report:
        html_path.write_text(result.html_report, encoding="utf-8")

    print(f"Mode: {result.report.mode}")
    print(
        f"Competitors analyzed: {result.report.analyzed_competitors} "
        f"(failed: {result.report.failed_competitors})"
    )
    print(f"Missing subtopics: {result.report.missing_subtopics_count}")
    print(f"Missing keywords:  {result.report.missing_keywords_count}")
    print(f"Missing schemas:   {result.report.missing_schemas_count}")
    print(f"Saved JSON report: {report_path.resolve()}")
    if result.markdown_brief:
        print(f"Saved MD brief:    {brief_path.resolve()}")
    if result.html_report:
        print(f"Saved HTML report: {html_path.resolve()}")


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    asyncio.run(_run_cli(args))


if __name__ == "__main__":
    main()
