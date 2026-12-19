# AnariCharge AI Growth Army — Operating Model v1

> Date: 2026-12-19  
> Scope: `anaricharge.com` + `anaricharge-ops` only.  
> Status: strategy / operating design; not a runtime deployment or production authorization.  
> North Star: create a compounding system that repeatedly turns verified market demand into human-accepted qualified project opportunities (SAQO), attributable pipeline, and won revenue.

## 1. Executive decision

The team must stop optimizing for visible activity as a proxy for growth. Content count, outreach count, social posts, indexed URLs, AI mentions, and agent runs are diagnostic inputs—not the business outcome.

The growth system should optimize this chain:

`Market signal → ICP/account qualification → evidence pack → GTM mission → approved distribution → inquiry → human qualification → SAQO → pipeline → quote → won/lost → learning`

Every meaningful action must be connected to an account, a query/page, a commercial hypothesis, or a measurable sales outcome. If an agent cannot state which step of this chain it advances, it should not receive execution priority.

“Exponential growth” is an aspiration, not a forecast. The system should create compounding effects through reusable evidence, better account selection, repeatable campaigns, faster learning, and lower marginal cost per qualified opportunity. It must not promise an exponential rate.

## 2. Current baseline and constraints

This section deliberately separates stored observations from current live data.

| Area | Latest repository-backed observation | Interpretation |
|---|---|---|
| Search outcomes | `ops/goal-activation.json`, dated 2026-12-17: 3,199 weekly impressions, 11 clicks, 0.34% CTR, weighted position 23.19; previous week 3,910 / 23 / 0.59% / 22.12 | The recorded search trajectory was deteriorating. This is a dated snapshot, not a 2026-12-19 live pull. |
| Business outcomes | 2026-12-18 D1/lifecycle replay: 2 records, 1 SAL, 1 SAQO, USD 80,000 confirmed pipeline, 0 Won | Sample is far too small for conversion rates. D1 is inquiry truth; human lifecycle is SAQO truth. |
| Content attribution | `/products/aquila` is the only direct page-path evidence (1 SAL); the USD 80k SAQO has no `content_path` or `attr_first` and remains unattributed | Do not credit a page or content cluster for this SAQO. |
| Marketing activity | `ops/outreach-ledger.jsonl` records 41 evidence-backed historical actions; team-board snapshot dated 2026-12-18 records 6 referring domains | Activity and link counts are not SAQO. Active referring-domain evidence still needs its source ledger to be independently checked. |
| Team execution | The team board still contains overdue and review-state items. `ops/TASK-TIERS.json` is dated 2026-12-04; `ops/schedule-ids.json` is a 2026-12-07 snapshot | These are not proof of the live scheduler or current runtime agent configuration. |
| Skills | The repository contains a 2026-12-06 skills snapshot. The live `.agents/skills/<name>/SKILL.md` runtime was not available for this audit | A stored skill is not a loaded skill. Runtime loading must be verified at task start. |
| Site change control | `ops/FREEZE.json` remains active through 2027-01-05 | No expansion, mass title/meta changes, migrations, template-wide changes, or homepage changes during the freeze. |

**Main diagnosis:** the team has many production activities, but the commercial feedback loop is weak. Its highest-value deficiencies are (1) no reliable account-level signal-to-opportunity pipeline, (2) insufficient direct evidence connecting content and campaigns to SAL/SAQO, (3) incomplete consent-safe attribution, (4) skill/runtime and schedule drift, and (5) tasks still rewarded by output volume.

## 3. North-star metric hierarchy

### Tier 0 — Business outcome (decision metrics)

1. New human-confirmed SAQO count.
2. Confirmed SAQO pipeline value (USD), with stage and evidence.
3. Won revenue and gross profit, when available.
4. Time from inquiry to first meaningful human response.
5. Opportunity progression: inquiry → SAL → SAQO → quote → won/lost.

These are the final measures of the growth engine. Do not infer SAQO from lead scores, page visits, marketing consent, AI mentions, or calculator usage.

### Tier 1 — Qualified demand

- D1 submissions, deduplicated by `submission_id`.
- Number of inquiries with verified company, contact, country/market, buyer role, project type, project scope, timing/trigger, and next step.
- SAL / SAQO counts confirmed by Sales.
- Qualified target accounts with a verified project trigger.
- Meetings, RFQs, tenders, site-secured projects, and quote requests where source evidence exists.

