# Skill delta proposal — Google Search AI measurement and cross-engine GEO evidence

Created: 2026-12-16  
Status: append-only proposal; runtime .agents/skills sync not yet performed  
Targets: marketing-measurement, geo-ai-visibility

## Runtime boundary
The runtime .agents/skills directory is gitignored and is not in the current GitHub tracked tree. This document is a proposed append-only delta, not proof the live skills have been changed. Apply it in the actual runtime workspace, snapshot, then run strict binding checks. The tracked 2026-12-06 skill snapshots are historical.

## Current official search surfaces

### Google Search generative AI
The Search Analytics API reference updated 2026-12-09 supports scope=generativeAi with type=web. Page/date grouping and ungrouped property aggregates are supported. Metrics are clicks, impressions and CTR; data begins 2026-05-18. Average position is not returned for this scope. Individual AI queries are not exposed. With dataState=all and date grouping, metadata.first_incomplete_date marks the first incomplete date. Search Analytics may return top rows instead of guaranteeing all rows, so property totals should use an ungrouped query.

Sources:
- https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- https://developers.google.com/search/blog/2026/12/search-generative-ai-insights

Search Console Insights AI query groups / impression share are a separate UI feature. Google says rollout is gradual; groups aggregate semantically similar queries and show impression share as a five-range band when impressions exceed 100. Individual questions are withheld for privacy. Do not assume this UI is available for anaricharge.com until verified in the property's account.

Google's official guide says AI Overviews and AI Mode are rooted in core Search ranking and quality systems and retrieve from the Search index using grounding/RAG. Query fan-out may expand the original request, but this does not justify publishing paraphrase variants or doorway pages. No special AI-only schema is required. Prioritize index eligibility, helpfulness, unique first-hand evidence, and clear entity facts.

Sources:
- https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- https://developers.google.com/search/docs/fundamentals/gen-ai-attribution-factuality

### Bing / Copilot
Bing Webmaster Tools AI Performance measures citation activity, cited pages and grouped grounding queries across Copilot, Bing AI summaries and supported partner experiences. It is not a ranking report, not a complete log of every answer and not causal attribution. Grounding queries are grouped phrases, not verbatim user prompts. A newer preview includes Intents, Topics, Citation Share and Compare; keep those preview fields explicitly labelled and do not treat citation share as rank or lead conversion.

Sources:
- https://www.bing.com/webmasters/help/ai-performance-9f8e7d6c
- https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a
- https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/

### ChatGPT Search / OpenAI
OAI-SearchBot is used for ChatGPT Search discovery; GPTBot is a separate crawler for potential model training; ChatGPT-User is a user-initiated fetch agent. Robots/WAF policies must distinguish these user agents. A successful user fetch does not prove the site is indexed for ChatGPT Search.

Source:
- https://developers.openai.com/api/docs/bots

### Perplexity
PerplexityBot is for search indexing/citations; Perplexity-User is user-triggered fetch. Published IP/WAF guidance is separate. Do not confuse a user fetch with persistent search-index eligibility.

Source:
- https://docs.perplexity.ai/docs/resources/perplexity-crawlers

### Claude
Anthropic's Web Search tool gives Claude access to current web content and returns citations from search results. Public documentation explains the tool interface and citation outputs, not a stable publisher-facing ranking formula. Do not invent Claude ranking factors; sample exact queries and cited sources instead.

Source:
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool

## Append to marketing-measurement

