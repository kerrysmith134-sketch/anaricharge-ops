# Public source capture provenance

The manifest and validator are a **verification contract**, not a crawler. They do not fetch pages, infer capture times, or convert the existing excerpt archives into full-page evidence.

## Capture contract (v1.1)

For each source capture, retain an operator-controlled artifact containing the exact captured bytes and record:

- requested URL, final URL, and ordered redirect chain;
- actual capture time as RFC 3339 with an explicit UTC offset;
- successful HTTP status and response content type;
- artifact path relative to the evidence root, byte length, and SHA-256 of the exact artifact bytes;
- capture method, tool name, and tool version;
- one or more claim records whose `start_byte` (inclusive) and `end_byte` (exclusive) identify the exact UTF-8 excerpt bytes in that artifact;
- SHA-256 of each exact claim excerpt.

Offsets are byte offsets, not character indexes. The validator rejects out-of-bounds ranges, ranges that split UTF-8 code points, mismatched excerpt hashes, unsafe paths, and symlinked artifacts.

## Human review

Every claim begins as `pending` with `reviewer_id=null` and `reviewed_at=null`. A claim may become `verified` or `rejected` only with a non-empty human reviewer identifier and an offset-aware RFC 3339 review timestamp. A valid artifact hash proves byte integrity only; it does not prove that a claim is true, current, independent, commercially relevant, or attributable to the legal entity under review.

## Validate

From the repository root:

```bash
python -m scripts.metrics.source_capture path/to/manifest.json --artifact-root path/to/evidence-root
python -m unittest -v scripts.metrics.test_source_capture
```

The validator is read-only and performs no network access. It must be run against the exact manifest and artifact bytes intended for review.

## Guardrails

- Never backfill `captured_at` from `captured_on`, file modification time, or a later review date.
- Do not label a short excerpt as a full-page capture.
- Do not store content where source terms, copyright, privacy, or data-handling rules prohibit retention. Prefer permitted official exports or response bodies; redact personal data where appropriate.
- Keep the existing Senegal excerpt archives unchanged. Their excerpt-only hashes are not upgraded by this schema.
- No Mission, CRM write, external contact, or pipeline qualification follows automatically from a valid capture. Human commercial review remains a separate gate.
