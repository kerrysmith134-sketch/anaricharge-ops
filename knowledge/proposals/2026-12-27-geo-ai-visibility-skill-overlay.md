# Proposed GEO / AI-search skill overlay — 2026-12-27

## Runtime verification status

**Runtime skill update status: `not_verified`. No runtime skill file was changed.**

- The current GitHub `main` tree does not contain `.agents/skills/`; therefore the actual runtime path, runtime file hash, loader method and active cards for `geo-ai-visibility`, `cm-llms-txt` or `cm-aeo-geo-optimizer` cannot be attested from this repository.
- The archived local snapshot `knowledge/snapshots/skills/2026-12-06/geo-ai-visibility/SKILL.md` has Git blob SHA `b30d93fcaf2e9c6e9e8a59f39c1b0d2f0a8c91e7`. It is a dated snapshot, not proof of the active runtime copy.
- `01-inventory/skills-inventory.md` lists `cm-aeo-geo-optimizer` and `cm-llms-txt` as active, `ai-seo` as merged and `programmatic-seo` as active. Their actual runtime paths and current hashes remain unverified.

## Snapshot review findings

The archived `geo-ai-visibility` snapshot includes claims that `llms.txt` is a highly controllable AI-discovery surface and recommends it as a primary GEO lever. Google's 2026-12-02 official generative-AI search guide says Google Search does not use `llms.txt` as a Search signal. The snapshot also presents some chunking/format patterns too prescriptively.

This does not prove `llms.txt` has no value for every non-Google system. It means that any such value must be demonstrated for the specific engine; it must not be sold as a Google ranking or citation lever.

## Proposed runtime edits (not yet applied)

When the actual runtime `SKILL.md` is available and its path/hash are verified, append an official-guidance overlay that:

1. Treats Google AI Overviews and AI Mode as part of core Search ranking and quality systems, including retrieval-augmented generation and query fan-out.
2. Removes `llms.txt`, artificial micro-chunking, AI-only rewrites and special schema stacking from Google-specific ranking/citation recommendations.
3. Retains clear, user-oriented page structure; do not confuse readable sections with forced machine chunking.
4. Prioritizes accurate, fresh, original, expert-led and non-commodity content with first-hand evidence.
5. Requires crawlability, index eligibility, accurate metadata and good page experience, while never promising an AI citation.
6. Separates Google GSC generative-AI scope from overall data; do not add the subset to overall totals. Current API reporting has no generative-AI query dimension or average position.
7. Treats Bing AI Performance as sampled/aggregated citation activity, not ranking, traffic or lead attribution.
8. Enforces the R16 website freeze through 2027-01-05; no page expansion, batch metadata changes or publishing during the freeze.
9. Requires source-backed claims and human approval for product, engineering, customer, certification and project facts.

## Routing recommendation

- `geo-ai-visibility`: use `knowledge/methods/geo-ai-citation.md` and card `genai_features_use_query_fanout` as the current evidence overlay.
- `cm-llms-txt`: do not disable it solely on this Google guidance; restrict its Google-related claims. Use it only for another engine when ingestion support is explicitly documented and measurable.
- `cm-aeo-geo-optimizer` and `ai-seo`: require an evidence check against the current Google guide before applying any optimization recommendation.
- `programmatic-seo`: no scaled page production during R16; after the freeze, require unique demand, unique facts and a validated commercial purpose before any page proposal.

## Acceptance criteria for a real runtime update

Before claiming this skill update is complete, record:
- exact runtime path under `.agents/skills/<skill>/SKILL.md`
- SHA-256 of the runtime file before and after
- loader / skill-preflight receipt proving the file was actually loaded
- linked method and card IDs
- regression evidence that unsupported Google-specific `llms.txt` / micro-chunking claims are not emitted
- human approval of any production-facing content change

Until these exist, report `skill_unavailable / not_verified`, not “skill updated”.