1. Keep standard Google Web metrics and Google Search generative AI metrics separate in data and reporting.
2. Query Search Analytics with scope=generativeAi and type=web. Request ungrouped property totals plus page and date dimensions.
3. Record property, window, pull timestamp in property timezone, dataState, first_incomplete_date, request scope/type, row count and API status/error.
4. Never report generative AI average position; the API does not return it.
5. Never infer missing queries as zero. Individual AI queries are privacy-restricted. Use Search Console Insights AI query groups only when the account UI is actually available, and report their grouped nature and impression-share range.
6. Do not sum page rows to claim complete property totals. Search Analytics may return only top rows. Use the ungrouped aggregate for property totals.
7. Successful API response with no rows = no_rows_returned / unknown, not proof of zero demand. Keep auth/API errors separate from empty data.
8. GSC AI clicks/impressions are top-funnel discovery signals, not leads. D1 submissions + lead lifecycle remain inquiry truth; SAL, SAQO and verified Pipeline are commercial outcomes.
9. GA4 remains diagnostic unless consent, sampling, internal traffic and event semantics are revalidated for the exact period.
10. Bing AI Performance is citation activity, not ranking or a complete answer log. Save exports and preserve platform/date/query grouping labels.
11. ChatGPT Search, Claude web search, Gemini/Google Search and Perplexity are separate surfaces. Do not combine counts into one synthetic "AI visibility" score.

## Append to geo-ai-visibility

1. Model the evidence chain as crawl access → index inclusion → retrieval eligibility → citation selection → source attribution → factual absorption → buyer action. Evidence at one stage does not prove the next.
2. Every sample logs engine/surface/model if known, date/time, locale, exact query, login/session condition, new-session flag, cited URLs, cited text, factual accuracy, and next verification.
3. Re-sample the same query + engine + locale at least 8 times in independent sessions before publishing a citation-rate estimate. Report numerator, denominator and engine-specific limits.
4. Separate citation selection (whether Anari is cited) from factual absorption (whether specs, product type, country/customer count, delivery limits and disclaimers are correct).
5. For OpenAI and Perplexity, test indexing crawlers and user-requested fetch agents separately; verify the published IP ranges and Cloudflare/WAF result. Robots.txt alone does not prove fetchability.
6. For Google, use official scope=generativeAi metrics where accessible. For Bing, use AI Performance exports and label them citation activity. For Claude and Perplexity manual checks, keep query-level sample evidence. Never call these ranking positions.
7. Do not claim llms.txt, FAQ schema, special AI schema, keyword density, answer-block formatting or "GEO rewriting" guarantees citation. These may aid clarity/discovery but do not prove retrieval or causal impact.
8. Prioritize first-party Anari proof: real site design assumptions, power/load profiles, PV/BESS sizing boundaries, integration and commissioning evidence, operating cases, dated product parameters and trade-offs. Publish only approved and auditable facts.
9. Keep canonical facts at 22 countries / 100+ customers; never 30+ countries. Specs and claims must agree with the current fact library.
10. During R16 site freeze 2026-12-15 through 2027-01-05, diagnostics and internal draft recommendations only; no content/template changes under a GEO pretext.

## Research interpretation and falsifiers
- Official platform docs are policy/measurement evidence, not disclosure of proprietary ranking models.
- Recent 2026 GEO studies include preprints on citation drivers and citation absorption. Treat these as hypotheses rather than universal "algorithm rules"; methods and datasets differ, and they are not substitutes for platform docs.
- Falsifier: if repeated independent sampling shows no stable relationship between Anari's first-party evidence and retrieval/citation/accuracy, don't claim the content format caused visibility.
- Acceptance: every GEO statement can be traced to platform + date + query + URL + sample count, and buyer-relevant facts are independently checked.

## Experimental control
- This is a new post-baseline intervention dated 2026-12-16. It is a confound for the 2026-12-01 skills upgrade experiment that is due for formal judgment on 2026-12-28. Do not change its registered window or claim causality.
- Keep the 11-page 2026-12-13 to 2026-12-26 cohort locked. No early judgement or edits.
- Use 14-day windows for process adoption; use 28-day and lead lifecycle windows for commercial impact. Low lead counts are descriptive, not conversion-rate evidence.

## Runtime application checklist
- [ ] Read the current runtime marketing-measurement and geo-ai-visibility SKILL.md files.
- [ ] Append the clauses above without replacing existing skill text.
- [ ] Run snapshot_skills.py and record output hashes.
- [ ] Run skill_binding_check.py --strict plus relevant conflict/freshness checks.
- [ ] Add exact skill names, methods and card IDs to run_log for each task.
- [ ] Run skill_adoption.py --since 2026-12-16 --write; report self-attested load, file presence, and text mentions as separate metrics.