### Tier 2 — Demand capture and visibility

- GSC page-dimension impressions, clicks, CTR, and weighted position.
- Page × query commercial-intent coverage.
- Google Search Console generative-AI visibility and impressions/clicks where the report is available to the property.
- AI referral sessions and inquiries measured separately by referring engine and campaign, with consent and attribution limitations explicitly represented.
- High-intent account engagement and commercial CTA activity.

### Tier 3 — Production diagnostics (never north-star substitutes)

Article count, social post count, cold-email count, indexation count, number of agents, skill count, prompt count, and automation run count. These can help diagnose throughput, but cannot be used as a success claim without downstream evidence.

**Small-sample discipline:** report counts, not percentages, when cohorts are too small or immature. Missing data is unknown, not zero.

## 4. Team topology: six operating pods, one command layer

Do not create dozens of independent agents with overlapping responsibilities. Keep the current R1–R6 ownership model, but turn it into six outcome-linked pods with specialist agents underneath.

| Pod | Accountable lead | Core responsibilities | Required output |
|---|---|---|---|
| Growth Command | R1 | Strategy, market/ICP priority, mission queue, resource allocation, weekly review, stop/continue decisions | One ranked mission queue with owner, hypothesis, expected SAQO contribution, and acceptance test |
| Market & Account Intelligence | R1 with A05/A06 capability | Country and segment intelligence, project/tender triggers, target account research, buyer-role mapping, evidence verification | Qualified account dossier with trigger, source, freshness, confidence, and next best action |
| Search & AI Discovery | R2 with A18/E5 capability | Technical SEO, query demand, commercial page opportunities, Search Console AI reporting, crawler/accessibility checks | Page × query opportunity map and measurable discovery report |
| Commercial Proof & Content | R3 | Product/solution evidence, technical explainers, cost models, case studies, objection handling, sales enablement | Evidence-backed asset brief and finished asset with claims, source links, CTA, and intended buyer stage |
| Partnerships & Distribution | R4/R5 | Editorial relationships, partner co-marketing, community intelligence, high-quality distribution, account-specific outreach proposals | Approved distribution plan, contact rationale, suppression/privacy check, and provider receipt after approval |
| Revenue Operations & Conversion | R6 | D1, lifecycle ledger, Brevo Deals, response SLA, attribution, lead quality, pipeline reconciliation, conversion diagnosis | Reconciled funnel and opportunity feedback report with provenance and unresolved gaps |

**Cross-cutting functions:** a Growth QA/Verifier capability checks facts, source quality, permissions, skill loading, and acceptance evidence; a Knowledge Engineer converts validated outcomes into skills and evaluation cases. These are capabilities, not additional teams that create more meetings.

### Role boundaries

- **R1 is the mission owner, not the content factory.** R1 chooses the highest-value bottleneck and stops low-value work.
- **R2 owns discovery and technical eligibility, not bulk content production.**
- **R3 owns original commercial proof, not article quotas.**
- **R4 owns relationships and partner distribution, not sending volume.**
- **R5 owns listening, community insight, and approved distribution, not automatic public posting.**
- **R6 owns evidence and revenue truth, not vanity dashboards.**

A05, A06, A18, A32, A33 and other specialists should be mapped to these pods only after the live runtime roster and scheduler are inspected. Do not assume a stale task-tier or schedule snapshot is live.

## 5. Universal Growth Mission contract

All L2/L3 work should use one standard mission envelope. This is the key step from a collection of agents to an agentic operating system.

### Required fields

- `mission_id`, created time, owner pod, accountable human, tier, status.
- Target segment, country/market, buyer role, product/solution.
- Trigger: what happened that makes action timely (tender, site acquisition, fleet electrification, new charging network, grid constraint, project financing, procurement event, etc.).
- Hypothesis: why this account/query/page may produce a qualified project opportunity.
- Evidence: exact source URL, publisher, observed date, capture date, relevant excerpt/data, confidence, expiry/freshness, and falsifier.
- Commercial fit: estimated project scale only when grounded; unknown values stay unknown.
- Intended outcome and primary KPI, guardrails, observation window, and failure/stop condition.
- Required skills: exact runtime path, version/hash, loaded/not-loaded result.
- Proposed actions: target asset, CTA, channel, message rationale, UTM, owner, and permission state.
- Approval state and approved scope.
- Execution receipt: provider/job identifier, timestamp, result, bounce/failure/suppression/reply, and follow-up task.
- Business feedback: D1 submission, lifecycle ID/status, qualification completeness, Brevo Deal ID/stage, pipeline value, quote, Won/Lost reason.
- Learning record: keep/change/stop decision, KPI delta, cards cited, skill change, and 14-day verification date.

