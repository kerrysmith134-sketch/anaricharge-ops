# Growth recovery mission — 2026-12-26

## Mission
- mission_id: MC-20261226-SEARCH-AND-LEAD-RECOVERY
- owner_pod: R1 Growth Command + R2 Search & AI Discovery + R6 Revenue Operations
- ICP: B2B CPO / EPC / fleet depot operators / charging infrastructure investors
- market: global; market allocation not changed in this observation
- target_surface: existing commercial-intent pages on anaricharge.com; no new pages during R16
- status: EVIDENCE_CHECK
- authorization: A0 Observe / A1 Prepare only; no publish, deployment, outbound, public post, budget, production write, or schedule change authorized by this record

## User-approved outcome targets (2026-12-26)
- Google organic impressions: >= 1,000/day
- Google organic clicks: >= 20/day
- D1 submissions: >= 30/month
- At 1,000 impressions and 20 clicks, implied CTR is 2.0%. This is arithmetic, not a forecast.
- At 20 clicks/day over a 30-day month, 30 D1 submissions would mathematically require 5% click-to-submission. This is a planning ratio only; current conversion performance is UNKNOWN and must not be inferred from the low D1 sample.
- North-star quality remains sales-confirmed SAL / SAQO, traceable pipeline and won gross profit. Spam, duplicates and non-project enquiries do not count as qualified outcomes.

## Verified repository inputs
- anaricharge-ops main: 5967f3dfaa2fc814777927a3f192e908e661fc7c (2026-12-25 14:02:14Z)
- anaricharge-website main: 8fde47d0dd628c90fcc3020d2450d61ff309177b (2026-12-24 03:05:28Z)
- Ops AGENTS.md blob: 11eb8e747844679389c50ad9c0db808411d13a8c
- Ops PLAYBOOK.md blob: de947680b9eaf7e4abf4e1e2e80726ff5fefed0f
- Ops INDEX.md blob: 3da4e0cf56878067fce313863e8a5e6f4ded08cd
- Ops STATUS.md blob: ebd292a10df29491e365776204af7ebdb7b59be9
- Ops FREEZE.json blob: ee6badd3c4fa61a5b5291a94d21b153736c1f95f
- Ops experiment registry blob: d6c818fc745dd4806dae18b3e47cfacae3ebd32f
- Ops goal activation blob: 4012b5fe465a0ddc1ad72ab18de810bfa937c5b8
- Website site/AGENTS.md blob: bca02adaedc72a2daadb3aa9c29bb40ad5c2f48d
- Website fact-library.json blob: 147f1cf1a8c0e735e23487614ec9746fcf2d16e3
- Website system-capabilities.json blob: 907795f25419d251a5d8b8ea9d2df8933260183c
- GSC script blob: 2e5dac384ce24d02d13fa509cc10fc1532445647
- run_log.py blob: 1c17cd042365098d68827d7d517a61fdb56ce773

## Search evidence and limits
- Latest committed outcome dashboard snapshot: window 2026-12-14..2026-12-20; 1,999 impressions, 7 clicks, CTR 0.35%, weighted position 23.56; previous window 2026-12-07..2026-12-13: 3,199 impressions, 11 clicks, CTR 0.34%, position 23.19. Snapshot source: ops/goal-activation.json, as_of 2026-12-25. This is not a fresh GSC API pull.
- Latest ops main commit message (2026-12-25) reports 64 clicks and daily average 421 impressions for 2026-12-21..23; the underlying raw GSC export was not present in the tracked tree during this review. Treat as a repository commit-message claim pending raw export verification; do not merge it with the prior weekly snapshot.
- Fresh GSC API pull: NOT RUN in this environment. pull_time, dataState, first_incomplete_date, T+2 finality and page rows: UNKNOWN. No query-level conclusions.
- Current scripts/gsc_pull.py supports standard Search Analytics dimensions and dataState=all/final; code inspection found no scope=generativeAi / type=web implementation. Google AI Search metrics therefore NOT AVAILABLE through this script.
- No Bing AI Performance account evidence was retrieved. No Ahrefs research is claimed.
- D1 latest count: repository team-board snapshot says 3; this is not a fresh D1 query. SAL / SAQO / pipeline reconciliation for those 3 records is UNKNOWN.
- GA4 is not used for lead counts or conversion-rate inference.

