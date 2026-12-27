# Senegal account intelligence — buyer-intent qualification gate (2026-12-27)

## Purpose

Separate account relevance from current charger procurement intent. The existing 0–15 score is an exploratory research-triage score; it is not a purchase probability, SAL, SAQO, pipeline value or authorization to create a Mission.

## Findings from the eight-dossier review queue

| Account | Commercial role hypothesis | Current hardware-buying evidence |
|---|---|---|
| SENELEC | Strategic utility, grid partner and public specifier | No current hardware procurement evidenced; UNDP hub tenders expired and master-plan work is consultancy |
| Arco Mobility | CPO/network operator candidate | Self-reported operating and public-access expansion signal only; no funded hardware procurement evidenced |
| JIWO / CHARJE | CPO or charging-platform integrator candidate | Historical rollout and unverified 50+ station claim; no current procurement trigger evidenced |
| AGT E-MOTORS | Charging integrator, project developer or competitor | Project-development signal unverified; investment close, funded sites and external OEM procurement unknown |
| Green Mobility / CONECT | Pre-deployment CPO candidate | Rollout ambition, but no commissioned DC deployment evidenced in the reviewed source set |
| LOXEA / CFAO Mobility | Vehicle-distribution and customer-site channel | Historical charging installations; current charger buyer, supplier and procurement pipeline unknown |
| PAPS Logistics | Fleet-operator candidate | MoU execution, vehicle delivery, depot and DC suitability unverified |
| CETUD | Public transport programme and technical-specification influencer | Expired standards consultancy, not hardware procurement; purchasing entity and budget authority unknown |

## Implemented control

Each dossier now carries a `commercial_qualification_gate` with:
- `role`: account role hypothesis;
- `hardware_purchase_signal`: explicit state of current purchase evidence;
- `basis`: source-grounded reason for the state;
- `next_evidence`: specific proof required to advance;
- `mission_gate`: human-review conditions before creating a qualified sales Mission or assigning pipeline value;
- `review_status=research_hypothesis_only`;
- `verified_by=null` and `verified_at=null`.

No dossier is promoted to verified. No Mission, CRM/D1 record or outbound action is created.

## Evidence-capture limitation

The 2026-12-27 excerpt archive explicitly has `captured_at=null`; only `captured_on=2026-12-27` is known. The archive records short excerpts and hashes of exact excerpt strings, not complete pages. This review preserves that limitation and does not backfill an invented timestamp. Before any excerpt is used as Mission-grade evidence, capture the full source or controlled extract, record a real RFC3339 capture timestamp, hash exact bytes, and have a human reviewer validate the claim.

## Validation

A regression test verifies:
- all eight dossier IDs exist in the candidate pool and are unique;
- every dossier has an explicit commercial gate and evidence basis;
- all remain unverified, with no Mission draft or external contact authorization;
- CETUD's expired standards consultancy and SENELEC's expired hub tenders are not represented as current charger procurement.

The workflow path filters now include the new test and dossier JSON. GitHub Actions must pass on Python 3.12 and 3.13 before this stacked PR is considered validated.

## Stop line

This is an evidence-classification improvement, not a prospecting authorization. The 28-candidate pool remains unchanged; channel partners remain outside that denominator. No external outreach, provider execution, website changes, paid spend, publication, CRM/D1 writes or production deployment are authorized by this work.
