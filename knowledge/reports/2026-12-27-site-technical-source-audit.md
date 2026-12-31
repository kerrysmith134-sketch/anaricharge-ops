# AnariCharge technical SEO source audit — 2026-12-27

**Repository snapshot:** `kerrysmith134-sketch/anaricharge-website` main `8fde47d0dd628c90fcc3020d2450d61ff309177b`.  
**Scope:** read-only source audit. This is not a live production crawl, Search Console URL Inspection, or proof of Google indexing.

## 1. Sitemap integrity

- `site/sitemap.xml` contains **313 URL entries**, all unique.
- Every sitemap URL resolves to a corresponding tracked source file in the website repository tree: **313/313**.
- All 313 URL blocks have hreflang alternates; **861 alternate links** were checked.
- No alternate target is missing from the sitemap and no non-reciprocal alternate pair was found.
- `/lp/turnkey-cpo/` is intentionally `noindex,follow` and is not in the sitemap.
- No `/apps/` URLs appear in the sitemap; the app pages are handled separately by their page-level noindex policy.

## 2. Robots policy

`site/robots.txt`:
- Allows `/` to general crawlers.
- Explicitly allows Googlebot, Bingbot, Google-Extended and the listed retrieval/answer crawlers.
- Blocks GPTBot, CCBot and Bytespider for model training.
- Publishes `https://www.anaricharge.com/sitemap.xml`.

No source-level robots disallow was found that blocks the main commercial page families. This does not prove that the deployed robots file matches this commit or that crawlers have fetched it successfully.

## 3. Commercial-page spot check

| Page | Canonical / robots | Title and H1 | Structured-data date |
|---|---|---|---|
| `/cost/` | Self canonical; index, follow | Cost title and DC fast-charging cost H1 | TechArticle 2026-12-13; FAQPage 2026-11-17 |
| `/products/` | Self canonical; index, follow | DC charger portfolio title and hardware H1 | WebPage 2026-12-13; FAQPage 2026-11-19 |
| `/turnkey/` | Self canonical; index, follow | Turnkey EPC title and seven-module H1 | WebPage 2026-11-27; FAQPage 2026-11-14 |
| `/maintenance/` | Self canonical; index, follow | O&M title and service-scope H1 | WebPage 2026-11-16; FAQPage 2026-11-14 |
| `/lp/turnkey-cpo/` | Self canonical; noindex, follow | Landing page | Excluded from sitemap as expected |

The multiple `dateModified` values on pages such as `/cost/` and `/products/` belong to different JSON-LD entities (for example TechArticle/WebPage and FAQPage), not duplicate values on the same entity. No defect is inferred from that difference alone.

## 4. Canonical company facts

`site/data/company-facts.json` at this website commit is version `2026-11-22` and lists:
- Canonical contact email: `kerry@anaricharge.com`
- Inquiry URL: `https://www.anaricharge.com/inquiry`
- Product scope: 20–1200 kW DC charging and 120–418 kWh liquid-cooled LFP BESS.

The older `sales@anarienergy.com` value in Ops `AGENTS.md` is not corroborated by this current canonical company-facts file; keep it `not_verified` until the owner confirms the operational sales mailbox. Do not use it for new outbound.

## 5. Findings and limits

**No obvious source-level sitemap, hreflang, robots or self-canonical defect was found in this snapshot.** This reduces the likelihood of a gross source configuration problem, but does not rule out:
- Production deployment mismatch.
- Google-selected canonical differing from declared canonical.
- Crawling/indexing failures for individual URLs.
- Ranking or query-demand changes during the December 2026 core update.
- Page experience, server response, rendering or structured-data warnings visible only in live systems.

The latest sitemap `lastmod` value is 2026-12-15. That is consistent with the content freeze, but should not be interpreted as a Google freshness signal or as evidence of a problem.

## 6. Next read-only checks

1. Compare production `robots.txt` and `sitemap.xml` responses against this exact source commit.
2. In GSC, inspect Google-selected canonical and indexing state for pages with the largest impression loss.
3. Compare daily page/query impressions and average position around 2026-12-02 and 2026-12-18.
4. Check server status/latency and mobile page experience for the affected commercial pages.
5. Keep all site edits frozen through 2027-01-05. Do not change metadata, page templates or sitemap based on this source audit alone.

**Decision:** source-level technical SEO baseline appears structurally sound; site-specific traffic decline remains unproven without fresh GSC and production crawl evidence.
