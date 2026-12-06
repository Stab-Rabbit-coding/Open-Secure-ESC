---
date: 2026-12-06
problem_type: logic_error
category: logic-errors
module: tools
component: tooling
severity: high
symptoms:
  - "ESC B isolators_on_power_shared was reported to hold the +/-10 % sweep (+5 mm2 worst corner); it fails there (-26 mm2)"
  - "isolators_on_power moved the barriers to the power bay but left the isolators charged to the logic bay"
root_cause: logic_error
resolution_type: code_fix
applies_when:
  - "Adding a need, cost or sub-area to docs/tools/bay_partition_fit.py or any fit calculator"
  - "Sweeping inputs for sensitivity in docs/tools/partition_trade.py or a similar harness"
  - "An option moves one part of a group between bays or boards"
tags:
  - fit-scorer
  - sensitivity
  - bay-partition
  - mutation-testing
related_components:
  - docs/tools/bay_partition_fit.py
  - docs/tools/partition_trade.py
---

# A sensitivity sweep shall scale every coupled need

**Document type: Descriptive.** Written by Claude (Anthropic), 2026-12-06.
It records a U8 finding.

## Problem

Plan U8 (`docs/design-70a-nacelle64-partition.md`) needed a new quantity,
`isolator_group_mm2`. That is the isolators and their parts, a subset of
`logic_parts_mm2`, and it moves with the isolators. The scorer was taught to
move it, but the sweep in `partition_trade.py` still scaled only the two
quantities it knew about, `power_need_mm2` and `logic_parts_mm2`. In the swept
cases the isolator group stayed at its nominal size while its parent quantity
grew. For the one option that moves the group, the sweep therefore under-charged
the receiving bay. ESC B was reported as robust (+5 mm² worst corner). It is
not robust (−26 mm²).

The scorer itself already had the same fault in one place. `isolators_on_power`
moved the barriers but not the isolators they guard.

## Why it was missed

Each tool was correct for the quantities it knew about. A new quantity that
is part of another one creates a coupling, and a coupling has to be added to
every place that uses the parent quantity: the scorer, the sweep and the input
validation. The tests pinned the old behaviour, so they still passed.

The adversarial document review caught it, by asking whether the robustness
claim still held once the group was scaled. Scoring the corner case directly
confirmed the failure.

## Fix

- `scaled_needs()` scales `isolator_group_mm2` by `f_logic`, so it stays a
  subset of the logic parts.
- A test pins the scaling.
- A mutation (`iso-group-not-swept`) proves the test can fail.

## Rule

When you add a quantity that is a subset of, or derived from, an existing one,
grep for every use of the parent and decide each one. Add a test that changes
only the parent and checks the derived quantity, plus a mutation that removes
the coupling. Recompute every published robustness figure afterwards.
