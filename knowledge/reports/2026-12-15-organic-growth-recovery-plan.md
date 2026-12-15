# AnariCharge organic growth recovery plan — 2026-12-15

## Outcome targets

- **Organic impressions:** at least **1,000 per day** (7,000 per complete week).
- **Organic CTR:** at least **5.0%**.
- At both targets, the arithmetic outcome is **50 organic clicks per day**. This is a KPI calculation, not a ranking forecast.
- Business outcome remains qualified project enquiries; impressions and clicks are leading indicators, not the north star.


## Current approved freeze — 2026-12-15 to 2027-01-05

The latest user-approved \`ops/FREEZE.json\` is **active from 2026-12-15 through 2027-01-05**, with review on **2027-01-05**. It supersedes the earlier 14-day freeze.

During the freeze, do not create new content or translation pages, perform bulk title/meta changes, merge/delete/301-migrate pages, make site-wide asset/template changes, or edit the homepage. The approved exceptions are CI/validation/facts/inbound-link fixes, deploy/5xx/broken-link fixes, factual corrections followed by \`check-facts\`, and reversible noindex cleanup that removes 0-impression pages from sitemap/LLM surfaces without changing titles.

The growth monitor reads this file strictly and fails closed if it is missing or malformed. While active, it still surfaces diagnostic page opportunities but marks every content action as deferred until **2027-01-06**. It does not edit pages, submit URLs, publish content or send outreach.

The separate 11-page title-test HOLD remains in effect through its own registered data-ready date; expiry of either control does not automatically expire the other.

## What the available evidence says

### GSC baseline snapshot

The latest complete GSC snapshot committed to this operations repository is 2026-12-04, covering **2026-11-05 through 2026-12-02**:

| Metric | Baseline |
|---|---:|
| Impressions | 10,076 / 28 days ≈ 360/day |
| Clicks | 69 / 28 days ≈ 2.46/day |
| CTR | 0.68% |
| Weighted average position | 20.16 |
| Pages with impressions | 315 |

Against that baseline, 1,000 impressions/day requires about **2.8×** the 28-day daily impression average. Moving from 0.68% to 5% CTR is a **7.4×** relative CTR improvement. The combined arithmetic click outcome is about **20×** the baseline daily click volume.

The supplied Search Console chart is later than this stored GSC snapshot. Its right edge appears to be approximately 250–300 impressions/day; that is a visual estimate from the screenshot, not a queryable GSC export. The next authenticated pull must replace this estimate.

### Four documented growth constraints

1. **Exposure is shifting into lower-ranking pages.** The existing trend diagnosis records weighted position worsening from 17.45 to 19.95 and then 23.31 while new long-tail pages dilute the mix. Mature pages losing exposure were not fully offset by the new URLs.
2. **Change volume has made results hard to attribute.** The change-control record reports 336 page changes and 168 title rewrites in one week, alongside country-page redirects and site-wide asset/template changes. The approved freeze was designed to stop this variable churn.
3. **There are near-page-one CTR opportunities.** The 2026-12-04 GSC snapshot identified three non-brand pages with a combined 946 impressions, positions 9.1–13.5, and zero clicks: EV charger maintenance contracts, NEVI grants and AFIR ad-hoc payment requirements. This is a reason to inspect page×query intent and the displayed result, not automatically to rewrite all three titles.
4. **Index coverage needs a fresh source-backed recheck.** The 2026-12-13 workflow record emitted 10.0% as the index coverage trigger value. Earlier partial URL-inspection runs had incorrectly produced 0%/10% figures; audit_latest.py was added to require at least 300 inspected URLs. Do not treat 10.0% as a confirmed current coverage rate until the raw qualifying audit is reviewed.

## Execution order

### P0 — Restore measurement truth (first)

1. Run a fresh GSC export using the property timezone and T+2 finalized boundary. Keep page-dimension totals as the organic KPI; query rows are for diagnosis and can be anonymized.
2. Re-run URL Inspection against the current sitemap. Confirm the selected audit has at least 300 individually inspected URLs and inspect the raw verdict distribution, coverage reasons and sitemap URL count.
3. Reconcile the latest index coverage with the 2026-12-07 80.6% workflow reading and the 2026-12-13 10.0% trigger record. Identify whether the difference is real indexing loss, a sampling/selection change, or a bad source file.
4. Check robots, canonical targets, HTTP status and sitemap membership for the top-impression pages and any large declining cohort.
5. Preserve the source snapshot, date window, dataState, property timezone and pull timestamp with every report. A failed API request must be unavailable, never zero.

**Gate:** no content expansion until the index-coverage discrepancy is explained with a valid full audit.

### P1 — Protect the active title experiment

The registered 11-page experiment starts **2026-12-13**, ends **2026-12-26**, and has data ready **2026-12-28**. During that window:

- Do not change title, H1, meta description, main body or redirects on cohort pages.
- Do not add concurrent site-wide template or asset changes that alter search presentation.
- Capture daily operational incidents separately; do not reinterpret a short-term dip as proof of title-test failure.
- On/after 2026-12-28, evaluate the registered sample and its statistical decision rule before choosing the next cohort.

The growth report now lists these URLs in a separate HOLD section so they cannot consume the actionable opportunity shortlist.

### P2 — Recover CTR on pages already earning impressions

For each candidate, retrieve **page × query** GSC rows and classify the dominant query intent before editing:

- **Position 4–15, weak CTR:** compare the real query with title, H1, visible promise, meta description and the current SERP. Make one controlled change and keep the title/H1/OG/Twitter signals consistent.
- **Position 1–3, weak CTR:** inspect query mix and SERP feature/click displacement first. A title rewrite may not solve the problem.
- **Brand or third-party navigational queries:** exclude from generic CTR experiments.
- **Pages already in the active experiment:** HOLD.

The current page-level report ranks diagnostic candidates; it intentionally does not claim page-level CTR alone proves that a title is wrong.

### P3 — Recover impression breadth and ranking depth

Prioritize mature, previously productive pages whose impressions and positions both declined. For each page:

The weekly monitor also splits impressions by page age: **mature (≥14 days since first Git-added date), new (<14 days), and unknown age**. This is an operational proxy for age, not a substitute for Google's first-crawl/first-index date. Use it to distinguish whether established pages are genuinely recovering or new URLs are changing the site-wide impression mix; unknown-age URLs remain visible rather than being forced into either cohort.


1. Identify the exact query cluster lost, separating broad commercial terms from narrow long-tail terms.
2. Compare the page with current SERP intent and the closest internal competing URL.
3. Add contextual internal links from already indexed, relevant pages using crawlable <a href> links and descriptive anchor text.
4. Strengthen missing decision material: engineering constraints, grid capacity, duty cycle, project economics, compliance evidence, real deployment configurations and original Anari data.
5. Re-measure the affected query cluster and page cohort over a complete window before broadening the change.

Do not create more near-duplicate country, power-rating or scenario pages simply to increase URL count.

### P4 — Earn authority and distribute evidence

Build links to assets that another site has a reason to reference:

- verified deployment case studies with site context, equipment configuration and operational outcomes;
- original cost/TCO calculations and explainable engineering data;
- country-specific compliance or grid-connection references with primary sources;
- partner, association, installer, EPC and CPO ecosystem pages where the relationship is real.

Avoid paid/link-scheme shortcuts and generic mass directory submissions. Record the referring page, destination URL, link status, rel attribute, date and evidence in the backlink ledger.

### P5 — Expand content only when demand and differentiation are proven

A page proposal must carry: target query evidence, search intent, an existing-page collision check, unique information unavailable on current Anari pages, verifiable facts/sources, appropriate internal links and an indexation/quality gate.

The current website should win more qualified clicks from its existing footprint before resuming aggressive production volume. This is consistent with Google's guidance against scaled pages that add little unique user value.

## Weekly operating scorecard

| KPI | Definition | Target / guardrail |
|---|---|---:|
| Impressions/day | GSC page-dimension impressions ÷ complete days | ≥1,000 |
| CTR | GSC page-dimension clicks ÷ impressions | ≥5.0% |
| Clicks/day | GSC clicks ÷ complete days | 50 at both primary targets |
| Weighted position | GSC position weighted by impressions | Trend upward; diagnose by page cohort |
| Index coverage | Indexed verdicts ÷ individually inspected URLs in a qualifying full audit | Explain any >2 pp weekly decline |
| Mature-page impression change | Fixed cohort of established pages | Detect loss masked by new-page growth |
| Change churn | Unique content pages and total HTML touches | ≤60 pages/week; ≤150 touches |
| Title churn | Unique title changes | ≤20/week; one hypothesis per week |
| Homepage churn | Homepage edits | ≤2/week |
| Qualified enquiries | D1 submissions, then human-reviewed lifecycle | Business outcome; never substitute GA4 events |

The growth trend report runs weekly after GSC's T+2 finalization window. The execution status must be failed when a workflow step fails; a green scheduler record is not evidence if the underlying step did not run successfully.

## Release and attribution rules

- One primary optimization hypothesis per week.
- Keep an unchanged comparison cohort where possible.
- Do not change the same page again inside its 14-day observation window except for a verified factual or production defect.
- Do not use unindexed or weakly indexed pages as the sole basis for claiming demand.
- Separate technical indexation failures, query demand, rank/coverage, CTR and conversion. They require different interventions.
- No automatic page edits, IndexNow submissions, outreach sends or production deployment are performed by the growth-trend monitor.

## Evidence and references

Repository evidence:
- knowledge/reports/2026-12-04-gsc-snapshot-and-batch2.md
- knowledge/reports/2026-12-06-geo-gsc-demand-check.md
- knowledge/decisions/2026-12-04-window-or-expand.md
- knowledge/cohorts/2026-12.json
- knowledge/post-freeze-action-queue.md
- ops/FREEZE.json
- ops/CHANGE-CONTROL.md
- scripts/metrics/growth_trend.py

External technical references checked 2026-12-15:
- Google title links: https://developers.google.com/search/docs/appearance/title-link
- Google link best practices: https://developers.google.com/search/docs/crawling-indexing/links-crawlable
- Google spam policies (doorway and scaled content abuse): https://developers.google.com/search/docs/essentials/spam-policies
- Google guidance on generative AI content: https://developers.google.com/search/docs/fundamentals/using-gen-ai-content