## Freeze and experiment controls
- R16 is active: 2026-12-15 through 2027-01-05.
- During freeze: no new content/translation/pSEO pages; no bulk title/meta; no migration/merge/delete/301; no template/site-wide asset changes; no homepage edits except emergency bug fixes. Only approved repair classes are allowed.
- First 11-page experiment: registry status running; window 2026-12-13..2026-12-26; data-ready 2026-12-28; judge 2026-12-28. No early verdict or edits to cohort pages.
- Second batch: status planned; prerequisite includes freeze release, first experiment completion, clean site and green gates. Not authorized and not executed.
- No schedule, timezone, automation ID, target session or next-run time was modified.

## Website / lead-capture engineering evidence
- Current website main includes the D1-first leads Worker. Its source contract describes /nurture (D1 then sales-notification Outbox; marketing Brevo only with consent), /quick-inquiry (D1 + notify Outbox, forced consent=0), and /fallback (email fallback plus D1 backup).
- Website main commit 8fde47d adds immediate notify-Outbox enqueue on the turnstile_failed path, documented as a root cause of the Korea JINVELOR >10h response delay.
- This proves source-code behavior only. No live D1 read, Outbox receipt, Brevo delivery receipt, human first-response timestamp, SAL/SAQO, or Pipeline join was obtained in this review.
- website/ops/system-capabilities.json is generated 2026-10-22 and still describes Web3Forms as primary and HubSpot Relay / nurture as planned. This conflicts with current main source architecture and is stale. Do not silently mark capabilities live from source alone: next capability upgrade should use three attestations (source contract, deployed Worker/version/config, real transaction receipt) and states source_verified / deployed_verified / end_to_end_verified.
- Canonical company facts remain 22 countries and 100+ customers. No site content was changed.

## Runtime skills and logging
- Runtime .agents/skills/<skill>/SKILL.md files could not be read through the available GitHub tracked-file interface. Skill status: skill_unavailable / not_verified. No legacy snapshots used as substitutes.
- scripts/metrics/run_log.py source exposes --cards but not --skills or --methods. Actual local `--help` was not run because no repository checkout/shell was available; CLI source inspection only. Structured skill/method logging is not available on current main.
- No card IDs claimed as applied in this mission.

## Decision chain
1. Input facts: severe weekly search decline in the latest stored dashboard; a later commit message reports a partial 12/21..23 rebound but raw export is absent; current site freeze and experiments remain active; system capability inventory is stale.
2. Commercial judgment: recovering qualified project discovery and preserving lead capture are higher priority than increasing article volume. Measurement truth is currently insufficient for safe content actions.
3. Decision: OBSERVATION_ONLY for the website; prepare one Ops capability-attestation improvement as the next engineering mission. No site page changes.
4. Execution: read-only GitHub main tree/files, commit metadata, experiment registry, freeze file, and live automation state. No external publishing, email, budget spend, production writes, or deployment.
5. Acceptance: repository SHAs and file blob SHAs above verified; freeze/experiment controls read; live daily automation found active. GSC/D1/production deployment/skills remain unverified.
6. Next step: in an authorized local runtime, run the T+2 GSC page-dimension pull and D1→Outbox→Brevo→Sales lifecycle reconciliation, archive raw outputs, then independently verify deployment SHA. Only after the 2026-12-28 experiment verdict and 2027-01-05 freeze review should any site optimization be proposed.

## Live automation observation
- The live Anari daily growth automation was read as active; last run recorded 2026-12-26 06:47:30Z and next run 2026-12-27 08:00 Africa/Johannesburg.
- This live record, not ops/schedule-ids.json, is the source for current schedule status. No changes were made.

## Raw evidence locations
- GitHub source files are identified by repository + path + blob SHA above.
- No fresh GSC/D1/GA4/production raw export or local command output was generated in this environment; raw output path: NOT_CREATED.
- No tests or local CI were run. This report is an evidence/decision record, not a test or deployment receipt.

## Public production-page observation (2026-12-26)
- Read-only page fetch of https://www.anaricharge.com/ succeeded. The homepage currently exposes the primary commercial routes (CPO/public charging, fleet/depot, EPC/distributor, PV+storage+charging), project quote CTA, ROI calculator, product families, project cases, and current canonical claims (22 countries / 100+ customers). It distinguishes live remote monitoring/N-Tech from pilot design and demand-generation agents; this is preferable to claiming the whole agent ecosystem is live.
- Read-only page fetch of https://www.anaricharge.com/inquiry succeeded. The form asks for name, work email, country/region and project type first, then optional budget, target power, number of sites, timeline and grid capacity. It provides email and WhatsApp alternatives and states 24-hour response on business days.
- These are public HTML observations only. No browser interaction, test submission, D1 receipt, notification delivery, page-speed measurement or deployment SHA verification was performed.
- The web retrieval interface could not read production /sitemap.xml, /robots.txt or /llms.txt. Their production state is UNKNOWN, not failed. No inference about indexing or crawlability is made from those retrieval errors.


