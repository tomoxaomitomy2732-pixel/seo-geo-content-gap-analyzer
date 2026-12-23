# SEO Content Gap Analyzer & Competitor Brief Generator

**Which section is missing from your article?** Compare one page with competitor URLs you supply. Export a Markdown brief with suggested headings, keyword gaps and links to the pages behind each finding. Omit the target URL to plan a new article.

[Run on Apify](https://apify.com/shui000/seo-geo-content-gap-analyzer) · [View sample output](https://github.com/tomoxaomitomy2732-pixel/actor-examples/blob/main/content_gap-result.json) · [Copy sample input](https://github.com/tomoxaomitomy2732-pixel/actor-examples/blob/main/content_gap-input.json)

**Open Output → Content brief (CSV)** after a run. One row per suggested heading or keyword, with competitor coverage and example URLs for headings. Check the mode before editing. Blueprint suggestions describe competitors only. The CSV uses the same analysis and adds no billing event.

**Small first run** — One target, two competitor pages and one report cost $0.035 if all succeed. Clear the target to plan a new article. The longer example below uses more data.

## What a saved run found

A saved comparison of Google’s SEO Starter Guide with Moz, Yoast and Ahrefs flagged **Optimize on-page SEO**. Two of the three competitors used related headings. Check [Moz](https://moz.com/learn/seo/what-is-seo) and [Yoast](https://yoast.com/what-is-seo/) for context. If the target already explains the topic under a different heading, skip the suggestion.

![Example dashboard for SEO Content Gap Analyzer & Competitor Brief Generator](https://raw.githubusercontent.com/tomoxaomitomy2732-pixel/seo-geo-content-gap-analyzer/main/assets/report-preview.png)

## Already have search results?

Paste one direct article URL per line into **Paste competitor links**. Text before a link is fine. The first HTTP or HTTPS link on each line replaces the sample list as part of your selection. Repeated URLs and fragments are removed. Only paste links you want analyzed. The Actor does not run searches or call an LLM. Leave the box blank to use the usual competitorUrls array.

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
| `EDITORIAL_QUEUE.csv` | One row per suggested heading or keyword, with competitor coverage and example URLs for headings. Check the mode before editing. Blueprint suggestions describe competitors only. |
| `CONTENT_GAP_REPORT.html` | Review the dashboard or print it to PDF. |
| `CONTENT_GAP_BRIEF.md` | Share the findings with an editor when brief generation is enabled. |
| `CONTENT_GAP_REPORT.json` | Inspect the full structured report. |
| Dataset | Export rows to CSV or JSON for further analysis. |

## Scope and limits

Enter 1–25 competing article URLs. The Actor does not look up search rankings. The comparison also covers Schema.org types, link patterns and AI crawler signals. GEO scores are heuristics and do not predict citations.

The Actor reads public HTML. JavaScript-only content and blocked pages can leave gaps. Inspect failures before acting on the results.

## Automate the next step

For n8n, review the [example workflow](https://github.com/tomoxaomitomy2732-pixel/seo-geo-content-gap-analyzer/tree/main/templates) and add your own credentials before use. Start with a manual run. The [example library](https://github.com/tomoxaomitomy2732-pixel/actor-examples) also includes offline previews for job monitoring, Shopify alerts and company research.
