"""Shared HTML fixtures for deterministic SEO/GEO extraction and gap analysis tests."""

from __future__ import annotations

import pytest

TARGET_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Technical SEO Basics for Beginners</title>
  <meta name="description" content="Short intro to technical SEO." />
  <link rel="canonical" href="https://myblog.example.com/technical-seo" />
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "Article",
    "headline": "Technical SEO Basics for Beginners"
  }
  </script>
</head>
<body>
  <header><nav><a href="/">Home</a><a href="/pricing">Pricing</a></nav></header>
  <article>
    <h1>Technical SEO Basics for Beginners</h1>
    <p>Technical SEO helps search engines crawl and index your website pages efficiently.</p>
    <h2>Crawling and Indexing Fundamentals</h2>
    <p>Make sure search engine bots can reach your XML sitemap and important pages without errors.</p>
    <p>Monitor crawl budget and fix broken links across your website regularly.</p>
    <img src="/img1.png" alt="Crawl diagram" />
    <img src="/img2.png" />
    <a href="/seo-guide">Internal Guide</a>
  </article>
  <footer><p>Privacy policy and terms of service. All rights reserved.</p></footer>
</body>
</html>
"""

COMPETITOR_1_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Complete Technical SEO Checklist for 2026 (With Audit Template)</title>
  <meta name="description" content="Step-by-step technical SEO checklist covering crawlability, Core Web Vitals, structured data schema markup, XML sitemaps, and AI search readiness." />
  <link rel="canonical" href="https://comp1.example.com/technical-seo-checklist" />
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Article",
        "headline": "Complete Technical SEO Checklist",
        "author": {"@type": "Person", "name": "Jane Doe"},
        "datePublished": "2026-01-15",
        "dateModified": "2026-05-01"
      },
      {"@type": "BreadcrumbList"},
      {
        "@type": "FAQPage",
        "mainEntity": [
          {"@type": "Question", "name": "What is a technical SEO audit?"},
          {"@type": "Question", "name": "How often should you run technical SEO checks?"}
        ]
      }
    ]
  }
  </script>
</head>
<body>
  <main>
    <h1>Complete Technical SEO Checklist for 2026</h1>
    <p>A thorough technical SEO checklist ensures 98% of your critical landing pages stay indexed and fast for both Google and AI search engines.</p>
    <h2>1. Crawling and Indexing Fundamentals</h2>
    <p>Verify XML sitemap submission, robots.txt directives, and canonical tags so search engines index canonical URLs cleanly.</p>
    <ul>
      <li>Check Google Search Console coverage reports</li>
      <li>Audit redirect chains and 404 errors</li>
    </ul>
    <h2>2. Core Web Vitals and Page Speed Optimization</h2>
    <p>Improving Core Web Vitals such as LCP, INP, and CLS boosts page speed and organic rankings by up to 24%.</p>
    <p>Compress images, enable browser caching, and reduce render-blocking JavaScript bundles for faster mobile performance.</p>
    <table>
      <tr><th>Metric</th><th>Good Threshold</th></tr>
      <tr><td>LCP</td><td>Under 2.5s</td></tr>
      <tr><td>INP</td><td>Under 200ms</td></tr>
    </table>
    <h2>3. Structured Data and Schema Markup</h2>
    <p>Implement JSON-LD structured data and schema markup including Article, FAQPage, and BreadcrumbList to earn rich results and LLM citations.</p>
    <h2>4. Internal Linking Architecture</h2>
    <p>Build topical internal linking clusters so link equity flows to high-priority pages and orphan pages are eliminated.</p>
    <h3>How often should you run a technical SEO audit?</h3>
    <p>Most high-growth sites run a full technical SEO audit quarterly and automated checks weekly.</p>
    <a href="/sitemap-guide">Sitemap Guide</a>
    <a href="/cwv-guide">Core Web Vitals Guide</a>
    <a href="https://developers.google.com/search/docs">Google Search Central</a>
    <a href="https://schema.org">Schema.org Docs</a>
    <img src="/cwv.png" alt="Core Web Vitals thresholds chart" />
  </main>
</body>
</html>
"""

