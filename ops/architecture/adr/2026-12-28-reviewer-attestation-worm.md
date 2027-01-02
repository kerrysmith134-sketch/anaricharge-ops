# ADR: Authenticated reviewer attestations and immutable evidence retention

- **Date:** 2026-12-28
- **Status:** Proposed; design contract only
- **Scope:** Source-capture claim reviews and evidence-pack retention
- **Parent:** `fc785c06b4e098b631d94481100bc29c6e7b67f9` (PR #42)
- **Non-goal:** This ADR does not claim that identity, signing, or WORM storage is implemented.

## Context and current trust boundary

The current `source_capture_review.py` ledger accepts a caller-supplied `reviewer_id`, timestamp, decision, and reason. It computes a SHA-256 event hash and chains it to the prior event. This detects accidental edits and many forms of tampering, but anyone able to write the ledger can invent a reviewer identifier and recompute the chain. A hash chain is not proof of identity, independent review, or immutable retention.

The current evidence pack verifies its own file inventory and optional review chain. It is a portable integrity package, not an immutable storage system. A user with filesystem write access can replace the pack and its index together.

Until the controls below exist, every review event must be treated as **operator-attributed, unauthenticated evidence**. It must not satisfy a production verification gate.

## Decision

Separate the trust chain into four independently verifiable layers:

1. **Identity authentication** — an approved identity provider authenticates the human reviewer.
2. **Authorization** — a server-side policy maps the authenticated subject and tenant to a permitted review role and claim scope.
3. **Cryptographic attestation** — a managed asymmetric key signs a canonical review-event digest; verifiers resolve the key and validate its status at signing time.
4. **Immutable retention** — a WORM provider stores the signed event and evidence-pack manifest under an explicit retention policy and returns a durable object/version receipt.

No layer may infer success from the presence of another layer's fields. In particular, a non-empty `reviewer_id`, a valid SHA-256 chain, a successful local file write, or a successful upload without a retention receipt is insufficient.

## 1. Identity provider contract

The review API must accept a short-lived OIDC authorization result from an explicitly configured issuer. It must validate, server-side:

- exact issuer allow-list and tenant binding;
- audience equals the review service's configured client ID;
- signature against the issuer's trusted JWKS, with an explicit algorithm allow-list;
- `exp`, `iat`, `nbf` when present, and bounded clock skew;
- `nonce` / state binding to the initiating review session;
- non-empty stable `sub`; do not use email or display name as the identity key;
- required authentication strength / MFA claims according to policy;
- account and reviewer-role status from a server-controlled mapping, not caller-provided role fields.

Persist only the minimum identity assertion needed for audit: issuer, subject, tenant, authentication time, approved authentication-method indicators, and a digest/reference to the validated assertion. Never persist bearer or refresh tokens in the event, logs, evidence pack, or WORM object.

A CLI option such as `--reviewer-id` may remain for local fixture tests only. Production mode must reject caller-supplied reviewer identity and must not have an environment-variable bypass. If the identity provider is unavailable, the assertion is expired, the subject is disabled, or the role mapping is missing, review creation fails closed.

## 2. Reviewer authorization

Authorization is evaluated at review time by a policy service or server-owned mapping. The decision must bind:

- tenant and evidence namespace;
- authenticated issuer + subject;
- permitted action (`verify` or `reject`);
- permitted source/pilot scope;
- policy version and evaluation time.

The authorization result is included in the signed attestation. A reviewer cannot approve their own capture where separation-of-duties policy requires a different actor. The policy must explicitly address source-capture operator versus reviewer, account owner versus reviewer, and privileged administrator roles. Unknown or missing policy is deny.

## 3. Signed review-event contract

Keep the existing hash-chained JSONL ledger as a local/portable sequencing format, but introduce a versioned signed attestation envelope. Do not silently reinterpret v1 events as signed.

The v2 envelope must bind at minimum:

- event schema version and unique event ID;
- exact source-manifest SHA-256, capture ID, source ID, claim ID, and excerpt SHA-256;
- decision and reason digest (the full reason may remain in the event according to data policy);
- issuer, stable subject, tenant, authentication time, authentication strength, and authorization-policy version;
- event creation time, previous-event hash, and canonical event digest;
- signing algorithm, key ID, signature, and signer-service receipt reference.

Use a canonical serialization with a versioned profile and test vectors. Sign the canonical payload digest with a managed asymmetric key (KMS/HSM); do not export private key material to the application. The signing algorithm must be an explicit allow-list, not selected by an untrusted event. The signature must cover the reviewer identity and authorization claims as well as the source/claim binding and decision.

Verifier requirements:

- verify canonicalization and payload digest before signature verification;
- resolve `kid` only from the configured trust set;
- reject unknown, revoked, not-yet-valid, expired, or algorithm-mismatched keys;
- validate key validity at the signed event time and current revocation state;
- verify event ID uniqueness and hash-chain continuity;
- reject duplicate final decisions unless a separately specified supersession protocol is introduced;
- return distinct statuses for invalid signature, unknown key, revoked key, invalid identity, unauthorized reviewer, chain mismatch, and missing retention receipt.

Key rotation must support overlapping verification windows. Key revocation must not erase historical evidence; it must change verification status according to the revocation policy and preserve the original signature and key metadata. Key lifecycle events themselves must be audited.

## 4. WORM storage provider interface

Implement a provider-neutral interface; do not couple business logic directly to one cloud SDK. The minimum operations are:

- `put_immutable(object_key, bytes, sha256, retention_policy, idempotency_key)`
- `head_immutable(object_key, version_id)`
- `get_immutable(object_key, version_id)`
- `set_legal_hold(object_key, version_id, enabled, reason)` (only if supported and separately authorized)
- `verify_retention(object_key, version_id)`

A successful write receipt must include provider, account/tenant, bucket/container, object key, immutable version ID, exact byte length, SHA-256/checksum, retention mode, retention-until timestamp, legal-hold state, provider request ID, and write time. A provider that cannot prove the configured retention mode and expiry must not be treated as WORM.

Provider adapters must use conditional create / no-overwrite semantics, versioning, retention lock, and policy controls that deny object deletion, overwrite, retention reduction, and legal-hold removal to the application role. Prefer compliance-mode retention where the provider offers it and the approved legal policy permits it. Governance-mode retention is not equivalent to compliance mode and must be labelled accordingly.

The adapter must not silently fall back to local disk, ordinary object storage, or a weaker retention mode. Unsupported capabilities return an explicit error. Credentials use workload identity or short-lived scoped credentials; no static cloud keys in repository files.

## 5. Retention policy and privacy

Retention duration is a policy input, not a hard-coded engineering guess. Before enabling writes, an accountable owner must approve:

- evidence class and business purpose;
- jurisdiction and lawful basis;
- minimum/maximum retention period;
- legal-hold authority and release procedure;
- treatment of personal data, redaction, access logging, and subject-rights conflicts;
- end-of-retention disposition and any required deletion certificate.

If no approved policy ID, retention duration, and legal basis are configured, the WORM write must fail closed. Do not assume a seven-year or other universal retention period. Retention locks can conflict with privacy and deletion obligations; obtain legal/privacy approval before enabling immutable retention for personal data.

## 6. Write protocol and failure recovery

The production review path must be an authenticated service, not direct mutation of a shared JSONL file:

1. Authenticate the reviewer and evaluate authorization.
2. Load and validate the exact manifest/artifact bytes; bind their digests.
3. Construct a canonical event with a unique event ID and idempotency key.
4. Obtain a signature from the managed signing service.
5. Persist the signed event to WORM using conditional create and the approved retention policy.
6. Read back or independently verify the immutable object/version and retention receipt.
7. Record the provider receipt and chain pointer in the operational index/outbox.
8. Acknowledge the review only after the durable receipt is verified.

Use an outbox/reconciliation state machine for partial failures. If WORM succeeds but the local index update fails, retry by the same idempotency key and reconcile the existing immutable object; never create a second decision. If signing or WORM is unavailable, leave the review pending and return a retryable failure. Never report a review as verified before steps 1–7 complete.

The portable evidence pack should include the signed attestation and WORM receipt, but the pack itself is not the WORM authority. Independent verification must fetch the exact immutable object version and compare its bytes and provider retention metadata.

## 7. Required security and reliability tests

Before production approval, add deterministic tests for:

- invalid issuer, audience, signature, nonce, expiry, clock skew, disabled subject, missing MFA, and cross-tenant token;
- spoofed `reviewer_id`, caller-supplied roles, privilege escalation, self-review, and separation-of-duties violations;
- signature tampering, canonicalization differences, unknown/rotated/revoked keys, wrong algorithm, and signing-service outage;
- duplicate event/idempotency replay, concurrent decisions, chain fork, partial write, and retry after WORM success/local-index failure;
- overwrite/delete/retention-shortening denial and legal-hold authorization;
- missing retention policy, unsupported provider mode, expired retention, and provider receipt mismatch;
- object read-back digest mismatch, wrong version ID, cross-tenant object access, and provider outage;
- recovery after process crash at every write-protocol boundary.

Run the tests against a local deterministic provider emulator and a separately authorized non-production provider integration environment. Emulator success alone is not proof of cloud WORM semantics.

## 8. Production acceptance gates

All of the following are mandatory:

- approved IdP issuer/client/tenant configuration and documented role mapping;
- server-side authorization and separation-of-duties policy;
- managed asymmetric signing key with rotation/revocation runbook;
- independently verified v2 signatures and historical key validation;
- WORM provider with immutable version IDs and verified retention receipts;
- approved retention/privacy/legal policy;
- idempotent outbox/reconciliation and crash-recovery drills;
- independent security review and provider integration evidence;
- migration policy that labels all v1 ledger events as unsigned legacy evidence.

Until every gate is satisfied, the UI and downstream consumers must display reviewer identity as unauthenticated and retention as non-WORM. No Senegal dossier may advance to a verified or Mission-eligible state solely because a v1 review event exists.

## Consequences

This design adds an authenticated service boundary, key-management dependency, provider-specific retention adapter, policy ownership, and reconciliation complexity. That complexity is intentional: identity, authorization, cryptographic integrity, and immutable retention are separate controls and must remain separately observable.

The current v1 review ledger and evidence pack remain useful for offline research integrity checks. They are not production-grade reviewer attestation or immutable archival evidence.