## Post-review correction — 2026-12-27

The original runtime-logging statement above was **accurate for the 2026-12-26 daily run time** (06:47:30Z). Ops PR #27, which introduced `--skills` and `--methods`, merged later that day at 11:10:56Z. The following describes the current main state and must not be retroactively applied to the earlier run.

- Current Ops `main` `scripts/metrics/run_log.py` (blob `2f7769b6d953e7e4b1211be8ae14c9eac68eccb4`) exposes `--skills` and `--methods` in addition to `--cards`.
- The implementation includes `resolve_skill_file_evidence()` and `resolve_method_file_evidence()`; it records evidence for runtime `.agents/skills/<skill>/SKILL.md` and `knowledge/methods/*` inputs. Method paths are constrained beneath `knowledge/methods`; skill resolution supports an explicit `ANARI_SKILLS_ROOT`.
- This is a source-capability attestation only. It does **not** prove that the scheduled agent actually loaded a given skill or method on a particular run. For that, inspect the exact run record and require a resolved path, SHA-256, status and method evidence. Missing files must remain `skill_unavailable / not_verified`.
- The growth trend monitor's workspace path was found hardcoded to a single macOS location. Ops PR #31 adds `ANARI_WEBSITE_WORKSPACE`, fail-fast workspace validation and regression tests. Latest head `350fd2ed986c1d8a322b13f5427df27c2e7ec6f5`; Python 3.12/3.13 Ops SEO regression matrix passed (Actions run `52066533962`). PR #31 remains Draft and unmerged.
- The stored GSC window remains 2026-12-14..20. This review did not produce a fresh authenticated GSC export or D1 production query; therefore it does not establish a current recovery trend or lead-conversion rate.
- No runtime skill was marked loaded merely because the logger supports recording it; no production write, website edit, outbound, spend, schedule change or deployment was performed.



## Subsequent implementation update — 2026-12-27

- Ops PR #31 current branch head `87b2bd52a4c44bdf1437f5940b8d71cef777b779` (documentation proposal sync only); tested code head `f5128ff26cf0e231ff12f6549504e0c33c83f67e` passed Python 3.12/3.13 on the latest branch head (Actions run `52069723381`). The default workspace now derives from the repository location; `ANARI_WEBSITE_WORKSPACE` remains an absolute-path override. PR remains Draft.
- Ops PR #32 current branch head `ff71b1355e25c0334dc8564c44816b89fb506c34` (documentation proposal sync only); tested code head `5e870a1a167eaecc8ac356d073080b7c008d4ee8` passed Python 3.12/3.13 on the latest branch head (Actions run `52069727639`). Adds Search Console `scope=generativeAi`, page/date-only reporting, no synthetic average position, 25,000-row limit visibility, overall/AI subset non-additivity and `first_incomplete_date` capture. PR remains Draft; no authenticated GSC pull has been run.
- Ops PR #33 latest branch head `eea78416889d5a358dbe5d646f14ad3b16f94eee` passed Python 3.12/3.13 full regression (Actions run `52070052998`), including the updated read-only verdict runbook. It makes the 12-28 verdict chain portable and fails closed on invalid GSC windows, pre-T+2 pulls, unavailable/dirty/shallow/wrong-origin site repositories, and unparseable execution evidence. It does not change the experiment cohort or thresholds.
- Ops PR #21 Senegal pilot: report count mismatch corrected from 26/11 to 30 source records / 15 excerpt records. Structural recheck confirms 28 unique unverified candidates, 30 unique source IDs, 8 dossier references and source references resolve. This remains research candidate data, not validated pipeline.
- Website PR #63: `workflow_dispatch` was confirmed in both Site Gates and Browser Audit workflows on main and the PR branch. No manual dispatch has been run; Cloudflare production build evidence remains separate and unverified.
- The daily automation completed its 2026-12-27 run with status `OBSERVATION_ONLY`. It explicitly recorded no fresh GSC API receipt, no D1/Lifecycle read and no CRM verification. Its 2026-12-26 run-log capability statement was accurate at that run time; PR #27 merged later that day and added `--skills` / `--methods`. Do not retroactively call the report incorrect.
- Current business recovery status remains **unverified**. No new authenticated GSC export, D1 production query, SAL/SAQO validation or deployment SHA check was performed in this environment.

