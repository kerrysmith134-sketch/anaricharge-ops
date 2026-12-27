# Sénégal Account-signal pilot v1 — candidate research · 2026-12-19

**Status: OBSERVATION_ONLY**  
**Branch:** `feat/senegal-account-signal-pilot-2026-12-19`  
**Decision:** Sénégal public DC fast charging · manual pilot first · public-source research only.

## 1. Pilot result

| Measure | Result | Interpretation |
|---|---:|---|
| Candidate seeds | **28** | Within the 20–30 seed target |
| Source records | **31** | Includes official procurement, company and public programme sources |
| Priority human-review queue | **8** | Proposed first set for business-owner review |
| Human-verified dossiers | **0** | No evidence has been marked verified |
| Mission v1 drafts | **0** | Correctly held until human verification and evidence archiving |
| External contacts / D1 / CRM writes / site changes | **0** | No execution or production mutation occurred |

The pool includes direct prospects, channel/integration partners, fleet operators, public project owners and ecosystem stakeholders. It is not 28 qualified buyers. The candidate registry is a research queue, not a sales pipeline.

Candidate registry: `ops/research/senegal/2026-12-19-candidate-pool-v1.json`. The source excerpt archives are `ops/research/senegal/source-excerpts/2026-12-19-excerpt-archive-v1.json` (15 excerpts) and `ops/research/senegal/source-excerpts/2026-12-27-excerpt-archive-v2.json` (8 excerpts; 6 distinct source IDs), each exact excerpt SHA-256 hashed.

Eight review-ready but still unverified dossier drafts: `ops/research/senegal/2026-12-19-review-dossiers-v1.json`. These contain role hypotheses, trigger status, public-route status and explicit evidence gaps; no candidate is marked verified.

## 2. What the public evidence says

### Strongest signal: repeatable public DC hub requirements

UNDP's first Senegal hub notice describes a public hub developed with SENELEC and SENTER, with four DC units under alternative 60kW or 100kW configurations, AC points, installation, commissioning, grid integration, maintenance and operator training. The notice is closed. Its displayed summary deadline and amended-text deadline are inconsistent (24 September vs 22 September 2026); this ambiguity does not affect the conclusion that it is expired.

The second-site notice, published 6 November 2026, specifies **four DC fast chargers of at least 100kW each**, plus two AC points, installation/UAT/commissioning, SENELEC network integration, maintenance and training. Its deadline was **20 November 2026**, so it is also closed. This is strong specification and replication evidence, not a live tender.

