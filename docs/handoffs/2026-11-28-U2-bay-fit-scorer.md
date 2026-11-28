---
artifact_contract: "ce-handoff/v1"
created_at: "2026-11-28T19:29:14Z"
title: "70 A nacelle-64 ESC plan: U2 closed (bay fit scorer)"
summary: "docs/tools/bay_partition_fit.py scores any bay list against five partition options; 43 tests, 9-mutation check."
keywords: ["70a", "nacelle-64", "u2", "bay-partition-fit", "scorer", "sprint-close"]
cwd: "/home/user/Open-Secure-ESC"
resume_focus: "Start U3 (70 A power-stage design delta) on branch build-70A-NAC64-s2-s3."
repository: "Stab-Rabbit-coding/Open-Secure-ESC"
repo_root_sha: "8406062ebd47"
branch: "build-70A-NAC64-s2-s3"
head: "12f29e9 (before the U2 close-out commit)"
---

## Handoff: U2 closed (2026-11-28)

AI-generated (Claude, Anthropic). Not human-reviewed. Plan:
`docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md`. The branch
also carries the REC1 commits from PR #25, which is not merged yet.

## Exit-gate result: passed

| Check | Result |
| --- | --- |
| Tests | 43 pass (`/usr/bin/python3 -m pytest -q docs/tools/test_bay_partition_fit.py`) |
| Mutation check | 9 of 9 mutations turn tests red |
| ruff 0.17.1 | check and format clean |
| G1 golden | reproduces issue 23's margins within 3 mm² of rounding |

The tool is documented in its module docstring, with sources. TODO 19.3 is
checked.

## What was built

- `docs/tools/bay_partition_fit.py` scores a bay list against five options:
  `axial_two`, `axial_shared`, `lateral`, `isolators_on_power` and `split`.
  - A bay list has one or two bays per ESC. Panels may carry per-ring tapers
    and keep-out bands.
  - It reports a per-face margin for each scoring row, in in² (mm²).
  - In a one-bay ESC, the power panel and the signal panel are separate rows,
    as in `esc80_cooptimize.py`.
  - It refuses malformed input and names the bad field.
  - It warns when the input is marked INVALID.
  - CLI: `python3 docs/tools/bay_partition_fit.py <bays>.json [--option X] [--json]`.
- `docs/tools/test_bay_partition_fit.py` covers:
  - the G1 goldens;
  - every option's numeric margin;
  - the negative control;
  - one-bay rows;
  - the egress rules;
  - 20 refusal cases;
  - the taper and keep-out geometry;
  - the CLI exit codes.
- `docs/tools/bay_lists/g1_issue23_INVALID.json` is transcribed from issue
  23's table. It is the arithmetic golden only.
- `docs/tools/bay_lists/esc70_needs.json` holds the area needs.
- New learning:
  `docs/solutions/logic-errors/fit-scorer-must-reject-nonpositive-geometry.md`.

## Decisions

- **Barrier strip:** 7.5 + 2 × 1.43 = 10.36 mm, reusing
  `isolation_envelope.py`.
- **Lateral barrier:** charged as two edge strips along the run. This is a
  stated judgement call; `esc80_cooptimize.py` charges nothing for it.
- **One-bay barrier width:** spans the signal panel only, following the
  harness.

## UNVERIFIED items added

- **TODO 19.3.a:** the `esc70_needs.json` area needs (analytical, from 50 A
  courtyards).
- **TODO 19.3.b:** the 1.43 mm barrier inset, transferred from the 50 A pin
  inset to 70 A.
- **TODO 19.3.c:** the lateral width floor of 31.86 mm, which uses the 50 A
  widest part (12.90 mm).

## Open findings carried forward

- **Tests not run in CI (owner decision).** `.github/workflows/lint.yml` runs
  ruff only; no job runs pytest. Adding a pytest step changes CI, which is
  outside U2's files.
- **Heights not checked.** The scorer checks area only. The output says so.
  Part heights against the caps stay U4/U10 work.
- **Harness reserves.** Loop end reserves and the cooling lane are assumed
  already deducted from the panel areas. The docstring says so; the code does
  not enforce it.
- **Unattributed constant.** `isolation_envelope.py`'s `EDGE_MARGIN_MM` (0.55
  mm) has no source, per `bom-creepage-audit-can485-faraday.md:162`. It now
  feeds the lateral width floor.
- **Deferred P3 maintainability items:**
  - analytic integration in place of the 0.05 mm step;
  - memoizing `panel_area`;
  - the module-level `sys.path` insert.
- **Review coverage.** The six review lenses ran as three paired
  fresh-context reviewers, and the adversarial lens ran in-process. No
  cross-model peer CLI is installed.

## Budgets

No hardware was designed. Mass: 0 lbm. Loss: 0 W. Clearance: none.

## Fragile local state (machine-local)

- `/home/user/stab-rabbit-coding/serenity-uav`: the sparse checkout used to
  check the model against `esc80_cooptimize.py`. It is lost with the
  container.
- The mutation-check script lives in the session scratchpad and is not in
  the repo. Its method is recorded in the learning above.

## Next sprint: first read

U3 (Advanced model tier), on the same branch:

- the plan's "### U3." section;
- `builds/6s/50A/CAN_485_faraday_faceted/README.md`;
- `docs/tools/conductor_sizing.py`;
- `REFERENCES.md` [46] and [49];
- Serenity-UAV `tools/esc70_design.json`.

End the sprint with `/sprint-close U3`.
