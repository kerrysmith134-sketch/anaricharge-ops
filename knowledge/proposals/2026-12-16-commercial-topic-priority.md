# Commercial topic prioritization (read-only)

## Purpose

\`commercial_topic_priority.py\` joins three existing machine-readable outputs:

- \`topic_demand_gate.py --json\`: query/page demand and existing coverage evidence.
- \`opportunity_rank.py --out\`: estimated click opportunity on covered pages.
- \`lead_priority.py report --json\`: explainable lead lifecycle outcomes by content path, product category, and segment.

It produces evidence classes and an action recommendation. It does **not** produce Deal Probability, conversion rates, a blended synthetic score, or automatic SAQO decisions.

## Run

Run from the repository root after generating the three inputs:

\`\`\`bash
python3 scripts/metrics/topic_demand_gate.py --json /tmp/topic-demand.json
python3 scripts/metrics/opportunity_rank.py --workspace /path/to/site-workspace --out /tmp/opportunity-rank.json
python3 scripts/metrics/lead_priority.py report --days 90 --json /tmp/lead-feedback.json
python3 scripts/metrics/commercial_topic_priority.py \\
  --demand /tmp/topic-demand.json \\
  --opportunity /tmp/opportunity-rank.json \\
  --leads /tmp/lead-feedback.json \\
  --out /tmp/commercial-topic-priority.json
\`\`\`

For `opportunity_rank.py`, `--workspace` points to the site workspace containing `08-execution/` and `knowledge/cohorts/`; the previous macOS path remains the fallback, and `ANARICHARGE_SITE_WORKSPACE` can set the default.


The lead report is an exported lifecycle-ledger snapshot; this command does not query D1 or Brevo. Omitting \`--leads\` or \`--opportunity\` is allowed and remains explicit in the report's source metadata.

## Join and evidence rules

1. A P1 commercial proof requires an exact direct content-path match against a topic's existing GSC coverage plus a recorded SAQO/won outcome.
2. Product-category and segment outcomes are only adjacent commercial signals unless the exact content path also matches. Their groups can overlap and must not be summed into a unique-lead count.
3. The CTR opportunity selector skips snapshots with authentication failures, GSC API errors, or explicit incomplete-window warnings, and records source-quality metadata.
4. Search opportunity data is consumed only when the demand and opportunity reports carry exactly matching \`start\` and \`end\` windows. A mismatch or missing window suppresses the opportunity estimate.
4. A \`FAIL\` demand gate never recommends creating a new URL. Where coverage exists, review consolidation into that page instead.
6. Low-sample lead cohorts remain count-only. No conversion rates are calculated.
7. The output sorts evidence classes, not a synthetic numeric score. A commercial proof tier requires recorded SAQO/won evidence; a text match alone is only a candidate association.

## Change-control safeguards

The script reads \`ops/FREEZE.json\` and \`knowledge/cohorts/2026-12.json\` when present. It marks execution as deferred during the site freeze or for pages in the active cohort. Regardless of policy state, \`publication_authorized\` is always \`false\`; the tool is read-only and does not mutate queue, lead ledger, CRM, source reports, or website files.

Generate the demand report without \`--write\`; that option on \`topic_demand_gate.py\` updates the source queue and is not needed by this integration.

## Validation boundary

Offline regression tests use synthetic fixture data only. A live GSC pull, current lifecycle ledger export, and a real content-to-lead attribution review are required before treating the prioritization output as operational evidence.


## GSC identity and freshness gate (2026-12-16)
- Demand and opportunity artifacts must identify the exact Search Console property `sc-domain:anaricharge.com`; another property's rows cannot be joined into the Anari topic plan.
- GSC snapshots and derived reports must be generated within the last 7 days.
- The declared `window.end` must be earlier than the property-local `property_today` and no more than 7 days behind it. This prevents a newly generated export of an old historical window from masquerading as current demand.
- `property_today`, `property_tz`, `generated_at`, property identity and date-window metadata travel with derived demand/opportunity reports and are rechecked at the commercial join.


## Raw GSC row integrity
- Query and page rows require non-negative integer clicks and impressions, with clicks no greater than impressions.
- Average position must be finite and non-negative.
- Page URLs must resolve to `anaricharge.com` or one of its subdomains; external page rows are rejected.
- When selecting a default snapshot, the demand gate validates every candidate and chooses by the latest data-window end, then generation time—not filename order.


## Page-feedback coverage diagnostics (2026-12-17)

The report now exposes a top-level `attribution_coverage` block in addition to per-topic evidence:
- `unmapped_direct_content_paths`: first-party feedback paths that have direct D1 lifecycle attribution but are absent from every topic's explicit GSC `coverage`. They are surfaced for human mapping review and are **not** assigned to a topic automatically.
- `unknown_path_feedback`: aggregate counts for blank/unknown path sentinels. Sentinels such as `(unknown)`, `unknown`, `(not set)` and `n/a` are not normalized into synthetic first-party URLs.
- When lead feedback is missing, stale, invalid or future-dated, coverage counts are `null` (not zero) and status is `lead_report_unusable`.
- Exact path coverage remains the only direct-page join. Product-category/segment aggregates stay adjacent-only and cannot turn an unmapped URL into P1 proof.
- This is a read-only diagnostic. It does not mutate demand queues, map pages to topics, query D1/Brevo, or authorize any website action.

Regression coverage added for the Aquila-style unmatched product page, unknown SAQO path, stale lead report, and a fully matched page path. These tests are authored but have not yet been executed in this environment; PR CI is the required verification.


## Commercial page-family coverage (2026-12-17)

The report now loads `knowledge/attribution/commercial-page-family-registry.json` by default (override with `--page-registry`). The registry is derived from the Website main tree at commit `35711f59a31729d77ccf404ec8db832fbf2caa4f` and classifies first-party routes into product, solution, cost, depot, case, tool, market, regulation, partner and inquiry families across the existing EN/ES/PT/RU path layouts.

Output: `commercial_page_feedback`:
- lists each exact, known `content_path_feedback` path;
- assigns a page family using exact route/prefix matching only;
- separately reports whether the exact path appears in any topic's GSC coverage (`topic_mapping_status`);
- aggregates path counts and lead counts by page family;
- lists unclassified paths without guessing from product category or segment.

**Important boundaries:** this is a first-party route-family classification, not Google indexability, live deployment, page quality or topic attribution. A path family match cannot create P1 proof. Exact page-to-topic mapping still requires the path in topic coverage. Unknown source path remains unknown. If the lead report is missing/stale/invalid/future-dated, page coverage path counts and rows are null, not zero.

The registry stores its source Website commit and uses `indexability_inferred=false` and `topic_mapping_inferred=false` in report output. Updating the registry itself is included in the Lead Priority Regression workflow triggers.

The registry also classifies `/turnkey/` as an integrated project-delivery family and `/who-we-serve/` (including ES/PT/RU hubs) as buyer-role coverage. These routes were verified in the Website main directory tree; no localization route is invented for a language where the directory is absent.

Maintenance and technical data pages are classified separately as service/operations and engineering-evidence assets. This avoids folding them into product or editorial page families.