Primary notices:
- [UNDP public charging hub — Site 1](https://www.ungm.org/Public/Notice/312124)
- [UNDP public charging hub — Site 2](https://www.ungm.org/Public/Notice/321637)

### SENELEC: strategic account, but distinguish planning from equipment buying

A separate 2026 SENELEC notice (AMII No. 12/2026) sought a consultant to prepare a national mobility-electrification master plan, including EV charging infrastructure deployment. It cites Africa Climate Foundation funding. This is a **consulting procurement**, not an order for chargers. SENELEC is still the most important strategic utility account because it is also named as a partner in both UNDP hub notices. A secondary procurement-results page now reports a **provisional award** on 22 October 2026 to the EDF International–Tactis consortium (136,742,246 XOF TTC). This is a consultant award, not charger supply, and still needs confirmation from an official SENELEC/public procurement record. Treat EDF International–Tactis as a specification/consultant ecosystem watchlist, not a hardware buyer.

[AFD/dgMarket notice for SENELEC AMII 12/2026](https://afd.dgmarket.com/tenders/np-notice.do?keywords=&noticeId=107072743)

### Operating CPO and integration candidates

- **Arco Mobility:** a recent company launch post reports over 6,000 charging sessions in six beta weeks, about 100,000 kWh, 200+ EVs and 180+ drivers; the post says public charging access is the next step. The figures are self-reported. The post links `arco.sn` and `contact@arco.sn`; legal identity, site ownership and charger ratings remain unverified.
- **JIWO / CHARJE:** the official site identifies JIWO SARL at a Dakar address, lists `contact@jiwo.sn`, and positions CHARJE as an EV charging-management platform for businesses, institutions and municipalities. The live installed base and hardware ownership remain unknown.
- **AGT E MOTORS:** the official site lists Sen E-CHARGE network management, fast chargers, PV, EMS and BESS, and a Dakar office address. Deployed sites, nameplate ratings, OEM mix and sourcing model need confirmation.
- **Senegal Green Mobility / CONECT:** the homepage identifies a Senegalese company with two brands. CONECT describes destination/en-route fast charging, but the visible three-year station counter shows `+0`; treat it as pre-deployment until commissioned assets are evidenced.
- **WOMA:** official site describes a solar DC charging, swapping and fleet ecosystem, but mixes launch statements and future projections. Confirm whether the October 2026 launch translated into commissioned assets.

### Channel and fleet signals

- **LOXEA / CFAO Mobility:** CFAO's official 2024 release documents BYD EV sales/rental, charging and solar services, and identifies Green Infra Senegal as a customer-site charging installer. The age of the announcement means current purchasing activity must be revalidated.
- **TotalEnergies Senegal:** the same official CFAO announcement documents a partnership around two charging-station installations. It does not prove TotalEnergies is the current direct buyer or that the sites remain operational.
- **PAPS Logistics / Bako Motors:** *Le Soleil* reported a MoU signed 3 February 2026 for Bako electric vans for PAPS last-mile delivery. PAPS's official site confirms the logistics business and Senegal market, but vehicle delivery and depot needs remain unknown. Do not assume DC charging: overnight AC may be sufficient depending on the actual vans and routes.

### Public transport and development-programme ecosystem

CETUD's official BRT page identifies Dakar Mobilité as the electric-bus concessionaire and names Meridiam and FONSIS as shareholders; UNEP lists an ongoing Senegal e-mobility project through 2030 with CETUD as partner. More directly, CETUD published AMI C_PSMTES_038 for a standards consultant covering EVs and charging infrastructure, prioritising public buses and including building/parking charging prescriptions, training and stakeholder consultation. The submission deadline was **13 November 2026**, now expired; the award is unknown. This elevates CETUD as a technical specifier/programme authority, not as an evidenced charger buyer. A World Bank early-market-sounding notice involving CETUD and AGEROUTE concerns BRT road works, not a demonstrated EV-charger package.

Sources:
- [CETUD BRT project](https://cetud.sn/projet/bus-rapid-transit/)
- [UNEP/GEF Senegal e-mobility project](https://www.unep.org/gef/projects/supporting-shift-electric-mobility-senegal)
- [World Bank early market sounding, 6 October 2026](https://www.worldbank.org/en/events/2026/10/06/senegal-avis-d-engagement-pr-coce-de-march)

## 3. First human-review queue

The first eight dossiers should be reviewed in this order:

| Candidate | Why it is in the queue | Critical fact to verify |
|---|---|---|
| **Arco Mobility** | Strongest recent direct CPO launch signal; company reports meaningful beta usage and imminent public rollout | Legal entity, active station list, DC power mix and capex for opening network |
| **JIWO / CHARJE** | Local platform/integrator with official corporate identity and public partner offer | Hardware ownership, installed DC base and actual project procurement |
| **AGT E MOTORS** | Charging platform plus fast charging and PV/EMS/BESS portfolio | Commissioned sites, power/OEM mix and third-party sourcing |
| **SENELEC** | Utility, public hub partner and mobility-roadmap sponsor | Hub award/commissioning and future procurement owner; consultant award remains provisional secondary evidence |
| **LOXEA / CFAO Mobility** | Current agency and BYD showroom network plus documented charger/solar service history | Who buys chargers today and whether new customer-site projects exist |
| **PAPS Logistics** | Dated electric-van MoU plus official logistics company presence | Whether vans were delivered, depot details and whether DC is required at all |
| **Senegal Green Mobility / CONECT** | Named local charging developer, but appears pre-deployment | Legal entity, funded rollout and actual commissioned sites |
| **CETUD** | Public transport authority, active e-mobility programme and standards role | Consultant award, technical standards work and future packages; not direct hardware buyer |

Green Infra is kept as a related CFAO entity under the LOXEA family for the first review pass. Dakar Mobilité remains a separate second-wave fleet account because the BRT charging supply may already be contracted. UNDP is an expired-tender watchlist, not a current open-bid target. EDF International–Tactis is recorded separately as a provisional-award consultant/specification influencer; it is not included in the eight-account review queue or treated as a charger buyer.

## 3A. Commercial role fit for Anari

This is a role hypothesis, not a forecast. A lead is not a qualified buyer until the team confirms project ownership, hardware procurement authority, DC power requirement, timing and budget.

| Entity | Likely relationship | Anari sales motion | Main gating evidence |
|---|---|---|---|
| **Arco Mobility** | Direct CPO buyer candidate | CPO expansion / charger supply discovery | Owned/contracted site list, DC rating mix, capex and rollout date |
| **JIWO / CHARJE** | Integrator, platform and channel partner | OEM / integration partnership | Active project pipeline, hardware procurement responsibility, third-party OEM openness |
| **AGT E MOTORS** | Integrator, platform, possible competitor or partner | Technical partner assessment | Commissioned sites, own-brand vs sourced hardware, client projects and sourcing model |
| **SENELEC** | Utility, project sponsor, grid partner and possible buyer | Institutional account / future hub procurement mapping | Hub award/commissioning, future rollout, asset owner and procurement route |
| **LOXEA / CFAO** | EV distributor and installation channel | Customer-site and fleet channel mapping | Who procures chargers and current BYD/fleet/site project volume |
| **PAPS Logistics** | Fleet buyer candidate, execution unconfirmed | Fleet electrification feasibility | Van deliveries, battery/charge curves, depot, dwell windows; AC may be sufficient |
| **Senegal Green Mobility / CONECT** | Pre-deployment CPO developer | Funded rollout watch | Commissioned stations, permits, grid connection and procurement owner |
| **CETUD** | Public authority and specification influencer | Standards / programme intelligence | Future work packages and the separate entity that actually buys chargers |
| **EDF International–Tactis** | Consultant / specification influencer | Ecosystem watch only | Official final award and consultant scope; not an equipment buyer |

For fleet prospects, DC fit must be demonstrated rather than presumed. A light commercial fleet with overnight depot dwell may be better served by AC charging. For integrators, Anari should test whether the company actually buys third-party hardware rather than assuming that an EV charging website implies OEM demand.

## 4. Evidence quality, hashing and Mission v1 gate

Evidence grades:
- **A:** official procurement, government, utility, public authority or development-agency source.
- **B:** official company website, company press release or company social account. Self-reported operating claims are still unverified.
- **C:** credible third-party reporting; corroboration required.
- **D:** directory/aggregator only; discovery clue only.

All 28 candidates currently have:
- `evidence_status = unverified`
- `verified_by = null`
- `verified_at = null`
- `commercial_stage = unknown`

The research stores 15 short verbatim source excerpts in `ops/research/senegal/source-excerpts/2026-12-19-excerpt-archive-v1.json` and 8 additional excerpts in `ops/research/senegal/source-excerpts/2026-12-27-excerpt-archive-v2.json` (23 total). Each record has an individual SHA-256 digest. **The digest scope is only the exact UTF-8 excerpt string, not the full source page.** These are reproducible excerpt archives, not full-page captures and not proof of factual accuracy. For each dossier approved for human review, a complete source capture or controlled evidence extract must still be frozen, timestamped in RFC3339, hashed and linked to the resolved legal entity. Grade C award/MoU records require primary-source corroboration. Only then may the business owner set `verified_by` / `verified_at`.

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

## 7. Evidence revalidation addendum · 2026-12-19

The second research pass materially changed the queue:
- Arco Mobility is now ranked first because its company launch post contains a recent quantified activity claim and a stated move toward public charging. Metrics remain self-reported.
- SENELEC's mobility master-plan consultant procurement was not a charger tender. A secondary source reports a provisional award to EDF International–Tactis on 22 October 2026; the official final award remains to be confirmed.
- CETUD issued a separate standards consultancy AMI (C_PSMTES_038), closed 13 November 2026. This covers EV and charging-infrastructure standards and makes CETUD a specifier/programme influence account, not an evidenced charger buyer.
- PAPS now has a linked official corporate site, but the electric-van MoU remains unverified as executed. DC fast charging should not be assumed before checking van charging curves, depot dwell and route utilisation.
- Senegal Green Mobility / CONECT appears to be pre-deployment rather than a verified operating CPO; the site displays a +0 deployment counter.

One additional ecosystem entity is recorded outside the eight-account review queue: **EDF International–Tactis**, a provisional consultant-award watchlist entry, not a direct buyer.

## 8. Scope and safety

- Public-source research only; no login walls, paid sources, closed groups or private contact data.
- No outbound, email, phone, WhatsApp, CRM/D1 write, paid spend, public publishing or site change.
- The website freeze remains respected.
- Existing public procurement notices are historical evidence only where their deadlines have passed.


## 9. Second-pass operator and project-finance validation · 2026-12-19

### JIWO / CHARJE — stronger CPO signal, but network claims conflict
- The JIWO Charje brand site links back to `jiwo.sn`, displays the same Dakar address, and reports a first Dakar charger in June 2022 and ten chargers across Dakar by March 2023. A company blog dated 1 May 2023 announced five additional stations in Thiès. These are historical company statements, not independent commissioning records.
- Its current partner page claims 50+ stations, 99.9% availability and 5k+ active users. The same page's availability/occupancy counters display zero while a featured Dakar station card shows 60kW DC and three chargers. This is an internal page-data inconsistency; the counters, network statistics and station card must not be treated as independently verified production telemetry.
- Role hypothesis is upgraded from integrator/platform-only to **CPO/network operator + platform/integrator**, but ownership versus partner-hosted assets, station inventory, OEM/power mix and procurement authority remain unknown. Keep the candidate unverified.

### AGT E-MOTORS — investor-reported project protocol, not confirmed deployed capital
- Zaman Capital's public investor announcement states that an investor consortium signed an investment protocol with Africa Green Transport on 21 November 2024 to co-develop an EV charging network, with AGT E-MOTORS created to lead the project. It also references fuel-station partnerships under EV-PETRODIS and an AIBD taxi-replacement protocol.
- The announcement provides no amount, closing evidence, capital drawdown, procurement record, commissioned site inventory or charger nameplate list. The 500-taxi programme remains a protocol/plan claim, not proof of delivered vehicles or charging demand.
- AGT remains classified as a project developer / integrator / potential competitor or technical partner, not a qualified hardware buyer.

### Legal-entity lookup limitation
- The Senegal Ministry of Justice's SEN'INFOGREFFE portal was identified as the official RCCM information service. The public landing page says full documents and services require registration; the accessible web view did not provide a usable entity extract for Arco Mobility, JIWO SARL or AGT E-MOTORS. This is **not evidence that any entity is unregistered**. All three legal-entity/RCCM/NINEA checks remain open.
- No new independent corroboration was found for Arco's self-reported beta metrics or for the actual ownership, OEM and power rating of its stations.

### Updated evidence ledger
- 28 candidate seeds / 31 source records / 8 human-review dossiers / 0 human-verified dossiers / 0 Mission drafts.
- 22 short excerpt strings are archived across v1 (15, captured_on 2026-12-19) and v2 (7, captured_on 2026-12-27). Hash scope remains the exact excerpt only, not the full page; exact capture timestamps were not recorded.
- All candidate and dossier states remain `unverified`; `verified_by`, `verified_at` and `commercial_stage` remain null/unknown as required. No outreach, CRM/D1 write, public publishing, spend, website edit or provider execution occurred.


## 10. Public-source revalidation — 2026-12-27

This pass adds one official SENELEC source record (SEN-E31) and eight dated excerpt records. The candidate registry remains 28; no account was promoted to verified.

### Revalidated account facts

- **Arco Mobility (SEN-E05):** its public LinkedIn launch post is accessible. It self-reports six beta weeks, over 6,000 charging sessions, nearly 100,000 kWh, 200+ EVs and 180+ drivers, and says public charging is the next step. The post links `arco.sn` and `contact@arco.sn`; the website's `/bornes` page did not load in this research environment. This strengthens the CPO launch signal but remains self-reported; no station inventory, charger rating, ownership or public rollout date is verified.
- **JIWO / CHARJE (SEN-E04):** the current official JIWO/CHARJE page confirms the platform positioning for businesses, institutions and municipalities, gives a Dakar address and public contacts including `charje@jiwo.sn`, `contact@jiwo.sn` and a public phone route. This is a more actionable public route than the archived snapshot alone, but does not prove installed base, charger ownership or buying authority.
- **AGT E-MOTORS (SEN-E06):** the current official site positions Sen E-CHARGE as charger-network management for operators and lists fast charging, EVs, PV, EMS and BESS. It lists a Dakar address and public business contacts. These support an integrator / potential competitor / channel-partner classification; they do not establish a commissioned site inventory, power mix or hardware procurement.
- **SENELEC (SEN-E31):** its official website exposes a `Guichet Unique / Département Grands Comptes` route for grid-connection inquiries, approval, work acceptance and commissioning. This is a public utility/project interface, not a charger purchase signal. The candidate remains a strategic utility / grid partner account.
- **Senegal Green Mobility / CONECT (SEN-E07):** the current official site still displays a three-year charging-station deployment counter of `+0`. Keep it as a pre-deployment watchlist until a commissioned station is evidenced.
- **LOXEA / CFAO (SEN-E08/E14):** the official CFAO 2024 announcement documents BYD EV sales/rental, charging-station installation and a TotalEnergies partnership; the current LOXEA network page lists three Senegal agencies and a BYD site. This supports channel presence, not current charger procurement authority.
- **PAPS (SEN-E10/E25):** the official site confirms an operating logistics business and public Senegal contact route. The Bako van MoU remains supported by secondary reporting only; no official delivery, depot or charging requirement was found. DC suitability remains unknown; overnight AC may suffice.
- **CETUD (SEN-E24):** the official PDF confirms the standards consultancy scope includes building and parking EV-charging prescriptions and training. The 13 November 2026 deadline is expired; this is a specifier/programme role, not an equipment tender.

### Review-queue guidance

Keep the eight dossiers unverified. For the first human review, prioritize:
1. Arco Mobility — direct CPO launch, but validate station ownership, live locations, power and public opening.
2. JIWO / CHARJE — clear local platform and public institutional/company route; establish who buys hardware and whether third-party OEM supply is accepted.
3. AGT E-MOTORS — clear charging/energy portfolio; establish whether it is an integrator, competitor, reseller or actual hardware buyer.
4. SENELEC — strategic utility and grid partner; map the asset owner and procurement route separately from the Guichet Unique.
5. LOXEA / CFAO — channel/fleet route; identify who actually procures chargers today.

Green Mobility, PAPS and CETUD remain watchlist/specifier/fleet hypotheses pending deployment, fleet and procurement evidence. Do not inflate the queue with expired tenders or public-sector influencers as if they were direct buyers.

### Evidence state

- Source registry: 31 records.
- Excerpt archives: 15 records in v1 + 8 records in v2 = 23 excerpt records.
- All SHA-256 values bind exact UTF-8 excerpt strings only.
- The 8 v2 excerpt hashes were independently recomputed and matched 8/8; structural validation confirms all candidate, dossier and archive source references resolve, with no duplicate source IDs.
- Exact capture timestamp for this pass was not recorded; v2 records use `captured_at: null` and `captured_on: 2026-12-27`.
- All 28 candidate statuses remain `unverified`; no `verified_by`, `verified_at`, commercial stage, Mission, CRM/D1 record or outbound action was created.


## 11. Adjacent local EPC / installation channel watchlist — 2026-12-27

A separate watchlist is recorded in:
- `ops/research/senegal/2026-12-27-channel-partner-watchlist-v1.json`
- `knowledge/reports/2026-12-27-senegal-channel-partner-watchlist.md`

The SENELEC official Guichet Unique page lists LSE, SICOTAME, SAHE SARL and SIREL among service providers for HTA/BT works. Their own official sites support relevant electrical infrastructure capabilities and public Dakar business contacts. They may be useful local EPC, commissioning or maintenance partners for high-power DC charging sites.

- **LSE**: HTA/BT transformer substations, industrial electrical design/execution, automation and maintenance; part of Sogea-Satom / VINCI Construction according to its company history.
- **SICOTAME**: industrial electricity, HT/MT networks, transformer substations and maintenance; its own references include SENELEC network projects.
- **SAHE SARL**: MV/LV lines, transformer substations, electrical cabinets, civil/electromechanical works and solar pumping.

These are **channel-partner candidates, not direct charger buyers**. No EV-charger-specific installation reference was found for any of the three. SENELEC's provider list has no visible publication date; current approval must be reconfirmed. The five are kept outside the 28-candidate CPO/buyer denominator and remain unverified. No outreach, CRM/D1, Mission or outbound action was created.
