# D1 attribution capture and lifecycle-ledger backfill audit — 2026-12-18

## Executive finding

The December 18 replay correctly left the SAQO lead's source path unknown. This audit found a separate, deterministic Ops defect: `scripts/metrics/lead_lifecycle.py::cmd_sync` previously skipped every existing `submission_id` after refreshing only `source_status` and `intake_review`. If a later D1 snapshot contains `attr_first`, `attr_last`, or `content_path` that was absent when the local JSONL ledger was first created, repeat sync did not backfill it.

This did not prove that the current SAQO D1 row contains attribution. The code fix makes the local ledger converge with D1 when D1 has real values; it does not fabricate a path when D1 is NULL.

## Source-side privacy boundary

Read-only inspection of Website main `35711f59a31729d77ccf404ec8db832fbf2caa4f` found:

- `site/assets/js/track.js` stores the first-touch snapshot in localStorage only when the analytics consent gate passes.
- The session content-path list is also written to sessionStorage only when the same gate passes.
- The inquiry submitter reads those stores and forwards available snapshots to the Worker. The Worker persists received values in D1; it does not reconstruct browsing history when the client sends no values.
- This is an intentional privacy gate. Do not bypass it or reinterpret a missing snapshot as proof that the visitor rejected analytics consent. The current D1 schema does not persist a dedicated analytics-consent capture state that would justify that conclusion.

## Ops fix

The `fix/lifecycle-attribution-backfill-2026-12-18` change:

1. Backfills only empty local fields from non-empty D1 values for `attr_first`, `attr_last`, and `content_path`.
2. Preserves all existing non-empty ledger values.
3. When both sides are non-empty and differ, keeps the ledger value and appends a deduplicated conflict record containing only SHA-256 hashes, field name, and first-observed time. Raw attribution values are not duplicated in the conflict record.
4. Treats NULL, empty strings, empty arrays/objects, and JSON `null` as missing; they remain unknown.
5. Carries all three attribution fields for newly synced records.
6. Adds lifecycle tests to Lead Priority Regression CI (Python 3.12 and 3.13).

## Reconciliation procedure after merge

On the credentialed workstation, run the existing read-only D1 sync with the approved account, then inspect the target record:

```bash
python3 scripts/metrics/lead_lifecycle.py sync
python3 scripts/metrics/lead_lifecycle.py show <submission_id>
```

Compare the D1 raw row, the local lifecycle row, and the replay artifact by `submission_id`. Do not infer a page path from email, country, project note, query terms, Brevo deal name, or route family. If D1 itself remains NULL, this Ops backfill cannot recover the historical visit path.

## Frozen-site follow-up (not implemented here)

R16 remains frozen through 2027-01-05. No Website files, Worker deployment, D1 schema, or live data were changed by this work.

After the freeze, evaluate a separate, privacy-reviewed **conversion-context** field for the exact form entry page or an explicit user-initiated CTA context. Keep it distinct from the analytics-consent-gated historical `content_path` and first-touch marketing attribution. Any field must be disclosed, minimized, and tested across consent/no-consent, direct entry, localized routes, calculator/journey handoffs, Turnstile fallback, duplicate submission, and transport failure. Missing analytics attribution must remain `unknown`.

## Acceptance boundary

Offline code tests can prove monotonic backfill and non-overwrite behavior. Only a new credentialed D1 sync can prove whether the December 18 SAQO row is now backfillable. No live D1 query, secret access, website deployment, or sales-stage mutation is part of this PR.
