# Skill delta — ICP scoring, lead feedback and commercial topic prioritization

Date: 2026-12-16
Targets: icp-persona, search-keywords, content-brief
Status: proposed append-only update; live .agents/skills not modified by this repository PR.

## Why
The D1 → lifecycle → Brevo chain already exists. The gap is an explainable prioritization and feedback layer between intake and human sales gates. The current Growth Operating Charter explicitly separates Lead Fit / Intent Score from Deal Probability; neither a high score nor a website action proves SAQO.

## Append to icp-persona
- Separate company/account fit, buyer-role evidence, market fit, product/project fit, buyer intent and sales acceptance.
- Use the current charter buyer groups: CPO, EPC/engineering contractor, fleet operator, distributor, energy/project owner.
- Free-text segment matches are candidate hints, not verified account classification. Show matched evidence.
- Unknown remains unknown, not a negative signal.
- Marketing consent is not a fit signal and never establishes sales eligibility.
- Output Lead Fit and Lead Intent separately. Do not output Deal Probability without a validated mature-outcome dataset and calibration.
- Use scripts/metrics/lead_priority.py score <submission_id> for read-only triage. It cannot change lifecycle stage, qualification flags, CRM, consent or D1.
- Six-condition SAQO eligibility remains authoritative and human-confirmed.

## Append to search-keywords and content-brief
- Evaluate topics against commercial ICP demand, not aggregate search volume alone.
- Use D1 lifecycle evidence for project types, source pages, objections, lost reasons and SAL/SAQO/Won counts.
- GSC query data is incomplete due anonymization; missing queries are not zero. Treat page demand and sales evidence as separate signals.
- A page associated with one SAQO is a clue, not proof of a repeatable conversion source.
- Small or immature cohorts report counts only. The default report computes no conversion rates.
- content_path_feedback feeds internal topic briefs only; it does not authorize publishing or page changes.
- During R16 freeze (2026-12-15 through 2027-01-05), recommendations are analysis-only.

## Evidence and falsifiers
- Claim: separating account fit and intent improves triage explainability. Falsifier: sales reviewers find scores misrepresent evidence or create more rework than manual review.
- Claim: lifecycle data improves topic selection. Falsifier: source paths are missing or cohorts are too immature; report insufficient evidence.
- Claim: buyer segments can be identified from intake text. Falsifier: false segment matches appear in manual review; tighten patterns and mark ambiguity unknown.
- Acceptance: component-level evidence, unknown fields, no PII, no state mutation, no Deal Probability, no SAQO shortcut. Feedback outputs separate counts from rates.

## Research context
A 2026 Journal of Personal Selling & Sales Management study proposes profiling firms before lead ranking, combining organizational profiling and later ranking. It was validated across three B2B service industries; it supports the design distinction but does not prove that its model generalizes to EV charging hardware.
https://doi.org/10.1080/08853134.2026.2633231

## Runtime update
- [ ] Read live .agents/skills/icp-persona/SKILL.md, search-keywords/SKILL.md and content-brief/SKILL.md.
- [ ] Append rules without replacing existing text.
- [ ] Snapshot and run skill_binding_check.py --strict plus relevant regression tests.
- [ ] Manually audit a small sample before treating score weights as stable.
- [ ] Keep scoring read-only until sales reviewers validate usefulness.


## Additional integrity contract (2026-12-16)
- The daily feedback report validates every ledger row before time-window filtering; an invalid timestamp is never silently dropped.
- Unknown lifecycle status values and invalid pipeline amounts fail closed with aggregate counts only.
- Pipeline values are treated as finite, non-negative whole USD because the report's confirmed-pipeline metric is an integer-USD measure; no negative clipping or silent float truncation.
- The report discloses total ledger rows, rows outside the selected window, and an explicit `no_records_in_window` state so an empty cohort is not misread as an empty ledger.
