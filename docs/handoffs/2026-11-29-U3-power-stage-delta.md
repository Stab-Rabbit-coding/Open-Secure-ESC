---
artifact_contract: "ce-handoff/v1"
created_at: "2026-11-29T01:30:00Z"
title: "70 A nacelle-64 ESC plan: U3 closed (power-stage design delta)"
summary: "docs/tools/esc70_power_stage.py gives cited 70 A FET, shunt, INA240, DRV8353S and loss values; ESC A/B build READMEs created."
keywords: ["70a", "nacelle-64", "u3", "power-stage", "ina240", "drv8353s", "loss", "sprint-close"]
cwd: "/home/user/Open-Secure-ESC"
resume_focus: "Start U4 (BOM and height verification) on branch build-70A-NAC64-s2-s3 or a new s4 branch."
repository: "Stab-Rabbit-coding/Open-Secure-ESC"
branch: "build-70A-NAC64-s2-s3"
head: "1bdd1d0 (before the U3 close-out commit)"
---

## Handoff: U3 closed (2026-11-29)

AI-generated (Claude, Anthropic). Not human-reviewed. Plan:
`docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md`, "### U3.".
Sprint started 2026-11-28 and closed 2026-11-29 (a usage-window reset fell
mid-close).

## Exit-gate result: passed

| Check | Result |
| --- | --- |
| U3 test scenarios | ADC range at 70 A; loss in W with the 42.6 W difference decomposed; copper per current case: all pinned by tests |
| Tests | 48 in `docs/tools/test_esc70_power_stage.py`; 91 repo-wide |
| Mutation check | 9 of 9 killed (with bytecode caching off; see learning) |
| ruff 0.17.1 | check and format clean |
| markdownlint, wording check | clean on staged docs |
| Verification | every value cites a tag and page, or carries the UNVERIFIED marker with a TODO 19.4 line |

## What changed

- `docs/tools/esc70_power_stage.py` with tests: the INA240 gain choice, the
  DRV8353S edges, the gate-supply f_sw ceiling (40.5 kHz), the six-step loss
  per case, the harness reproduction and decomposition, and the phase copper.
- `builds/6s/70A/CAN_485_faraday_faceted/README.md` (ESC B) holds the full
  delta. `builds/6s/70A/CAN_485_faraday_sameend_faceted/README.md` (ESC A)
  points to it and covers the egress differences. ESC B governs.
- Key results:
  - INA240A1 (20 V/V) is linear to 145 A; A2 to A4 saturate below 70 A
    (WARNING).
  - Loss is 10.60 W at 44 A, 16.77 W at 57.0 A, 18.39 W at 60 A and 24.35 W
    at 70 A. The harness gives 42.61 W at 70 A; −18.26 W of the difference is
    explained term by term.
  - The shunt carries 2.45 W at 70 A, which needs an ambient of ≤ 191 °F
    (88 °C) (CAUTION).
- `CONCEPTS.md`: added Switch Position.
- New learning:
  `docs/solutions/test-failures/mutation-check-reads-stale-bytecode.md`.

## Close-out steps

1. Doc review: coherence and feasibility reviewers. All 14 findings were
   applied, and none were carried. They included the ADC reference VR+ = VDD,
   the TDRIVE row, the dead-time lower bound, ambient-referenced shunt
   derating, and the WARNING mechanism.
2. Compound-refresh: 4 learnings reviewed, all kept.
3. Code review: three paired reviewers. Agreement within a pair is not
   independent. No cross-model peer CLI is installed, so the adversarial lens
   ran in-process. Findings 1–9 were fixed in commit `0033c4a`; finding 10 is
   carried below.
4. Compound: one learning, the stale-bytecode false survivor.

## Open findings carried forward

- The harness constants (6.67 W pour, 4.55 W gap) are copied by value from
  Serenity-UAV. A drift there leaves the 42.6 W test green. Recheck against
  `esc80_cooptimize.py` when Serenity is re-pinned.
- The f_sw above the gate-supply ceiling is only warned on the CLI, not
  refused (advisory).
- U7 should decide on a DRV8353 VDS_OCP backstop. At the lowest VDS_LVL it
  trips at about 86 A hot and 140 A cold (feasibility reviewer, not yet
  verified).
- The 25 mA I_VCP is a test condition, not a guaranteed capacity.

## UNVERIFIED items added (TODO.md §19.4)

- 19.4.b: the phase-copper widths hold the 50 A density; IPC-2152 [46] has
  not been read.
- 19.4.c: RDS(ON) at V_GSH 9 V min; the 1.65 hot ratio is a graph read.
- 19.4.d: f_sw, IDRIVE and dead time to bench-tune (U17).
- 19.4.e: the 44 A case (Serenity OD-3 note) and six-step commutation.
- 19.4.f: the 50 A parent's INA240A4 with 1 mΩ is linear only to 7.25 A.
  This is an owner fix.
- 19.4.g: the switching terms are typical-only, and the dead-time term omits
  the handshake.
- 19.4.h: U7 items, the ADC VR+ = VDD and a VDS_OCP backstop.

## Budgets

| Budget | Value |
| --- | --- |
| Loss | 24.35 W at 70 A (+8.92 W if the phase terminals change layer); 18.39 W at 60 A; 10.60 W at 44 A |
| Mass | Shunts 0.000421 lbm (0.191 g). FET mass is not sourced yet (U4). |
| Clearance | None: no layout |

CI pins ruff and pytest; markdownlint-cli2 is not pinned in CI (owner item).

## Next sprint: first read

U4 (Moderate model tier), BOM and height verification:

- the plan's "### U4." section;
- the ESC B README §1–§2;
- Serenity-UAV `tools/esc70_design.json` `_notes.h_outer_power`;
- `REFERENCES.md` [23], [49], [50].

End the sprint with `/sprint-close U4`.
