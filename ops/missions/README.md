# Growth Mission records (v1)

A Mission is the durable unit of growth work. It binds one target account, evidence, tasks, approvals, execution receipts and the sales-verified commercial result. It is not a CRM replacement and does not replace Cloudflare D1 or the lifecycle ledger as source systems.

## Contract and validator

- Contract: `ops/schema/mission.schema.json` (`urn:anaricharge:mission:1.0`, JSON Schema Draft 2020-12).
- Cross-record and policy validation: `scripts/metrics/mission_contract.py` (Python standard library only).
- Validate one JSON record: `python3 scripts/metrics/mission_contract.py validate path/to/mission.json`.
- Hash the exact outbound/data-write payload before approval: `python3 scripts/metrics/mission_contract.py payload-sha256 path/to/action-payload.json`. This uses canonical UTF-8 JSON with sorted object keys, compact separators and rejects NaN/Infinity. Preserve the exact payload separately; approval is bound to this digest.
- Run tests: `python3 -m unittest scripts.metrics.test_mission_contract`.

## Required proof chain

`account → evidence → growth_task → approval (when external/data-writing) → execution_receipt → commercial_result`

Every reference must resolve inside the Mission. Evidence is immutable by reference and carries a SHA-256 digest. `ready` and later Mission states require at least one verified evidence item. A verified account can reference only verified evidence.

External actions, CRM writes and content edits require an approval record bound to the exact task payload SHA-256. A receipt must reference that approval, match the approved payload hash, carry an idempotency key and fall inside the approval validity window. `receipt.action` is the normalized task type, not the provider-specific endpoint name. Revoking an approval blocks later execution while preserving receipts executed before the recorded revocation time. A pending request can be withdrawn by a human (`state: withdrawn`) only as part of cancelling its task. Task cancellation is a human-attributed event with `cancelled_by`, `cancelled_at` and `cancellation_reason`. A pending approval must be withdrawn before cancellation; an approved grant must be explicitly revoked or recorded as expired before cancellation; a rejected request may be cancelled after its rejection. Existing receipts remain valid only when `executed_at` is strictly earlier than `cancelled_at`; the withdrawal, revocation, expiry or rejection event enabling cancellation must likewise have a strictly earlier timestamp. Equal timestamps fail closed. A cancelled task cannot receive a new receipt. For v1, each approval-required task has at most one canonical receipt; retries must reuse the same provider idempotency key and retain one canonical receipt, while a deliberate second action requires a new task and approval. Mission-level `approved` or `executing` status is a workflow summary only; it never grants blanket permission. Each external task must be approved separately. An approval does not grant permission beyond its exact task scope. All approval decisions, including rejection, must be attributed to a human actor distinct from the requester; this is a data-contract assertion and the future execution adapter must authenticate the actor independently. A Mission JSON snapshot alone cannot prove that a `withdrawn` approval was historically still pending (rather than rewritten from an earlier approved state). Therefore `withdrawn` is descriptive only in v1; production authorization must be backed by an append-only approval-event ledger, and the Gateway must verify the actual transition history before treating withdrawal as valid. The current validator checks the recorded hash chain; it does not authenticate provider receipts, prove historical state transitions, or prove that an executing Gateway recomputed the digest. Production Gateway acceptance must recompute the hash from the exact request body, enforce the approved scope, verify the actor and append-only approval history, and persist a provider-correlated receipt in an append-only store. Pending, rejected, revoked, withdrawn, expired, missing or hash-mismatched approvals fail closed. A completed external task also requires a successful provider receipt.

## Commercial truth

`commercial_result` points back to D1, the lifecycle ledger, Brevo CRM or a human-verified source. `unknown` is a valid value; missing data is not zero. SAQO, quoted and won require sales verification and all six qualification flags explicitly `true` (`real_contact`, `icp`, `market`, `need`, `trigger`, `accepted`). SAQO may have an `unknown` valuation represented by `amount: null` and `currency: null` (never a fabricated zero), or an `estimated` value; quoted and won require a confirmed positive amount with a three-letter uppercase currency code. The validator checks the code shape, not membership against a live ISO 4217 registry. A lost deal may retain historical pipeline value only when its prior SAQO six-condition proof and sales verification remain attached. A disqualified record cannot carry pipeline value. Pipeline value is invalid before SAQO. This contract does not infer SAQO from fit/intent scores, website sessions or outbound activity.

## Safety and data minimisation

Mission records should store account-level facts and source references, not personal email/phone details or raw message bodies. Store a payload digest and a controlled reference to the approved draft; do not commit secrets or credentials. Marketing consent remains separate from sales qualification. No external action, CRM write, ad spend or public publication is triggered by validation. The validator is read-only.

## Status meanings

- `draft`: evidence and tasks are being assembled; unverified leads may remain here.
- `ready`: minimum source evidence is verified and the plan can enter review.
- `pending_approval`: one or more gated tasks have explicit pending approval records.
- `approved`: required actions have in-scope, unexpired human approvals.
- `executing`: approved work is running; each provider action must create a receipt.
- `completed`: every task is completed or cancelled; commercial outcome may still be `unknown` or an open sales stage.
- `blocked`, `cancelled`, `failed`: terminal or held Mission states; preserve evidence and receipts rather than deleting history.
