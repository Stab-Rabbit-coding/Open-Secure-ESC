---
date: 2026-11-28
problem_type: logic_error
category: logic-errors
module: tools
component: tooling
severity: high
symptoms:
  - "A bay list with a negative panel width_mm scored fits: True"
  - "A negative run_mm turned the lateral barrier cost into a credit"
  - "Two bays sharing one id hid a 100 mm2 power bay behind a 5000 mm2 logic bay"
  - "A keep-out band given as [10, 0] or with face TOP removed nothing, silently"
root_cause: missing_validation
resolution_type: code_fix
applies_when:
  - "Writing or changing an area, clearance or fit calculator in docs/tools/"
  - "A calculator charges costs as width x length and subtracts them from an available area"
  - "Writing a mutation check to prove a test suite can fail"
tags:
  - fit-scorer
  - validation
  - silent-pass
  - mutation-testing
  - bay-partition
related_components:
  - docs/tools/bay_partition_fit.py
  - docs/tools/test_bay_partition_fit.py
---

# A fit scorer must reject non-positive geometry

## Problem

The first version of `docs/tools/bay_partition_fit.py` (plan U2) checked that
each geometry field was present, not that it made sense. Every cost it charges
is a product of widths and lengths, and it subtracts those costs from the
available area. So a bad value did not raise an error. It changed the sign of
a cost and produced a confident false "fits".

## Symptoms

Each input below scored `fits: True`. All were found by the adversarial review
lens and confirmed by probe runs on 2026-11-28.

- A logic panel with `width_mm: -34` gave a negative barrier need.
- `width_mm: 0` with `axial_shared` charged no barrier at all.
- `run_mm: -50` under `lateral` turned the edge-strip cost into a credit.
- Two bays with the same `id` collapsed into one dictionary entry, which hid
  the smaller bay.
- A keep-out band with `a > b`, a reversed `z_mm`, or `face: "TOP"` matched
  nothing and was dropped. The panel scored its full area.

## What Didn't Work

The 12 tests written first all passed. None of them fed a degenerate input,
because each was written to pin a correct answer, not to break the scorer.

The first mutation check also "passed" without testing anything. It built its
patterns with shell escaping, so no pattern matched the source, no mutation was
applied, and the unmutated code passed its own tests. That is the same
silent-pass trap as
`docs/solutions/developer-experience/doc-wording-check-reads-staged-files-only.md`.

## Solution

1. **Validate every geometric input before scoring.** One helper,
   `_positive()` (`docs/tools/bay_partition_fit.py:119`), refuses anything
   that is not a number > 0. It is applied to widths, lengths, runs, areas,
   height caps, every profile segment, and every needs value. The helper
   rejects booleans explicitly, because `True` is an `int` in Python.
2. **Refuse rather than drop malformed structure.**
   - Bay ids must be unique (`:245`).
   - Keep-out bands must have a valid face, `0 <= a < b` (`:167`), and
     `0 <= z0 < z1 <= length_mm`.
   - A panel gives either `area_per_face_mm2` or `length_mm`, never both.
   - A profile may not be wider than `width_mm`.
3. **Make each mutation prove it applied.** Use a literal string replace, and
   assert that the original text occurs exactly once before writing the mutant
   (`assert t.count(old) == 1`). A mutation that matches nothing is then an
   error, not a pass.

After the fix the suite grew from 12 to 43 tests. All nine mutations turn
tests red: barrier strip, loop, band clipping, taper, lateral strip count,
shared barrier count, width floor, rounding, and the ESC B pack rule.

## Why This Works

A fit scorer's output is a sign: margin ≥ 0 means "fits". A cost built from a
negative dimension flips that sign without any error. Refusing non-positive
inputs at load time keeps every cost ≥ 0, so a bad input can only make the
result fail loudly, never pass quietly.

The mutation guard makes the same point about the test suite. A check that
cannot fail proves nothing.

## Prevention

- For any new calculator in `docs/tools/`, add one negative-input refusal
  test per geometric field before trusting a green suite.
- When a calculator subtracts costs, ask of each input: if this were 0 or
  negative, would the result fail loudly or pass quietly?
- Run a mutation check on a calculator before using it for an owner decision,
  and make every mutation assert that it applied.

## Related Issues

- `docs/solutions/architecture-patterns/measurement-harness-must-be-audited.md`
  covers the same family of failure: a placement scorer that reported clean
  results it had not measured.
- Open-Secure-ESC issue #23, the bay envelope this scorer serves.