### Mission state machine

`NEW → EVIDENCE_CHECK → QUALIFIED → PLAN_READY → HUMAN_REVIEW → APPROVED → EXECUTED → RECEIPT_VERIFIED → BUSINESS_OUTCOME_LINKED → LEARNED`

Terminal states: `REJECTED`, `BLOCKED`, `EXPIRED`, `INCONCLUSIVE`.

No action can jump from `PLAN_READY` to `EXECUTED` when it sends an external message, posts publicly, submits a form, spends budget, changes a live site, or mutates production data. Those actions require an explicit approval record.

## 6. The six growth engines

### Engine A — Account-based project acquisition

This is the most important new capability for high-value B2B charging and storage projects.

1. Build account universes by buyer segment: CPO/charging-network operator, EPC/system integrator, fleet/depot operator, distributor/channel partner, energy/project owner.
2. Collect project triggers from official tenders, procurement notices, planning/permit records, company announcements, site openings, fleet conversions, and credible trade publications.
3. Resolve the organization and domain; identify buyer roles and publicly documented contact routes.
4. Score evidence separately from fit: company/role fit, project trigger strength, scale, urgency, geography, and confidence.
5. Build one account dossier and one specific value hypothesis before proposing outreach.
6. Create a personalized first-touch/follow-up proposal with source-backed rationale; run privacy, suppression, duplicate, and deliverability checks.
7. Send only after the required human authorization; capture provider receipt, reply, bounce, unsubscribe, meeting, and next step.
8. Feed meetings and opportunities back into account scoring and the relevant market playbook.

**Do not optimize for list size.** Optimize for the count of verified project accounts, qualified conversations, and SAQO pipeline. A small, evidence-rich target set is preferable to a large unverified list.

### Engine B — Commercial SEO and AI discovery

- Use GSC page-dimension totals for the search outcome baseline and page × query data for diagnosis.
- Prioritize pages already earning commercial-intent impressions; distinguish demand, ranking, CTR, indexation, and conversion problems.
- Build content around real buyer questions and Anari engineering evidence: power range, grid constraints, charging throughput, site design, uptime/O&M, CAPEX/OPEX assumptions, BESS integration, commissioning, compliance, and lifecycle economics.
- Treat each asset as a sales instrument: buyer stage, evidence, objection addressed, CTA, linked product/solution, and source attribution.
- During the active R16 freeze, operate read-only and prepare evidence-backed briefs only. Do not publish new pages or make prohibited site changes.

**Current Google guidance:** generative AI experiences are grounded in Google's Search index and core ranking/quality systems; query fan-out can retrieve related subtopics. Google's December 2, 2026 guide says to prioritize original, useful, non-commodity content and technical eligibility—not AEO/GEO hacks. It specifically says special `llms.txt` files, chunking, AI-only rewrites, inauthentic mentions, and special schema markup are not requirements for Google Search AI visibility. Use the actual Search Console generative-AI performance report rather than third-party claims of internal ranking metrics.

### Engine C — GEO / answer-engine visibility

- Separate Google AI Overviews/AI Mode, ChatGPT Search, and other engines. Do not combine them into one “GEO score”.
- For Google, add the Search Console generative-AI performance report to the measurement plan when the property exposes it. Keep it distinct from the standard Search Analytics API data.
- For ChatGPT Search, verify `OAI-SearchBot` accessibility independently from `GPTBot`; do not confuse `ChatGPT-User` with the search crawler.
- Maintain a fixed, high-intent query set by buyer role, project type, country, power range, and buyer stage. Re-sample consistently and report query-level citation counts with sample sizes.
- Audit factual representation: source accuracy, product capabilities, certification scope, project proof, and whether the cited page actually supports the claim.
- Track downstream referral and D1 inquiry separately. A mention or citation is not a lead; a referral visit is not an SAQO.

