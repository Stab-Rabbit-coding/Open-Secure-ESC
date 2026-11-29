# Build: 6S / 70A / CAN-FD + RS-485 / Faraday / Same-end egress / Faceted (ESC A)

Governed by [`AGENTS.md`](../../../../AGENTS.md). Plan:
[`docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md`](../../../../docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md)
(U3). Index: `TODO.md` §19.4. Tier notes: [`../README.md`](../README.md).

**Parent build (plan KTD5):**
[`../../50A/CAN_485_faraday_sameend_faceted/`](../../50A/CAN_485_faraday_sameend_faceted/).
This build changes the power stage only.

**ESC A, the forward motor.** All leads exit forward.

**Status: power-stage values only (U3).** No schematic, no placement, no
copper. AI-generated (Claude, Anthropic), 2026-11-28. Not human-reviewed.

> **Note** — Do not place or route this board before Gate E: issue 23's G1
> envelope is invalid ([`../README.md`](../README.md)).

## Requested build parameters

| Axis | Selection | Same as parent? |
| --- | --- | --- |
| Voltage / Amperage | 6S / **70A** | **NO — this build** |
| Protocol | CAN-FD **and** RS-485 | yes |
| EMI Hardening | Faraday | yes |
| Wire Egress | Same-end (all leads forward) | yes |
| Form Factor | Faceted, two bays (Serenity-UAV `esc70_design.json`) | yes |

## 1. Power stage

ESC A uses the same power stage as ESC B. The values, sources, loss tables
and callouts are kept in one place, in
[`../CAN_485_faraday_faceted/README.md`](../CAN_485_faraday_faceted/README.md)
§1–§2, so the two boards cannot drift apart. The summary and callouts below
repeat that README for convenience; where they differ, ESC B's README
governs.

| Item | Value |
| --- | --- |
| FETs | TPHR8504PL [49], 2 per position (12) |
| Shunt | WSLP2512, 0.5 mΩ [23], one per phase |
| Current sense | INA240A1, 20 V/V [22]; linear to 145.0 A |
| Gate driver | DRV8353S [21]; 450 mA / 900 mA IDRIVE, 100 ns dead time |
| Loss (six-step, 24 kHz) | 10.60 W at 44 A; 18.39 W at 60 A; 24.35 W at 70 A |

> **WARNING** — Do not fit INA240A2, A3 or A4 with the 0.5 mΩ shunt. Their
> output leaves the linear range below 70 A, so the firmware cannot detect an
> overcurrent. The FETs may then be destroyed in flight, with loss of thrust.

<!-- separate callouts -->

> **CAUTION** — At 70 A, the 0.5 mΩ shunt exceeds its derated rating if its
> terminals run above about 191 °F (88 °C). U11 shall report the shunt
> terminal temperature at 70 A and at 60 A for 10 s.

## 2. What differs from ESC B

Only the phase-terminal position. ESC A's phase leads exit forward, beside the
pack leads, so its phase pours run toward the forward end instead of aft.

- The pour length, and so its loss, follows from that run. The ESC B README uses
  the 50 A pour for both boards: 0.295 in (7.50 mm) wide in §1.3 and 0.866 in
  (22 mm) long in §1.5. U10 replaces it with each board's measured run.
- The gap-fill rule applies here too: each phase terminal shall sit on the
  same layer as its pour, or the 8.92 W gap-fill loss returns.
- Same-end egress puts the phase and pack terminals on one end. U9 checks the
  harness loop and creepage between them.
