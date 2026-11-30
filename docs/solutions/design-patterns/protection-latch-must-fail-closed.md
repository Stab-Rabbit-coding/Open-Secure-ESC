---
title: A protection latch must fail closed on every path, not only the first trip
date: 2026-11-30
category: design-patterns
module: firmware
problem_type: design_pattern
component: development_workflow
severity: high
applies_when:
  - "Writing a firmware overcurrent, overvoltage or fault trip that disables a power stage"
  - "A fault input is wired to an edge-triggered interrupt"
  - "A calibration routine averages samples before accepting them"
  - "Host tests for a safety latch pass on the first try"
tags:
  - firmware
  - fail-safe
  - trip-latch
  - nfault
  - calibration
  - mutation-testing
---

## Context

Sprint U7 wrote `firmware/isense/`, the 70 A ESC overcurrent trip. The first
version passed 234 host checks, including both plan scenarios (the 70 A count
trips, 69 A does not; offsets are applied per phase and persisted). The U7 code
review's adversarial and correctness passes then reproduced four ways it failed
open. Every happy-path test still passed:

1. **Disable only on the first trip.** `latch()` called `driver_disable` only on
   the NONE-to-tripped transition. If the platform re-enabled the driver while
   the latch was still set, a later overcurrent latched again and disabled
   nothing.
2. **Missing hook accepted.** Init accepted a NULL HAL or a NULL
   `driver_disable`, and reported the instance usable. Every trip then
   disabled nothing.
3. **Edge-only fault input.** DRV8353S nFAULT was latched only from a
   falling-edge handler. A fault already present at power-up, or still held
   when the latch was cleared, was never seen.
4. **Mean-only calibration.** Calibration checked only the mean of its
   samples. A broken sense path reading rail to rail (`{63, 4033, 63, 4033}`)
   averages to mid-scale and was accepted as a zero-current offset.

## Guidance

- **Disable on every trip event**, not on the transition. Make the hook
  idempotent (a pin write), and call it each time `latch()` runs
  (`firmware/isense/esc_isense.c:197`).
- **Refuse to run without the disable path, and fail closed.** Init returns
  an error for a missing hook (`esc_isense.c:163`). Before validating
  anything, it pre-latches a trip (`esc_isense.c:161`), so an instance whose
  init failed trips on every sample.
- **Level-check edge-triggered fault pins.** Read the pin level after init
  and before any clear or re-enable. Pass that level into the clear call; a
  held fault keeps the latch and disables again (`esc_isense.c:249`).
- **Validate each sample, not only the aggregate** (`esc_isense.c:270`).
- **Plant one regression per guard and confirm a test fails.** In U7 one of
  six planted regressions (removing the init pre-latch) survived: another
  guard masked it. It was caught only after a test asserted the latch state
  directly after a failed init (`firmware/isense/test_esc_isense.c:285`).

## Why This Matters

A trip that disables the driver once and then trusts the caller converts any
platform bug in the re-enable path into an undetected overcurrent. On this
ESC that means destroyed FETs in flight. Every one of these defects is
invisible to scenario tests, because a scenario test trips once from a clean
state with a fully wired HAL.

## When to Apply

- Any latch whose output removes power or drive, in any firmware or driver.
- Any review of such a latch: ask what happens on the second trip, with a
  missing hook, with the fault already present, and with a sample set whose
  average is plausible but whose members are not.

## Examples

Before (`firmware/isense/esc_isense.c`, commit message "U7: firmware 70 A
current limit", first version):

```c
if (before == ESC_TRIP_NONE && s->trip != ESC_TRIP_NONE && s->hal != NULL &&
    s->hal->driver_disable != NULL) {
    s->hal->driver_disable(s->hal->ctx);
}
```

After:

```c
s->trip = (uint8_t)(s->trip | bits);
if (s->hal != NULL && s->hal->driver_disable != NULL) {
    s->hal->driver_disable(s->hal->ctx);
}
```

Tests that pin the behaviour: a second trip raises the disable count
(`test_esc_isense.c:107`); clearing with nFAULT still asserted returns
`ESC_ISENSE_E_FAULT_HELD` (`test_esc_isense.c:245`); rail-to-rail calibration
samples are rejected (`test_esc_isense.c:296`).

## Related

- `docs/solutions/test-failures/mutation-check-reads-stale-bytecode.md` — a
  planted mutation must actually reach the code under test.
- `firmware/README.md` §1 — the platform rules that follow from this pattern.
