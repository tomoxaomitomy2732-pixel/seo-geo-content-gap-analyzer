# SEO Content Gap Analyzer & Competitor Brief Generator

**Which section is missing from your article?** Compare one page with competitor URLs you supply. Export a Markdown brief with suggested headings, keyword gaps and links to the pages behind each finding. Omit the target URL to plan a new article.

[Run on Apify](https://apify.com/shui000/seo-geo-content-gap-analyzer) · [View sample output](https://github.com/tomoxaomitomy2732-pixel/actor-examples/blob/main/content_gap-result.json) · [Copy sample input](https://github.com/tomoxaomitomy2732-pixel/actor-examples/blob/main/content_gap-input.json)

## What a saved run found

A saved comparison of Google’s SEO Starter Guide with Moz, Yoast and Ahrefs flagged **Optimize on-page SEO**. Two of the three competitors used related headings. Check [Moz](https://moz.com/learn/seo/what-is-seo) and [Yoast](https://yoast.com/what-is-seo/) for context. If the target already explains the topic under a different heading, skip the suggestion.

![Example dashboard for SEO Content Gap Analyzer & Competitor Brief Generator](https://raw.githubusercontent.com/tomoxaomitomy2732-pixel/seo-geo-content-gap-analyzer/main/assets/report-preview.png)

## Try the example

1. In Apify, open **Input** and switch to JSON. Paste the example below.
2. Check the pricing and set a spending limit before starting. Live results depend on which public pages respond.
3. Open `missingSubtopics` in the summary. Use `coveragePct` to sort suggestions and `sourceUrls` to check them. For an editor, download the Markdown brief.

**Example cost** — 4 analyzed pages × $0.005 + 1 report × $0.02 = **$0.04**. This assumes the listed events complete. See the Pricing tab for current rates.

```json
{
  "targetUrl": "https://developers.google.com/search/docs/fundamentals/seo-starter-guide",
  "competitorUrls": [
    "https://moz.com/learn/seo/what-is-seo",
    "https://yoast.com/what-is-seo/",
    "https://ahrefs.com/seo"
  ],
  "targetKeyword": "seo guide",
  "includePageDetails": false,
  "includeMarkdownBrief": true,
  "checkBrokenLinks": false
}
```

## Read the output

| File or view | When to use it |
| --- | --- |
| `CONTENT_GAP_REPORT.html` | Review the dashboard or print it to PDF. |
| `CONTENT_GAP_BRIEF.md` | Share the findings with an editor when brief generation is enabled. |
| `CONTENT_GAP_REPORT.json` | Inspect the full structured report. |
| Dataset | Export rows to CSV or JSON for further analysis. |

## Scope and limits

Enter 1–25 competing article URLs. The Actor does not look up search rankings. The comparison also covers Schema.org types, link patterns and AI crawler signals. GEO scores are heuristics and do not predict citations.

The Actor reads public HTML. JavaScript-only content and blocked pages can leave gaps. Inspect failures before acting on the results.

## Automate the next step

For n8n, review the [example workflow](https://github.com/tomoxaomitomy2732-pixel/seo-geo-content-gap-analyzer/tree/main/templates) and add your own credentials before use. Start with a manual run. The [example library](https://github.com/tomoxaomitomy2732-pixel/actor-examples) also includes offline previews for job monitoring, Shopify alerts and company research.
