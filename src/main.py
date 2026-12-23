"""Apify Actor entrypoint with Pay-per-event (PPE) monetization support."""

from __future__ import annotations

import asyncio
import json

from apify import Actor
from pydantic import ValidationError

from .models import ActorInput
from .pipeline import run_analysis_pipeline
from .review_csv import review_csv

# Pay-per-event names (configure matching prices in Apify Console -> Monetize -> Pay-per-event)
EVENT_PAGE_ANALYZED = "page-analyzed"
EVENT_GAP_REPORT_GENERATED = "gap-report-generated"


async def _safe_charge(event_name: str, count: int = 1) -> None:
    """Charge a Pay-per-event action safely without breaking local or free-tier runs."""
    if count <= 0:
        return
    try:
        result = await Actor.charge(event_name=event_name, count=count)
        if result is not None and getattr(result, "event_charge_limit_reached", False):
            Actor.log.warning(
                f"User max charge limit reached while charging '{event_name}'."
            )
    except Exception as exc:  # noqa: BLE001
        Actor.log.debug(f"Skipping PPE charge for '{event_name}' ({exc})")


async def main() -> None:
    async with Actor:
        raw_input = await Actor.get_input() or {}
        try:
            actor_input = ActorInput.model_validate(raw_input)
        except ValidationError as exc:
            Actor.log.error(f"Invalid Actor input: {exc}")
            await Actor.fail(status_message=f"Invalid Actor input: {exc}")
            return

        total_urls = len(actor_input.competitor_urls) + (1 if actor_input.target_url else 0)
        Actor.log.info(
            f"Starting Competitor Content Gap & SEO/GEO Analysis for {total_urls} URL(s) "
            f"(mode={'gap_analysis' if actor_input.target_url else 'blueprint'})."
        )

        result = await run_analysis_pipeline(actor_input)

        # Charge per successfully analyzed page (Primary PPE event)
        successful_pages = [
            p
            for p in ([result.target] if result.target else []) + result.competitors
            if p.fetch_error is None
        ]
        if successful_pages:
            await _safe_charge(EVENT_PAGE_ANALYZED, count=len(successful_pages))

        # Charge once for generating the full competitor gap report & brief
        if result.report.analyzed_competitors > 0:
            await _safe_charge(EVENT_GAP_REPORT_GENERATED, count=1)

        # 1. Push summary report first so Dataset Overview & API consumers see it immediately
        summary_dict = result.report.model_dump(by_alias=True, exclude_none=False)
        await Actor.push_data(summary_dict)
        await Actor.set_value(
            "EDITORIAL_QUEUE.csv",
            review_csv(summary_dict),
            content_type="text/csv; charset=utf-8",
        )

        # 2. Optionally push individual page diagnostics
        if actor_input.include_page_details:
            page_records = []
            if result.target is not None:
                page_records.append(result.target.model_dump(by_alias=True))
            for comp in result.competitors:
                page_records.append(comp.model_dump(by_alias=True))
            if page_records:
                await Actor.push_data(page_records)

        # 3. Persist clean JSON report & Markdown brief to Key-Value Store (matches output_schema.json)
        await Actor.set_value(
            "CONTENT_GAP_REPORT.json",
            json.dumps(summary_dict, ensure_ascii=False, indent=2),
            content_type="application/json; charset=utf-8",
        )

        if result.markdown_brief:
            await Actor.set_value(
                "CONTENT_GAP_BRIEF.md",
                result.markdown_brief,
                content_type="text/markdown; charset=utf-8",
            )

        if result.html_report:
            await Actor.set_value(
                "CONTENT_GAP_REPORT.html",
                result.html_report,
                content_type="text/html; charset=utf-8",
            )

        Actor.log.info(
            f"Completed analysis: {result.report.analyzed_competitors} competitor(s) analyzed, "
            f"{result.report.missing_subtopics_count} subtopic gap(s), "
            f"{result.report.missing_keywords_count} keyword gap(s), "
            f"{result.report.missing_schemas_count} schema gap(s)."
        )


if __name__ == "__main__":
    asyncio.run(main())