### Engine D — Commercial proof and content

Prioritize reusable proof assets instead of high-volume generic articles:

- Verified deployment and customer evidence, with client permission and precise claim boundaries.
- Technical product comparisons across Anari's own product range, with no competitor callouts.
- Engineering calculations, sizing assumptions, grid constraints, site layouts, operating scenarios, and cost models with transparent assumptions.
- Procurement and compliance explainers grounded in current primary sources.
- Case studies that distinguish measured values, customer-provided data, engineering estimates, and assumptions.

Every asset needs a claim table, source URLs, last-verified date, page/account target, buyer objection, CTA, and QA approval. Unverified customer claims, certifications, and performance figures must be rejected.

### Engine E — Conversion and lifecycle

- Treat D1 `submissions` as the inquiry source of truth; do not substitute GA4 `generate_lead`.
- Keep the six-condition SAQO gate human-confirmed.
- Ensure every inquiry can be traced through D1, lifecycle ledger, Sales owner, and Brevo Deal.
- Enforce first-response SLA and next-step ownership; alert on stale unassigned inquiries.
- Reconcile SAL and SAQO stages in Brevo. A default Deal stage is not evidence that an opportunity progressed.
- Preserve marketing subscription consent separately from analytics consent and service-contact processing.
- Resolve the last-touch attribution/privacy policy decision with the policy owner and reviewer before modifying collection behavior. Do not infer historic analytics consent from D1.

### Engine F — Partner and distribution

- Build a small number of repeatable partner plays: EPC/system integrator enablement, distributor toolkits, charger + BESS solution briefs, and project-specific editorial/technical contributions.
- Evaluate a channel by relevant target-account reach, qualified response, verified referral traffic, and eventual SAQO—not submission counts or domain counts alone.
- Maintain editorial and community contribution quality; avoid automated low-value comments, purchased placements, link schemes, and repeated templated messages.
- Public posts, media pitches, directory submissions, and outbound messages remain approval-gated.

## 7. Autonomy and safety levels

| Level | Agent may do | Examples |
|---|---|---|
| A0 — Observe | Read approved sources and report facts | GSC snapshots, public tenders, D1 read-only, site status |
| A1 — Prepare | Create internal drafts and proposals | Account dossiers, content briefs, GTM plans, email drafts |
| A2 — Approved execution | Execute only the exact approved scope | Send approved email, submit an approved form, publish an approved asset |
| A3 — Bounded automation | Run reversible, low-risk recurring tasks with monitoring | Refresh internal reports, deduplicate queues, classify replies, alert on SLA breaches |

Always require explicit approval for sending externally, public posting, directory/form submission, paid media spend, production database mutation, site deployment, deletion, or changing schedules/credentials. Approval is scoped to the action, audience, content, budget, and time window; it is not blanket permission.

## 8. Work sequence: build the flywheel in controlled stages

| Stage | Priority | Deliverable | Acceptance condition |
|---|---|---|---|
| 0. Reset command and truth | P0 | Current GSC/D1/Brevo reconciliation, live schedule/runtime-skill inventory, stale-task cleanup, unified Mission schema | Every number has a source/window; live agents and schedules are identified; no stale snapshot treated as current |
| 1. Account-signal pilot | P1 | Evidence-backed account dossiers and proposed GTM missions for a narrow ICP/country pilot | Every account has verified entity, trigger, buyer role, source, date, fit rationale, contact route, and next action |
| 2. SDR execution loop | P1 | Review queue → scoped approval → provider receipt → reply classification → Sales task → Deal linkage | No unapproved send; every outbound attempt has an immutable receipt; positive replies map to a Sales task |
| 3. Commercial proof engine | P1 | Product/solution/cost/case asset backlog ordered by account and query intent | Every asset has source-backed claims, buyer stage, CTA, page target, and measurable hypothesis |
| 4. Discovery and GEO measurement | P1 | GSC AI report + fixed engine/query set + crawler eligibility + referral evidence | Engine-level visibility is separated; sample sizes are explicit; citations are verified as supporting facts |
| 5. Conversion and RevOps closure | P1 | D1/lifecycle/Brevo alignment, consent-safe attribution decision, first-response SLA | D1 → lifecycle → Deal → quote → outcome links are auditable; missing attribution remains unknown |
| 6. Learning and replication | P2 | 14-day mission evaluation, skill changes, reusable regional/segment playbooks | Only successful, verified plays are replicated; failed hypotheses are recorded and rolled back |

