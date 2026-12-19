# Analytics consent vs. inquiry-attribution capture audit — 2026-12-19

## Executive finding

The current source does **not** apply the analytics-consent gate uniformly to attribution snapshots.

- `attr_first` is persisted to `localStorage` only when `consentGate()` is true.
- The session content-path list is written to `sessionStorage` only when `consentGate()` is true.
- Visitor/session identifiers are initialized only when `consentGate()` is true.
- The last-non-direct snapshot (`attr_last`, key `anari_attr_v1`) is written to `sessionStorage` without a consent check when the attribution line is not `direct`. The form code reads `window.anariAttr()` and includes a non-empty result in the submission payload without checking the current consent state.

In addition, revoking analytics consent does not clear the previously stored first-touch, last-touch, path, or in-memory identity values. The exported getters do not check current consent. The form payload can therefore still include values created before revocation.

This is a **source-code and disclosure consistency finding**, not a legal determination. No user-level analytics-consent state is currently persisted in the D1 submission schema, so a D1 row cannot establish whether its attribution data was collected before or after an analytics-consent grant/revocation.

## Evidence inspected

Website main source files:

1. `site/assets/js/track.js`
   - `consentGate()` checks `window.anariConsent.analyticsAllowed()`.
   - `initIdentity()` returns early when the gate is false.
   - The first-touch write to `anari_first_v1` is gated.
   - The `anari_path_v1` write is gated, but existing values are read from session storage and returned by `window.anariPath()` without a current-consent check.
   - `anari_attr_v1` is read/written by `attribution()` and the initial last-non-direct capture without a `consentGate()` check.
   - `window.anariFirst()`, `window.anariPath()`, `window.anariAttr()`, and `window.anariIds()` do not consistently suppress existing values after consent is withdrawn.
   - On inquiry submission, the script reads first/last/identity/path values and conditionally adds the resulting non-empty fields to the payload; those reads are not guarded by a fresh consent check.

2. `site/assets/js/consent.js`
   - The banner says: “Detailed analytics and attribution only start when you allow them.”
   - That statement does not match the unconditional last-touch session capture described above.

3. `site/assets/js/consent-boot.js`
   - The CMP choice is stored as `anari_consent_v1` in localStorage.
   - `set(false)` updates Google Consent Mode and dispatches the new state, but this file does not clear the attribution values managed by `track.js`.

4. `site/privacy.html` and `site/privacy.md`
   - Attribution metadata attached to inquiry submissions is disclosed, with a legitimate-interest purpose listed for measuring which content/channels lead to inquiries.
   - The Analytics consent section also says “Nothing is measured until you allow it”; “Necessary only” says nothing is written to browser storage except the choice; and the form is described as independent of analytics consent.
   - The Cookies section mentions localStorage/sessionStorage generally, but does not clearly distinguish the last-touch attribution snapshot from consent-gated identifiers and browsing-path storage.

5. Historical design reference: `05-records/raw/attribution-model.md`
   - Describes `anari_attr_v1` as a session-level last-touch snapshot.
   - Its privacy section proposed a legitimate-interest basis and a specific storage/attribution disclosure. This historical design does not by itself establish that the current banner wording and current implementation are aligned.

6. `workers/schema.sql`
   - `submissions.consent` is the inquiry marketing opt-in field used by the Worker/Brevo flow. It is **not** the CMP analytics-consent decision.
   - There is no dedicated analytics-consent decision/timestamp field in the current submission schema.

## Important interpretation boundary

Do not interpret `submissions.consent = 0` as “analytics denied”. It represents the separate marketing-subscription opt-in. Conversely, do not treat the presence of `attr_last` in a D1 row as proof that analytics consent was granted. The current D1 record does not preserve that decision.

The PR #14 description's earlier statement that analytics consent gates “first/last-touch snapshots” was too broad. The source inspection supports that statement for first-touch persistence and content-path writes, but **not** for last-touch capture. The PR #14 D1 replay result remains valid: two missing `attr_last` values were backfilled, while the SAQO still has no `attr_first` or `content_path` page-path evidence. Last-touch referrer is a different signal and must not be used to fabricate direct page attribution.

## Recommended remediation decision

Do not silently change the collection policy in code. The policy owner/privacy reviewer should choose one of these models:

### A. Treat all attribution storage as analytics-consent-controlled

- Gate last-touch capture, reads, exports, and submission payload fields on the current analytics-consent decision.
- On revocation, clear or make inaccessible the relevant analytics-derived first-touch, last-touch, path, and identity values according to the approved retention/deletion policy.
- Ensure same-page revocation and post-reload revocation cannot re-send previously stored values.
- Keep the inquiry form fully functional when analytics is denied; do not condition service replies on marketing or analytics consent.

### B. Treat a narrowly defined last-touch field as separate legitimate-interest processing

- Obtain privacy/legal approval for the exact scope, purpose, data fields, retention, and applicable regions.
- Explicitly disclose that limited session-level referral/UTM attribution is processed independently of the optional analytics setting.
- Align the banner, privacy policy, source comments, and D1 data dictionary; do not claim that “nothing is measured/stored” under Necessary only if last-touch storage remains active.
- Minimize captured referrer/query data and document how objection/deletion requests are applied.
- Keep first-touch identity and historical page-path analytics behind the agreed consent boundary unless separately approved.

No option should infer analytics consent from the marketing checkbox. Do not retroactively assign analytics-consent state to historical D1 rows.

## Required acceptance tests before any Website change

1. First visit, no decision yet → navigate to a non-direct landing URL → submit an inquiry.
2. Explicit “Necessary only” → navigate internally → submit; verify the agreed storage/payload fields.
3. Allow analytics → accumulate first-touch/path → revoke on the same page → submit.
4. Allow analytics → accumulate first-touch/path → revoke → reload → submit.
5. Direct visit versus non-direct UTM/referrer visit.
6. Main inquiry route plus localized inquiry routes and calculator/journey-to-inquiry handoff.
7. Worker success, Worker failure/Web3Forms fallback, duplicate submission, and Turnstile retry.

Assertions must cover browser storage before/after each action, the exact request payload, D1 persisted fields, and confirmation that marketing opt-in remains independent. A static source test alone is insufficient.

## Change-control and execution boundary

- Ops repository audit only. No Website code, privacy copy, CMP behavior, D1 schema/data, Worker, or deployment was changed.
- Website R16 freeze is active through **2027-01-05**. Do not alter the Website during the freeze unless the owner explicitly approves a narrowly scoped privacy/security hotfix exception.
- This audit used GitHub source inspection only. No authenticated browser session, live D1 query, user-device storage inspection, or production request capture was performed.
- Runtime `.agents/skills` files were not available in the GitHub tracked tree and were not claimed as loaded.
- No legal conclusion is made. The owner should obtain an appropriate privacy/legal review before selecting either collection model.
