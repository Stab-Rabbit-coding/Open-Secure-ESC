# Design Decision: Brushed ESC Variant — Physical and Firmware Integration

**Document type: Mixed** — status, summary and rationale are descriptive; the
power-stage, firmware, safety, acceptance and verification sections are directive.

Status: DRAFT (authoring complete) — **first instance built 2026-09-17:** `builds/6s/10A/BRUSHED_CAN_485_isolation/` (Tier-1 integrated H-bridge DRV8874-Q1 [63]; schematic and BOM readiness, `WBS.md` §18). The README of that build resolves the fail-safe question below for itself (brake engaged, motor coasting; `WBS.md` 12.3.a.i) and carries the brushed firmware requirements.
Applies to: Brushed-ESC build variants (new branch of builds)
Governing rules: AGENTS.md §1–§3 — verify all part claims against primary datasheets; mark `UNVERIFIED — needs primary source (see TODO.md)` when a datasheet is not available.

## Summary (descriptive)

- This record describes how the brushed-ESC variant differs from brushless designs at the schematic, BOM, PCB and firmware levels, and documents safety and protection specifics.

## Why brushed motors are supported (descriptive)

- Brushed motors remain common in industrial and hobbyist use; a dedicated H-bridge variant increases product applicability. The brushed variant simplifies commutation logic but needs careful H-bridge and protection design.

## Electrical architecture (directive)

- Replace the 3-phase inverter drive and gate-driver stage with a single H-bridge (half-bridge pair) sized for the target amperage tier.
- Provide current sensing, dead-time control (Tier 2/3 discrete bridges), and flyback or clamping protection suited to inductive loads and regenerative events.
- Map a direction control signal and one PWM channel in firmware.

## Power-stage components and protection (directive)

- Size H-bridge MOSFETs or integrated H-bridge ICs per amperage tier. Tier 1 (2S–6S, 10–20 A) is the TI DRV8874-Q1 [63] (datasheet local, VERIFIED). Tier-2/3 discrete-FET candidates remain `UNVERIFIED — needs primary source (see TODO.md)` until their datasheets are added (see `docs/OpenSecureESC-Brushed-Specifications.md` §1).
- Handle regenerative currents with a freewheeling/flyback diode or synchronous conduction strategy. Provide a regenerative path to the bus or a clamp/regulator, and report the condition to firmware.
- Fit RC snubbers and TVS devices for transients, and precharge or soft-start for large motor inductances.
- Use a shunt plus amplifier, or an integrated current-sense output, for overcurrent detection and closed-loop current limit.

## Schematic and PCB layout notes (directive)

- Place the H-bridge close to the power connectors with copper pour for heat dissipation.
- Provide footprints for thermal vias, a heat pad and heatsink.
- Separate sensitive analog/logic routing (speed sensor, ADC, encoder lines) physically from switching nodes and gate traces, and shield it.
- Keep component footprints and mechanical constraints in `builds/<voltage>/<amperage>/BRUSHED_<variant>/kicad/`.

## Firmware implications (directive)

- Add a brushed control code path:

  - PWM and direction mapping
  - Closed-loop speed control via the speed sensor (see `design-speed-sensor-integration.md`)
  - Current limiting and regenerative handling
  - Dead-time configuration and safe MOSFET gate-timing defaults (Tier 2/3 only; the Tier-1 DRV8874-Q1 integrates its own bridge protection, see [63])

- Define test vectors and unit tests for:

  - Direction-change safety (motor spins down or makes a safe transition)
  - Short-circuit and overcurrent cutoff behavior
  - Regeneration absorption and limiting

## Safety and failure modes (directive)

> **WARNING:** H-bridge cross-conduction (shoot-through) can start a fire from
> the resulting overcurrent. Cross-conduction detection shall hard-disable PWM
> immediately on assertion.

The same hazard also endangers equipment:

> **CAUTION:** Cross-conduction drives simultaneous high-side and low-side
> conduction, which can destroy the power MOSFETs within microseconds. Do not
> rely on current-sense overthreshold handling alone to catch this case.

- Define the safe state on faults. The 10 A build resolves this as fail-safe (brake engaged, motor coasting; `WBS.md` 12.3.a.i). Tier 2/3 remain open (`WBS.md` 12.3).
- On cross-conduction detection, hard-disable PWM and assert a fault.
- On current-sense overthreshold, limit duty cycle, then trip if the condition persists.

## Acceptance checklist before layout/fab (directive)

- Pass H-bridge ERC.
- Integrate and validate current sensing in the schematic.
- Validate dead time in simulation or tooling (Tier 2/3 discrete bridges).
- Complete a thermal analysis for the MOSFETs and heatsinking.
- Provide a firmware test harness for the brushed flow.
- Confirm each H-bridge BOM line has a `REFERENCES.md` entry (IEEE format).

## Testing and verification (directive)

- Bench test: H-bridge switching, measured dead time and shoot-through current, regeneration absorption, thermal soak.
- HIL test: closed-loop speed under disturbance and sensor-failure scenarios.

## References and verification (directive)

- All H-bridge device claims and power-handling assertions shall carry primary datasheet citations in `REFERENCES.md` before merging. Annotate any unverified design value `UNVERIFIED — needs primary source (see TODO.md)`.

Authored-by: repo maintainers; see AGENTS.md for contributor rules.
