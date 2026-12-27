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


## Offline ingest adapter

`scripts.metrics.source_capture_ingest` packages an operator-saved response/export. It is intentionally **not a crawler** and does not make network requests. The sidecar must preserve the original capture metadata; the adapter does not invent or attest to the truth of those values.

Example sidecar:

```json
{
  "pilot_id": "SEN-PUBLIC-DC-FAST-2026-12",
  "capture_id": "CAP-SEN-E02-001",
  "source_id": "SEN-E02",
  "requested_url": "https://example.org/tender",
  "final_url": "https://example.org/archive/tender",
  "captured_at": "2026-12-27T10:00:00Z",
  "http_status": 200,
  "content_type": "text/plain; charset=utf-8",
  "capture_method": "browser_saved_response",
  "tool_name": "operator-browser-export",
  "tool_version": "1.0",
  "redirect_chain": [
    "https://example.org/tender",
    "https://example.org/archive/tender"
  ],
  "claims": [
    {
      "claim_id": "CLAIM-SEN-E02-PROCUREMENT",
      "excerpt": "deployment of DC charging stations across 12 sites"
    }
  ]
}
```

Run from the repository root:

```bash
python -m scripts.metrics.source_capture_ingest \
  --source /path/to/saved-response.txt \
  --metadata /path/to/capture-sidecar.json \
  --artifact-root /path/to/evidence-root \
  --manifest /path/to/manifest.json
```

The input must be a regular, non-symlink file of UTF-8 text no larger than 50 MiB. Claim excerpts are matched as exact UTF-8 byte sequences. If an excerpt occurs more than once, provide `occurrence_index` (zero-based) in that claim entry; otherwise ingest fails closed. The adapter calculates artifact and excerpt hashes, writes claim state as `pending`, and appends the capture to the manifest without overwriting prior evidence. Existing IDs, artifact paths, or claim IDs cannot be reused. Manifest writers are serialized with an exclusive lock file; if a previous process leaves a stale lock, the next ingest fails closed and requires an operator to confirm no writer is active before removing it.

The adapter validates the generated manifest before atomically replacing the manifest file. Keep the saved response and sidecar under the applicable source terms and privacy rules. The sidecar is operator-supplied provenance, not a cryptographically authenticated browser/network receipt; independently retain upstream export receipts when available.


## Deterministic Evidence Pack

`scripts.metrics.source_capture_pack` creates a self-contained directory pack from a validated manifest and its referenced artifact bytes. It does not fetch or modify source material.

Build:

```bash
python -m scripts.metrics.source_capture_pack build \
  --manifest /path/to/manifest.json \
  --artifact-root /path/to/evidence-root \
  --output /path/to/review-pack
```

Verify independently after copying or transferring the pack:

```bash
python -m scripts.metrics.source_capture_pack verify --pack /path/to/review-pack
```

Pack layout:

- `manifest.json`: byte-for-byte copy of the validated source manifest;
- `captures/**`: exact referenced artifact bytes;
- `PACK-MANIFEST.json`: deterministic, sorted inventory with each file's byte length and SHA-256.

The pack index intentionally contains no build timestamp, host path, or operator identity, so identical inputs produce identical index bytes. Verification checks every listed file, rejects missing/extra files and symlinks, validates the embedded source manifest against the copied artifact bytes, and checks that the artifact inventory matches the manifest. The index does not hash itself; retain the returned index SHA-256 in the review record or a separate trusted channel if pack identity must be anchored externally.

A successful pack verification proves internal byte consistency, not source authenticity, truth of claims, freshness, legal procurement intent, or reviewer independence. Claim decisions remain pending until separately reviewed by an identified human.
