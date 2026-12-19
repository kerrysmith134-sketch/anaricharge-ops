# Sénégal Account-signal pilot v1 — candidate research · 2026-12-19

**Status: OBSERVATION_ONLY**  
**Branch:** `feat/senegal-account-signal-pilot-2026-12-19`  
**Decision:** Sénégal public DC fast charging · manual pilot first · public-source research only.

## 1. Pilot result

| Measure | Result | Interpretation |
|---|---:|---|
| Candidate seeds | **27** | Meets the 20–30 seed target |
| Priority human-review queue | **8** | Proposed first set for business-owner review |
| Human-verified dossiers | **0** | No evidence has been marked verified |
| Mission v1 drafts | **0** | Correctly held until human verification and evidence archiving |
| External contacts / D1 / CRM writes / site changes | **0** | No execution or production mutation occurred |

The pool includes direct prospects, channel/integration partners, fleet operators, public project owners and ecosystem stakeholders. It is not 27 qualified buyers. The candidate registry is a research queue, not a sales pipeline.

Candidate registry: `ops/research/senegal/2026-12-19-candidate-pool-v1.json`.

Eight review-ready but still unverified dossier drafts: `ops/research/senegal/2026-12-19-review-dossiers-v1.json`. These contain role hypotheses, trigger status, public-route status and explicit evidence gaps; no candidate is marked verified.

## 2. What the public evidence says

### Strongest signal: repeatable public DC hub requirements

UNDP's first Senegal hub notice describes a public hub developed with SENELEC and SENTER, with four DC units under alternative 60kW or 100kW configurations, AC points, installation, commissioning, grid integration, maintenance and operator training. The notice is closed. Its displayed summary deadline and amended-text deadline are inconsistent (24 September vs 22 September 2026); this ambiguity does not affect the conclusion that it is expired.

The second-site notice, published 6 November 2026, specifies **four DC fast chargers of at least 100kW each**, plus two AC points, installation/UAT/commissioning, SENELEC network integration, maintenance and training. Its deadline was **20 November 2026**, so it is also closed. This is strong specification and replication evidence, not a live tender.

