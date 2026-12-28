# Senegal public e-mobility procurement signal review — 2026-12-27

## Decision summary

Added the existing UNDP Senegal account (candidate `SEN-002`) to the dossier review queue. The evidence supports a relevant public-project owner and recurring public charging-hub procurement route, but it does **not** establish a currently open charger-hardware tender.

## Primary source: Site #2 hardware RFQ

- Official notice: https://www.ungm.org/Public/Notice/321637
- Reference: `UNDP-HQ-02396` / `REQ0187691`
- Published: 2026-11-06
- Deadline: 2026-11-20 (expired)
- Scope: four DC fast chargers at minimum 100 kW each; two AC charging points; turnkey supply, installation, UAT, commissioning, SENELEC integration, local maintenance and operator training.
- UNDP identifies collaboration with SENELEC and SENTER and describes the hub as a demonstrative smart-energy project with replication potential.
- Commercial interpretation: direct hardware procurement evidence, but expired. Awardee, asset owner/operator and commissioning status remain unknown.

## Primary source: PISTA e-taxi scale-up RFP

- Official notice: https://procurement-notices.undp.org/view_negotiation.cfm?nego_id=52315
- UNGM mirror: https://www.ungm.org/Public/Notice/324538
- Reference: `UNDP-SEN-00644`
- Published: 2026-12-02
- Procurement type: RFP for an integrated technical and impact study for scaling electric taxis (PISTA); this is consulting services, not charger equipment.
- Current UNGM notice listing: https://www.ungm.org/Public/Notice/324538
- Current listing metadata: 2027-01-11 at 11:10 (GMT-4 / New York time).
- The French notice body still states the original 2026-12-21 deadline. Two third-party tender trackers report that the deadline was amended on 2026-12-11 from 2026-12-21 to 2027-01-11. This supports an amendment explanation, but the formal corrigendum bytes and live Quantum negotiation have not been independently retrieved.
- Current interpretation: 2027-01-11 is the currently published listing deadline metadata, not yet independently verified against the live negotiation. Do not use the stale body date as the current deadline, and do not treat third-party tracker data as the binding solicitation.
- Commercial interpretation: strategic downstream demand signal for fleet and charging-network planning, not a hardware purchase signal. The RFP procures consulting services, not charger equipment.

## Account treatment

The UNDP Senegal dossier now separates:
- expired direct hardware procurement (Site #2);
- new downstream planning consultancy (PISTA);
- potential future hardware packages (not yet evidenced).

The dossier remains `research_hypothesis_only`, unverified, with no Mission, CRM/D1 record, pipeline value, or external contact authorization.

## Evidence integrity

This update records public-source discovery metadata and exact source URLs. It does not claim that the original webpages or tender documents were byte-captured. The new PISTA source has `captured_at=null` and `sha256=null` until an operator saves the original response/document bytes and runs the source-capture ingest and validator. Do not use the search-result or rendered-page text as a substitute for the source artifact.

## Next evidence required

1. Retrieve the formal 2026-12-11 corrigendum and verify the current close timestamp/status in UNDP Quantum.
2. Obtain the actual solicitation documents and capture their original bytes with a real timestamp.
3. Identify Site #2 awardee, asset owner/operator and commissioning status.
4. Determine whether PISTA produces funded charging-equipment work packages, who owns procurement, and the local implementation model.
5. Only then consider a human-reviewed sales Mission.


## 2026-12-28 follow-up: official SENELEC procurement portal reconnaissance

- Official portal: https://senelec.sn/marches/passation/?tab=attributions
- Observed on: 2026-12-28 (web-rendered public listing; original response bytes not captured).
- The current public call-for-tenders table includes several notices with deadlines in late December 2026 and January 2027, including safety signage, laboratory minicars, inter-datacenter links, telecom equipment, power transformers, plant equipment, site rehabilitation, and electrical-network extension.
- The same page's published 2026 award list includes recent electrical/grid and solar-storage projects. The visible entries include a 500 MWp solar PV + 100 MW/400 MWh storage EPC award dated 2026-12-07; this is an adjacent energy-infrastructure signal, not an EV charger procurement.
- No EV charging equipment, charging hub, EV charger, or e-taxi charging procurement appears in the visible current notice/award entries inspected. This is a bounded page-level observation, not proof that no such procurement exists elsewhere or in non-public Quantum/APPEL records.
- The portal links to the 2026 procurement plan and general 2027 procurement notice. Those underlying documents and the electronic APPEL portal have not yet been downloaded or checked for EV charging-related line items.
- Commercial treatment: keep SENELEC as a strategic utility/grid integration and public-project stakeholder hypothesis; do not upgrade to an active hardware buyer based on the adjacent PV/BESS award.

## Evidence boundary and next action

This is public-web reconnaissance only. It is **not** a source-capture manifest entry: no original response body, byte length, SHA-256, or authenticated capture timestamp has been recorded. Do not create a `CAP-` ID or reviewer event from this search result. The next operator action is to save the official SENELEC page and linked 2027 procurement plan/2026 PPM using a permitted browser/export method, preserve the original bytes and capture metadata, then run the offline ingest and validator. For PISTA, obtain the formal corrigendum and confirm the live Quantum negotiation status; the UNGM page still displays a 2027-01-11 deadline in metadata while its French body still says 2026-12-21 (https://www.ungm.org/Public/Notice/324538).
