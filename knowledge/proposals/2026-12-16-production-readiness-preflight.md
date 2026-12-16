# Production read-only smoke preflight

## Run

From the repository root, after choosing the actual local source paths:

\`\`\`bash
python3 scripts/metrics/production_readiness.py \\
  --ledger /path/to/anaricharge-website/08-execution/inquiry/lifecycle.jsonl \\
  --gsc-snapshot /path/to/anaricharge-website/08-execution/gsc-YYYYMMDD.json \\
  --site-workspace /path/to/anaricharge-website \\
  --probe-d1 \\
  --out /tmp/anari-growth-production-readiness.json
\`\`\`

Add \`--require-genai\` only when GenAI Search itself is a mandatory KPI input. By default, an empty GenAI result is explicitly reported as no observations but does not invalidate standard Web Search readiness.

## What is checked

- Local lifecycle JSONL: parse integrity, duplicate IDs, known states, intake state, timestamps, finite non-negative whole-USD pipeline values, and six-condition integrity for SAQO/Won. An empty ledger is a visible warning, not an invented zero-lead success claim.
- GSC snapshot: authenticated, no API error, valid date window, known dataState, no incomplete-window warning, recent generation timestamp, and query/page arrays.
- GenAI Search: scope/type, returned observations and \`data_quality.kpi_eligible\`; optional or mandatory via \`--require-genai\`.
- Optional D1 live probe: performs a read-only \`SELECT 1 AS ok\` through the existing D1 query helper. OAuth-only, degraded fallback and down states are kept separate.

## Safety and result interpretation

- Does not print lead IDs, names, email addresses, project notes, D1 tokens, OAuth tokens, or GSC refresh tokens.
- Does not write to D1, Brevo, lifecycle JSONL, GSC snapshots or website files.
- The report says \`production_go=true\` only if ledger integrity, GSC snapshot integrity and live D1 \`level=OK\` all pass. Merely having a credential file or running the offline preflight is never enough.
- The live D1 query uses the explicit \`--site-workspace\` / \`ANARICHARGE_SITE_WORKSPACE\` path; the old macOS path remains a compatibility default.
- Daily lead-feedback reports apply the same fail-closed timestamp, lifecycle-status and pipeline-amount validation before cohort filtering; old records are counted separately from in-window observations.
- A malformed D1 health payload or malformed GenAI nested metadata fails/ warns safely instead of crashing the preflight.
- Offline regression tests use synthetic fixtures; they do not constitute a live production smoke test.


## GSC property and reporting-window checks (2026-12-16)
- Production readiness is pinned to the exact Search Console property `sc-domain:anaricharge.com`.
- The GSC window must be valid, must not reach property-local today, and its end date must be no more than 7 days behind the property-local date.
- A snapshot generated recently but containing an old historical window is not current production evidence.
