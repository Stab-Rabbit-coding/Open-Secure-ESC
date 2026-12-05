# Design Decision: Motor Speed Sensor — Physical Integration

**Document type: Directive.**

Status: DRAFT (authoring complete)
Applies to: All build variants (Brushed + Brushless)
Governing rules: AGENTS.md §1–§3 — verify every technical claim that requires a primary source and add it to REFERENCES.md; apply `UNVERIFIED — needs primary source (see TODO.md)` where the repo lacks the primary source.

Summary

- Requirement: every ESC variant shall provide a motor-speed input interface (Hall / optical encoder / analog tachometer) as a first-class item in BOM and schematic. This doc defines electrical integration, connector choices, front-end protection, PCB routing and layout notes, failure modes, and test points.

Rationale

- Closed-loop speed control and safe transitions between sensorless and sensor-based operation require an explicit per-vehicle sensor input. For high-safety systems, hardware-level detection and robust wiring reduce failure modes and improve testability.

Interfaces supported (prioritized)

1. Hall-effect (digital)

   - Typical use: 3-wire Hall (Vcc / GND / open-collector pulse) or single digital pulse per revolution.
   - MCU side: digital input with interrupt; optional Schmitt/differential input if using differential buffer.
   - Electrical front-end:

     - Series resistor (e.g., 1–10 kΩ) + pull-up to 3.3 V on MCU side (value: `UNVERIFIED — needs primary source (see TODO.md)`; choose per sensor datasheet).
     - Optional small RC to filter EMI on signal (time constant chosen to preserve maximum RPM edge frequency).
     - ESD protection (TVS diode to 3.3 V/GND) and clamping diodes where appropriate.

   - Connector: 3-pin keyed JST shrouded (VCC, GND, SIG) on board; add testpoint for SIG.

2. Quadrature encoder (optical / magnetic)

   - Typical use: two channels A/B ±index; TTL-level or RS-422-style differential outputs for long cable runs (the RS-422 electrical levels are `UNVERIFIED — needs primary source (see TODO.md)`; no copy of the standard is held).
   - MCU side: hardware quadrature timer input(s) where available; else ISR-based decode with minimal jitter.
   - Electrical front-end:

     - If sensor outputs are differential (RS422), provide small differential receiver (e.g., comparator/line receiver) or use MCU differential-capable inputs.
     - Level-shift circuit when 5 V encoder used (use resistor divider or proper level-shifter IC).
     - EMI filtering and twisted-pair wiring required; common-mode choke optional for long runs.
     - ESD protection and TVS diodes on each channel.

   - Connector: 4–6 pin (A, B, Index, Vcc, Gnd, Shield optional); keyed header recommended.

3. Analog tachometer (voltage proportional to speed)

   - Typical use: legacy analog tach outputs (0–Vpeak).
   - MCU side: routed to an ADC channel, preceded by anti-alias low-pass filter and input protection circuit.
   - Electrical front-end:

     - Input attenuation / offset circuit if signal is bipolar (use op-amp level shift).
     - Anti-alias filter (order and cutoff set to twice expected rotation fundamental; exact values `UNVERIFIED — needs primary source (see TODO.md)` until specified).
     - Over-voltage protection clamp and TVS.
     - Sample and hold / averaging in firmware; calibration routine required.

   - Connector: 2–3 pin (SIG, GND, Shield optional).

4. SPI/SSI absolute magnetic encoder (remote)

   - Typical use: off-board absolute angle sensor, for example the Broadcom AEAT-8800-Q24 [64] on the 10 A brushed build.
   - MCU side: SPI peripheral with chip select; place series damping resistors (33 Ω on the 10 A build) at the MCU on each SPI line.
   - Connector: shielded cable with keyed connector; provide a testpoint on each SPI line.

Connector & mechanical

- Use keyed, shrouded connectors with clear polarity (e.g., JST SH series or Molex MicroLock) sized to mechanical/ambient needs.
- Include shield lug on connector and tie to chassis ground only at a single point as per grounding policy (add to layout checklist per EMI tier).
- Provide a testpoint per sensor signal for bench verification.

Pin assignment & MCU resources

- Reserve:

  - At least 2 GPIO/interrupt-capable pins for Hall/encoder (more for quadrature index).
  - 1 ADC channel for analog tach plus an op-amp if signal conditioning required.
  - Optional spare timer/quadrature hardware channel depending on MCU peripheral count.

- Assign sensor pins from `symbols/specs/MSPM0G3518_Q1_PM.json` (package PM) or the RHB spec; both pin maps are VERIFIED against the MSPM0G3518-Q1 datasheet [44].

Protection & EMI

- All sensor inputs receive:

  - Series resistor
  - ESD/TVS clamp sized for automotive/industrial environment (choose per EMI/ESD targets; `UNVERIFIED — needs primary source (see TODO.md)` until selected).
  - Common-mode filtering for long runs (differential receiver or choke).
  - Input low-pass filtering where analog sampling is used.

- Layout:

  - Route sensor lines away from high-current power traces and MOSFET switching nodes.
  - Place op-amps and ADC decoupling close to MCU ADC pins.
  - For quadrature/differential signals use controlled-impedance, matched-length pairs where speeds/edge timing require it.

Failure modes & safety

- Detect open, short-to-rail, and stalled sensor conditions in firmware:

  - Hall/encoder: loss of pulses → enter safe fallback (sensorless or reduced-power mode) or to predefined safe-state per safety policy (`WBS.md` 12.3.a). The system integrator shall define this behavior.
  - Analog tach: out-of-range voltage → fault.

- Watchdog and cross-check: compare RPM reported by sensor with motor-modelled RPM (if sensorless estimator exists); on mismatch exceed threshold → fault.
- Record every failure-handling policy and link it to the AGENTS.md §5 checklist before merging.

Testing

- Provide bench test vectors:

  - Pulse-rate verification (Hall)
  - Quadrature phase correctness (A leads B vs B leads A)
  - ADC scale/offset calibration (analog)

- Include HIL tests for noise immunity and EMI injection tests.

References & verification

- Trace sensor front-end component choices and filter corner values to component datasheets and EMI standards (add entries to `REFERENCES.md` with IEEE format). Mark values `UNVERIFIED — needs primary source (see TODO.md)` until primary-source citations are added.

Authored-by: repo maintainers; see AGENTS.md for contributor rules.