No PR above was merged or deployed in this update. No website content, experiment pages, automation schedule, credentials, D1 data, CRM data, outbound or budget were changed.


## External ranking-update context — 2026-12-27

New official-source research is recorded in `knowledge/reports/2026-12-27-google-search-update-context.md`.

- Google's December 2026 core update ran from 2026-12-02 through 2026-12-18. The observed 2026-12-14–20 decline overlaps its final rollout period; this is a plausible confounder, not proof of causality.
- Google preannounced a January 2027 core update on 2026-12-16, scheduled for release in January and focused partly on freshness and longer/complex queries. Do not describe it as an already completed January rollout.
- Google's current AI Search guidance says generative features rely on core Search ranking/quality systems and emphasizes original expert-led content, accuracy, technical eligibility, crawlability and page experience. It rejects the need for Google-specific `llms.txt`, artificial chunking, exact long-tail phrase coverage or separate AI-only rewrites.
- Bing AI Performance remains citation activity, not ranking or traffic, and its data is sampled/aggregated.
- This supports maintaining the R16 freeze and avoiding scaled page generation or GEO hacks. Prepare evidence-led improvements for after 2027-01-05, but do not publish during the freeze.


## GEO skill and official-guidance follow-up — 2026-12-27

- Official Google core-update and AI Search context is documented in `knowledge/reports/2026-12-27-google-search-update-context.md`.
- The `genai_features_use_query_fanout` knowledge card and `knowledge/methods/geo-ai-citation.md` are being refreshed in Ops PR #34. It removes unsupported Google-specific `llms.txt` / artificial micro-chunking claims while preserving user-oriented structure and engine-specific caveats.
- Ops PR #34 latest head `1868d4551ae028f39f04f77032773da1c1f217b0` passed Python 3.12/3.13 full regression (Actions run `52069909312`); PR remains Draft.
- The archived `geo-ai-visibility` snapshot is `knowledge/snapshots/skills/2026-12-06/geo-ai-visibility/SKILL.md`, Git blob SHA `b30d93fcaf56550af5addd2d8d8c8bc8413b08a7`. This is not proof of the runtime copy.
- The repository's current Git tree has no `.agents/skills/` directory. Runtime path/hash/loader receipt for `geo-ai-visibility`, `cm-llms-txt` and `cm-aeo-geo-optimizer` is therefore `not_verified`; no runtime skill file was changed. A proposal is recorded in `knowledge/proposals/2026-12-27-geo-ai-visibility-skill-overlay.md`.


## Website technical source audit — 2026-12-27

Read-only audit of website main `8fde47d0dd628c90fcc3020d2450d61ff309177b` is recorded in `knowledge/reports/2026-12-27-site-technical-source-audit.md`.

- Sitemap has 313 unique URLs; all 313 map to tracked source files.
- 861 hreflang links were checked; no missing targets or non-reciprocal pairs.
- Main commercial pages checked have self-canonicals and index/follow; the `/lp/turnkey-cpo/` noindex landing page is correctly absent from the sitemap.
- Robots policy allows search/retrieval crawlers and blocks the listed training crawlers.
- No obvious source-level sitemap/hreflang/robots/canonical blocker was found. This is not proof of production parity or Google indexing.
- The website canonical contact in `site/data/company-facts.json` is `kerry@anaricharge.com`; legacy `sales@anarienergy.com` in Ops `AGENTS.md` remains `not_verified` and should not be used for outbound until confirmed.


## Adjacent channel acquisition signal — 2026-12-27

The Senegal pilot uncovered a separate local EPC/channel route through SENELEC's official Guichet Unique provider list, which also states a seven-day approval response period and provides a public project contact. LSE, SICOTAME and SAHE have public electrical-infrastructure capability and contact evidence, so they are now documented in `ops/research/senegal/2026-12-27-channel-partner-watchlist-v1.json` and `knowledge/reports/2026-12-27-senegal-channel-partner-watchlist.md`.

These three are not added to the 28 CPO/buyer candidates. No EV-charger-specific deployment evidence was found; all remain unverified partner hypotheses. This is a potential channel route, not a recovered inquiry or sales pipeline.