Primary notices:
- [UNDP public charging hub — Site 1](https://www.ungm.org/Public/Notice/312124)
- [UNDP public charging hub — Site 2](https://www.ungm.org/Public/Notice/321637)

### SENELEC: strategic account, but distinguish planning from equipment buying

A separate 2026 SENELEC notice (AMII No. 12/2026) sought a consultant to prepare a national mobility-electrification master plan, including EV charging infrastructure deployment. It cites Africa Climate Foundation funding. This is a **consulting procurement**, not an order for chargers. SENELEC is still the most important strategic utility account because it is also named as a partner in both UNDP hub notices. The award status and future implementation packages remain unknown.

[AFD/dgMarket notice for SENELEC AMII 12/2026](https://afd.dgmarket.com/tenders/np-notice.do?keywords=&noticeId=107072743)

### Operating CPO and integration candidates

- **Arco Mobility:** its company post describes a Dakar charging platform, connected chargers, mobile payment and fleet management, and reports operating metrics. Those metrics are self-reported and require independent verification.
- **JIWO / CHARJE:** the official site positions CHARJE as a charging application/platform and partner proposition for businesses, institutions and municipalities; installed base and hardware ownership remain unknown.
- **AGT E MOTORS:** the official site lists Sen E-CHARGE network-management capabilities, ultra-fast chargers, PV, EMS and BESS. Reported station ratings and installed sites need confirmation.
- **Green Mobility / CONECT:** official positioning covers fast charging and on-site/destination/en-route services. Its page's station counters are zero-style placeholders; they are not evidence of an installed operating network.
- **WOMA:** official site describes a solar DC charging, swapping and fleet ecosystem, but mixes launch statements and future projections. Confirm whether the October 2026 launch translated into commissioned assets.

### Channel and fleet signals

- **LOXEA / CFAO Mobility:** CFAO's official 2024 release documents BYD EV sales/rental, charging and solar services, and identifies Green Infra Senegal as a customer-site charging installer. The age of the announcement means current purchasing activity must be revalidated.
- **TotalEnergies Senegal:** the same official CFAO announcement documents a partnership around two charging-station installations. It does not prove TotalEnergies is the current direct buyer or that the sites remain operational.
- **PAPS Logistics / Bako Motors:** *Le Soleil* reported a February 2026 MoU to supply electric vans for PAPS urban last-mile delivery. This is a good fleet trigger, but delivery, fleet size, depot and charger requirement are unknown.

### Public transport and development-programme ecosystem

CETUD's official BRT page identifies Dakar Mobilité as the electric-bus concessionaire and names Meridiam and FONSIS as shareholders; CETUD also identifies CRRC as the electric-bus supplier. UNEP lists an ongoing Senegal e-mobility project through 2030 with CETUD as partner. These are meaningful ecosystem relationships, but existing BRT charging may already be contracted. A World Bank early-market-sounding notice involving CETUD and AGEROUTE concerns BRT road works, not a demonstrated EV-charger package.

Sources:
- [CETUD BRT project](https://cetud.sn/projet/bus-rapid-transit/)
- [UNEP/GEF Senegal e-mobility project](https://www.unep.org/gef/projects/supporting-shift-electric-mobility-senegal)
- [World Bank early market sounding, 6 October 2026](https://www.worldbank.org/en/events/2026/10/06/senegal-avis-d-engagement-pr-coce-de-march)

## 3. First human-review queue

The first eight dossiers should be reviewed in this order:

| Candidate | Why it is in the queue | Critical fact to verify |
|---|---|---|
| **SENELEC** | Utility, public hub partner and national mobility-roadmap sponsor | Award/outcome of the two hub tenders; owner of future rollout and vendor route |
| **Arco Mobility** | Emerging CPO with company-reported charging activity and a public-facing platform | Legal entity, real commissioned sites, charger ratings, ownership and expansion capex |
| **JIWO / CHARJE** | Local energy integrator and charging platform | Active installed base, hardware-vs-software role and DC charger sourcing |
| **AGT E MOTORS** | Charging management, fast chargers and PV/BESS offer | Actual sites, DC nameplate power, OEM mix and buying model |
| **Green Mobility / CONECT** | Dedicated charging brand with fast-charging positioning | Whether any stations are commissioned and who owns the infrastructure |
| **LOXEA / CFAO Mobility** | EV distribution, installation, solar and after-sales channel | Current project volume and whether LOXEA, Green Infra or end clients procure hardware |
| **PAPS Logistics** | Dated electric-van MoU and last-mile fleet use case | Whether vans were delivered, fleet/depot details and charging window |
| **CETUD** | Public transport authority and UNEP e-mobility programme partner | Work packages, feeder fleet plans and actual procurement owner for charging assets |

Green Infra is kept as a related CFAO entity under the LOXEA family for the first review pass. Dakar Mobilité remains a separate second-wave fleet account because the BRT charging supply may already be contracted. UNDP is an expired-tender watchlist, not a current open-bid target.

## 4. Evidence quality, hashing and Mission v1 gate

Evidence grades:
- **A:** official procurement, government, utility, public authority or development-agency source.
- **B:** official company website, company press release or company social account. Self-reported operating claims are still unverified.
- **C:** credible third-party reporting; corroboration required.
- **D:** directory/aggregator only; discovery clue only.

All 27 candidates currently have:
- `evidence_status = unverified`
- `verified_by = null`
- `verified_at = null`
- `commercial_stage = unknown`

This initial registry stores URLs, source descriptions and publication dates, but does not yet archive the exact source bodies or compute evidence SHA-256. It is deliberately **not** a Mission v1 evidence bundle. For each dossier approved for human review, the exact source extract must be frozen, timestamped in RFC3339, hashed and linked to the resolved legal entity. Only then may the business owner set `verified_by` / `verified_at`.

No Mission drafts have been created. Once 5–8 dossiers pass human verification, create at most three `status: draft` Missions, with only research / account-qualification / opportunity-brief / email-draft tasks. Keep commercial stage `unknown` and the six qualification flags `null`. Run the Mission v1 validator against every draft. No `email_send`, CRM write, D1 write or provider action is included.

The previously recorded Senegal SAQO / USD 80k commercial signal remains a separate internal anchor. The 18 December replay says its page/source attribution is unknown. It is not counted as a new candidate and is not attributed to SENELEC, UNDP or any other account in this pilot.

## 5. Human validation checklist

For each shortlisted candidate, record:

1. Exact legal entity, normalized domain and related-company / parent relationship.
2. Source-backed, dated trigger and its current state (open, awarded, completed, cancelled, or unknown).
3. Actual fleet, sites, charger quantity, DC power, connector mix, grid capacity and use profile where publicly verifiable.
4. Actual buyer, technical specifier and budget/procurement owner role (roles only; do not collect personal data in this artifact).
5. Public corporate/institutional contact route; no personal emails or phone numbers.
6. D1/CRM duplicate or suppression check must be performed by an authorized internal operator before any future outreach. This pilot has not read or written those systems.
7. Human decision: verified / rejected / keep unverified, with reviewer identity, timestamp, reason and archived source hash.

## 6. Stop line and next stage

Pilot target window: 14 days from 19 December 2026. Review the stop line on **2 January 2027**:
- 20–30 candidate seeds;
- 5–8 human-verified dossiers;
- at least one Mission v1 draft that passes the validator; maximum three.

If fewer than five verified dossiers exist by the stop line, stop expansion and review source quality, entity identity and segment fit before writing the automation engine. Do not widen geography simply to meet the count.

**No scripts or automation were built in this manual-first round.** The next engineering stage begins only after the human-reviewed dossier set reveals stable fields, evidence patterns, duplicate rules and failure cases.

## 7. Scope and safety

- Public-source research only; no login walls, paid sources, closed groups or private contact data.
- No outbound, email, phone, WhatsApp, CRM/D1 write, paid spend, public publishing or site change.
- The website freeze remains respected.
- Existing public procurement notices are historical evidence only where their deadlines have passed.
