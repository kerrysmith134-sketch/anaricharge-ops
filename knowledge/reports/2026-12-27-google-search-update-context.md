# Google Search 2026-12 update context for AnariCharge

**Research date:** 2026-12-27  
**Scope:** external algorithm context and measurement implications. This is not a causal diagnosis of AnariCharge's traffic loss.

## 1. Verified Google ranking-update timeline

| Update | Verified status | Relevance |
|---|---|---|
| December 2026 core update | Google says rollout began 2026-12-02 and completed 2026-12-18; it applied globally and affected ranking. Google described improvements to understanding/ranking relevant content, including longer and more complex questions, plus personalized results. | The observed GSC comparison window 2026-12-14–20 overlaps the final part of this rollout. This is a plausible external confounder, not proof that the update caused AnariCharge's decline. |
| January 2027 core update | Google preannounced it on 2026-12-16, saying it was scheduled for release in January 2027 and would improve evaluation of content, including freshness and longer/complex questions. The Search Status Dashboard lists the incident as Active, but its update text describes a preannouncement and future January release. | Treat it as an upcoming volatility risk, not as an already completed January rollout. Continue monitoring after the release begins and ends. |

Sources:
- December 2026 core update incident: https://status.search.google.com/incidents/AXrqxXXdtSjj3672ux7X
- January 2027 core update incident: https://status.search.google.com/incidents/fU879N8NogSGvAqh2dqp
- Search Status Dashboard: https://status.search.google.com/

## 2. Google's current generative-search guidance

Google's AI Search guide, last updated 2026-12-02, states that AI Overviews and AI Mode are built on core Search ranking and quality systems. It describes retrieval-augmented generation and query fan-out as part of how AI features retrieve supporting information.

The guide emphasizes:
- Original, expert-led, non-commodity content with a distinct point of view.
- Accurate, current information and clear human-readable structure.
- Crawlability, index eligibility, technical SEO and good page experience.
- Relevant high-quality images/video when they genuinely help users.
- Avoiding scaled content abuse and content written primarily to manipulate rankings or AI responses.

It explicitly says there is no Google Search requirement for special `llms.txt` markup, artificial micro-chunking, exact long-tail phrase coverage, or separate rewrites solely for AI search. It also warns against inauthentic third-party mentions.

Source:
- Google Search generative AI optimization guide: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide

## 3. Implications for the current decline

The 2026-12-14–20 GSC decline overlaps the December core-update rollout, which ended 2026-12-18. That timing makes an algorithm-related ranking change a credible hypothesis, but it is not enough to assign causality. The same period can also contain query-demand changes, country/device mix changes, page-level indexing/canonical changes, seasonality, and measurement delays.

The next diagnosis must use the same property, timezone, exact date windows and data-state rules, with page-level and query-level evidence:
1. Compare 2026-11-24 onward by day, page and query; mark the December rollout boundary at 2026-12-02 and completion at 2026-12-18.
2. Separate brand/non-brand, commercial/informational, product family, geography, device and page family.
3. Identify pages losing impressions versus pages losing position; CTR work is secondary if impressions and ranking coverage are falling together.
4. Check indexing, canonical selection, crawlability, internal links, response status and page experience for the affected URLs.
5. Do not attribute a site-wide change to a core update unless the page/query/time pattern supports it and other causes have been ruled out.

## 4. AI visibility measurement

Google's Search Console generative-AI performance data should be tracked as a separate view. It is a subset of overall Search performance and must not be added to overall totals. The Ops GSC puller enhancement is tracked in PR #32; no authenticated account pull has been completed yet.

Bing Webmaster Tools AI Performance reports visible citation activity across Copilot, Bing AI summaries and selected partner experiences. Its documentation says the data is aggregated, sampled and incomplete; citations are not rankings, clicks, traffic, authority or a causal measure of content changes.

Sources:
- Bing AI Performance documentation: https://www.bing.com/webmasters/help/ai-performance-9f8e7d6c
- Bing AI Performance announcement: https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/

## 5. AnariCharge operating implications

Until the R16 freeze ends on 2027-01-05:
- Keep the website content and page templates frozen.
- Continue read-only GSC, GA4/server-log, indexing, lead-lifecycle and attribution diagnostics.
- Do not create scaled SEO/GEO pages, batch rewrite metadata, or deploy speculative AI-search markup.

After the freeze, if the data and release gates support a controlled experiment, prioritize original evidence that only an EV charging equipment manufacturer/operator can credibly provide: real DC charger specifications and operating envelopes, grid and site constraints, thermal/derating behavior, power-sharing behavior, commissioning and maintenance evidence, interoperability, safety/certification details, and verified project outcomes. Any claims must be backed by approved product and engineering evidence; no customer, performance, certification or project facts may be invented.

## 6. Decision

**Current status: external algorithm context identified; site-specific causality unproven; traffic recovery not verified.**

The immediate deliverable is a trustworthy page/query/day-level GSC comparison plus a separate AI visibility view. Do not change the website based on the calendar coincidence alone.
