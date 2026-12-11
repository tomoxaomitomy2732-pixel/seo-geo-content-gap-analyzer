# Competitor Content Gap, GEO & Link Structure Analyzer

**Uncover exactly what top-ranking competitor pages cover that your page is missing — across Content Gaps, AI Search (GEO) Readiness, Schema.org, and Internal/External Links — in seconds, with zero browser overhead.**

Built for **SEO teams, programmatic SEO (pSEO) builders, n8n/Make automation workflows, and AI Agents (MCP-ready)**. Pass your target URL (optional) and 1–25 competing URLs to receive a **self-contained visual HTML/PDF Dashboard**, a clean **structured JSON dataset**, and an executive-ready **Markdown Content Gap Brief**.

![Competitor Content Gap, GEO & Link Intelligence Dashboard Preview](https://raw.githubusercontent.com/tomoxaomitomy2732-pixel/seo-geo-content-gap-analyzer/main/assets/report-preview.png)

---

## What Makes This Actor Different?

Most SEO tools only audit one URL in isolation, or dump raw HTML/Markdown that still forces you into hours of spreadsheet work. This Actor performs **end-to-end cross-competitor gap intelligence** in a single fast, low-memory HTTP run:

1. **Missing H2/H3 Subtopic Clusters**: Clusters semantically similar competitor headings across SERP winners to pinpoint high-consensus sections your page lacks.
2. **Consensus Keyword & Entity Gaps**: Extracts 1–3 gram domain terms with competitor coverage %, median frequency, and heading presence — filtering out generic web boilerplate.
3. **Deep AI Search / GEO Readiness Matrix**: Benchmarks every page across 5 GEO pillars (0–100):
   - AI crawler rules in `/robots.txt` (`GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, `Applebot-Extended`, `CCBot`, `Bytespider`)
   - `/llms.txt`, `/llms-full.txt`, and XML Sitemap discovery signals
   - Semantic HTML structure (`<main>`/`<article>`, heading hierarchy, tables, lists, FAQs)
   - Citability signals (Answer-First intro detection, factual/stat density per 1,000 words)
   - E-E-A-T trust signals (author metadata, `datePublished` / `dateModified`, Schema.org entities)
4. **Internal & External Link Intelligence**:
   - Unique internal URLs, internal link density per 1,000 words, generic/empty anchor ratio (`"read more"`, `"click here"`), and competitor internal hub directories (`/blog/`, `/learn/`, `/docs/`).
   - External dofollow/nofollow/sponsored split, unique external domains, authority source citations (`.gov`, `.edu`, `developers.google.com`, `schema.org`, `wikipedia.org`, etc.), and **shared external domains cited by competitors that your page is missing**.
   - Optional lightweight broken-link `HEAD` sampling (`checkBrokenLinks: true`, disabled by default for maximum speed).
5. **Schema.org (JSON-LD) Comparison**: Compares top-level and `@graph` JSON-LD types (`Article`, `FAQPage`, `HowTo`, `BreadcrumbList`, `Product`, `Organization`, etc.) across competitors.
6. **Two Operating Modes**:
   - **Gap Analysis Mode** (`targetUrl` + `competitorUrls`): Benchmarks your existing page and generates a prioritized fix list.
   - **Content Blueprint Mode** (`competitorUrls` only): Generates a consensus SEO/GEO content outline and mined competitor FAQ list for writing a brand-new ranking page from scratch.

---

## Input Example

Click **Start** with the pre-filled defaults to run a live benchmark in ~3 seconds, or customize via API / n8n / MCP:

```json
{
  "targetUrl": "https://developers.google.com/search/docs/fundamentals/seo-starter-guide",
  "competitorUrls": [
    "https://moz.com/learn/seo/what-is-seo",
    "https://yoast.com/what-is-seo/",
    "https://ahrefs.com/seo"
  ],
  "targetKeyword": "seo guide",
  "checkGeoFiles": true,
  "checkBrokenLinks": false,
  "includePageDetails": true,
  "includeMarkdownBrief": true,
  "topKeywordsLimit": 30
}
```

---

## Sample Output (Summary JSON Record)

```json
{
  "recordType": "summary",
  "mode": "gap_analysis",
  "targetUrl": "https://developers.google.com/search/docs/fundamentals/seo-starter-guide",
  "targetKeyword": "seo guide",
  "analyzedCompetitors": 3,
  "technicalSeoScore": 93,
  "geoReadinessScore": 71,
  "missingSubtopicsCount": 2,
  "missingKeywordsCount": 25,
  "missingSchemasCount": 7,
  "priorityActions": [
    {
      "priority": "high",
      "category": "subtopics",
      "title": "Add 2 missing competitor subtopic(s)",
      "recommendation": "Prioritize adding H2/H3 sections covering: Optimize on-page SEO, What is SEO and how does it work?."
    },
    {
      "priority": "medium",
      "category": "geo",
      "title": "Strengthen AI Search (GEO) citability & E-E-A-T signals",
      "recommendation": "Domain lacks /llms.txt (competitor adoption: 33%); Missing published/modified date signal (67% of competitors expose freshness dates)."
    },
    {
      "priority": "medium",
      "category": "links",
      "title": "Optimize internal & external link profile",
      "recommendation": "Low internal link density (10.3/1k words vs competitor median 31.1/1k words)."
    }
  ],
  "geoSummary": {
    "targetGeoScore": 71,
    "competitorMedianGeoScore": 72.0,
    "llmsTxtAdoptionPct": 33.3,
    "dateSignalAdoptionPct": 66.7
  },
  "linkSummary": {
    "targetInternalLinksPer1000Words": 10.3,
    "competitorMedianInternalLinksPer1000Words": 31.1,
    "targetAuthorityCitations": 4,
    "commonInternalSections": { "/seo/": 110, "/learn/": 30, "/blog/": 12 }
  },
  "recommendedOutline": {
    "recommendedWordCountMin": 1850,
    "recommendedWordCountMax": 2450,
    "recommendedH2Count": 11,
    "suggestedH2Sections": ["Optimize on-page SEO", "What is SEO and how does it work?"],
    "suggestedFaqQuestions": ["What is SEO and how does it work?", "Why is SEO important?"]
  }
}
```

### Key-Value Store Outputs
- **`CONTENT_GAP_REPORT.html`**: Self-contained interactive **Visual Dashboard Report** (inline SVG charts, 5-pillar GEO matrix, link intelligence, and 1-click **Print / Save PDF** for client deliverables).
- **`CONTENT_GAP_REPORT.json`**: Complete structured JSON report for programmatic use, n8n/Make, and MCP AI Agents.
- **`CONTENT_GAP_BRIEF.md`**: Clean, ready-to-read Markdown brief that you can hand to writers or paste directly into an LLM prompt.

---

## Use with n8n, Make, or AI Agents (MCP)

### 1. n8n Automation Workflow
Import the ready-made workflow template (`templates/n8n-seo-content-gap-workflow.json`) into n8n to automate:
**Form / Webhook Trigger → Run This Apify Actor → Fetch `CONTENT_GAP_BRIEF.md` → Send to OpenAI / Claude to Draft an Optimized Rewrite Outline.**

### 2. Model Context Protocol (MCP) for Claude / Cursor / AI Agents
Connect Apify's MCP Server and ask your AI assistant:
> *"Run the Competitor Content Gap & SEO/GEO Structure Analyzer on my URL `https://mysite.com/guide` against these 5 competitor URLs, then draft the missing H2 sections and JSON-LD FAQPage schema."*

### 3. Complete Your 3-Step Automated SEO/GEO Suite
- **Find Which Pages Need Refreshing First**: Run **[SEO Keyword Cannibalization & Content Decay Auditor](https://apify.com/shui000/seo-cannibalization-content-decay-auditor)** on your XML sitemap to pinpoint decaying posts and overlapping articles (`KEEP / REFRESH / MERGE / PRUNE`), then feed your top `REFRESH` URLs into this Actor.
- **Scale Competitor pSEO Templates**: Run **[Competitor Programmatic SEO (pSEO) Architecture Template Mapper](https://apify.com/shui000/seo-pseo-architecture-template-mapper)** to reverse-engineer competitor sitemap URL families, Title/H1 formulas, and unexploited pSEO archetypes.

---

## Transparent Pay-Per-Event Pricing

- **`page-analyzed`** (Primary): Charged once per successfully fetched & analyzed URL (target + competitors).
- **`gap-report-generated`**: Charged once when the full competitor gap report and Markdown brief are generated.

Unreachable or failed URLs are **never charged**. Pure async HTTP + `lxml` execution keeps compute usage tiny and runs fast.

---

## FAQ

**Does this Actor require expensive proxies or headless Chrome?**
No. It uses lightweight async HTTP and `lxml` parsing specifically tuned for public editorial, documentation, and landing pages, keeping runtime to a few seconds.

**Can I use it before writing a page (when I don't have a target URL yet)?**
Yes — leave `targetUrl` empty to run in **Content Blueprint Mode**. It analyzes all competitor URLs and returns target word count range, consensus H2 sections, core keywords, Schema.org types, and mined FAQ questions.

**What if one competitor URL times out or returns 404?**
The Actor skips failed URLs gracefully, reports them in `failedUrls`, computes benchmarks from all remaining pages, and does not charge for failed pages.