### First controlled pilot proposal

After Stage 0 data and permissions are ready, run one pilot—not a broad launch—with:
- one buyer segment;
- one region/country cluster;
- one trigger class (for example, verified CPO/EPC project or tender signals);
- a small, human-reviewed account cohort;
- one evidence asset and one personalized channel path;
- pre-registered success and stop conditions.

Do not start with simultaneous country expansion, new content volume, social automation, and paid ads. That would create attribution contamination and make it impossible to know what worked.

## 9. Required upgrades to the operating system

The following are engineering requirements for subsequent iterations, not claims that they are already implemented:

1. **Mission/Account/Evidence/GTMPlan/ProposedAction data model** with immutable identifiers and explicit provenance.
2. **Runtime Skill Preflight**: record actual `.agents/skills/<skill>/SKILL.md` path, content hash, and loaded status before each L3 run. Missing skill = BLOCKED, not “implicitly used”.
3. **Mission Queue**: ranked by expected SAQO/Pipeline impact, confidence, effort, risk, and time-to-feedback; only one active P0 mission per pod.
4. **Approval Gateway**: authorization bound to action, target list, content, budget, provider, and expiry; no direct agent-to-provider send path without approval.
5. **Execution receipts**: provider acceptance, delivered/bounced, suppression/unsubscribe, reply, post URL, form receipt, and subsequent task/Deal IDs.
6. **Attribution contract**: first-touch, last-touch, content path, campaign, consent state, and service-contact basis are distinct fields with known/unknown semantics.
7. **Outcome ledger**: D1 inquiry, human lifecycle, Brevo Deal, quote, pipeline value, Won/Lost and loss reason linked to mission/account/source.
8. **Evaluation harness**: backtests on known SAL/SAQO/Won examples, negative controls, no-PII regression, sample-size guards, and 14-day outcome checks.
9. **Manager dashboard**: active missions, qualified accounts, pending approvals, new D1, SAL/SAQO, pipeline, first-response SLA, channel receipts, and blockers—never a wall of agent activity counters.

## 10. Queue and change-control decisions

- Current R16 Website freeze remains active through 2027-01-05. This operating model does not authorize site edits, publication, page migrations, or template changes.
- The current board's first unresolved review item includes outbound follow-up/form actions that require user authorization. Do not send or submit anything under the broad “continue” instruction alone.
- Current tracked `TASK-TIERS.json` and `schedule-ids.json` are snapshots, not proof of live schedules. Inspect the user's runtime environment before changing them.
- Runtime `.agents/skills` could not be inspected in this repository-only review. No skill is claimed to have been loaded or upgraded.
- The current repository interface does not expose the owner's local scheduler, secrets, browser session, or live data credentials. Use the owner's authenticated environment for the required runtime inventory and official data pulls.

## 11. External primary references reviewed (2026-12-19)

1. Google Search Central, [Optimizing your website for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide), last updated 2026-12-02. Core Search systems, query fan-out, useful non-commodity content, GSC AI performance reporting, and the limits of alleged GEO hacks.
2. Google Search Central, [Attribution and factuality in Search generative AI features](https://developers.google.com/search/docs/fundamentals/gen-ai-attribution-factuality). Explains Search grounding, query fan-out, corroboration, and source attribution.
3. Google Search Central, [Spam policies for Google web search](https://developers.google.com/search/docs/essentials/spam-policies). Includes scaled content abuse rules for unoriginal mass-generated content.
4. OpenAI, [Overview of OpenAI Crawlers](https://developers.openai.com/api/docs/bots). Distinguishes `OAI-SearchBot`, `GPTBot`, and `ChatGPT-User`.

## 12. Definition of done for this blueprint

- The team topology, owner boundaries, mission state machine, metrics hierarchy, autonomy controls, and stage order are documented.
- Current repository-backed blockers and dated observations are explicit.
- This document does not claim to modify runtime agents, schedules, website pages, or production data.
- Subsequent implementation must create a code change, test evidence, independent review, owner-local CI result, and a traceable PR for each bounded capability.