COMPETITOR_2_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Technical SEO Audit Checklist: 15 Essential Checks</title>
  <meta name="description" content="Use this actionable technical SEO audit checklist to improve Core Web Vitals, schema markup, mobile usability, and crawl efficiency." />
  <link rel="canonical" href="https://comp2.example.com/seo-audit-checklist" />
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": ["Article", "HowTo"],
    "name": "Technical SEO Audit Checklist"
  }
  </script>
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "mainEntity": [
      {"@type": "Question", "name": "What tools help with technical SEO audits?"}
    ]
  }
  </script>
</head>
<body>
  <article>
    <h1>Technical SEO Audit Checklist: 15 Essential Checks</h1>
    <p>Follow this technical SEO checklist to uncover crawl traps, improve page speed, and strengthen structured data signals across your domain.</p>
    <h2>Crawling, Robots.txt, and XML Sitemaps</h2>
    <p>Audit robots.txt rules and XML sitemap freshness so search engines discover updated pages quickly.</p>
    <h2>Core Web Vitals & Page Speed Performance</h2>
    <p>Measure Core Web Vitals using PageSpeed Insights and optimize server TTFB, LCP, and JavaScript execution time.</p>
    <table>
      <tr><th>Tool</th><th>Purpose</th></tr>
      <tr><td>Search Console</td><td>Indexing & Core Web Vitals</td></tr>
    </table>
    <ul>
      <li>Minify CSS and JS assets</li>
      <li>Serve WebP/AVIF responsive images</li>
    </ul>
    <h2>Schema Markup and Structured Data Validation</h2>
    <p>Validate JSON-LD schema markup with Rich Results Test to guarantee error-free structured data for search and AI answers.</p>
    <h2>Internal Linking and Site Architecture</h2>
    <p>Keep important pages within 3 clicks of the homepage and fix redirect loops through clean internal linking.</p>
    <h3>What is the most important technical SEO factor?</h3>
    <p>Crawlability and indexability come first, followed closely by Core Web Vitals and structured data.</p>
    <a href="/robots-guide">Robots.txt Guide</a>
    <a href="https://web.dev/vitals/">Web.dev Vitals</a>
    <img src="/audit.png" alt="Technical SEO workflow" />
  </article>
</body>
</html>
"""

COMPETITOR_3_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Technical SEO Best Practices & Site Audit Guide</title>
  <meta name="description" content="Master technical SEO best practices: Core Web Vitals, schema markup, canonical tags, internal linking, and mobile-first indexing." />
  <link rel="canonical" href="https://comp3.example.com/technical-seo-best-practices" />
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "Article"
  }
  </script>
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList"
  }
  </script>
</head>
<body>
  <article>
    <h1>Technical SEO Best Practices &amp; Site Audit Guide</h1>
    <p>This technical SEO checklist covers site architecture, page speed, Core Web Vitals, structured data, and crawl optimization.</p>
    <h2>Core Web Vitals and Mobile Page Speed</h2>
    <p>Fast Core Web Vitals scores improve user engagement by 30% and lower bounce rates on mobile devices.</p>
    <ul>
      <li>Preload hero images for LCP</li>
      <li>Avoid layout shifts with explicit image dimensions</li>
    </ul>
    <h2>Structured Data and JSON-LD Schema Markup</h2>
    <p>Structured data clarifies entities for Google Search and generative AI engines like Perplexity and ChatGPT Search.</p>
    <h2>Internal Linking Strategy</h2>
    <p>Strategic internal linking distributes authority across topic clusters and reinforces site architecture.</p>
    <h3>Why does technical SEO matter for AI search?</h3>
    <p>Clean HTML, fast server responses, and JSON-LD schema markup make pages easier for AI crawlers to parse and cite.</p>
    <a href="/blog/internal-links">Internal Links</a>
    <a href="https://developers.google.com/search">Google Docs</a>
    <img src="/schema.png" alt="JSON-LD schema example" />
  </article>
</body>
</html>
"""


@pytest.fixture
def sample_html_pages() -> dict[str, str]:
    return {
        "target": TARGET_HTML,
        "comp1": COMPETITOR_1_HTML,
        "comp2": COMPETITOR_2_HTML,
        "comp3": COMPETITOR_3_HTML,
    }
