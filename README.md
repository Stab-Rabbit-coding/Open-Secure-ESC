# Open Source Trustworthy Electronic Speed Control

All builds:

MCU: **TI MSPM0G3518-Q1**, package RHB (VQFN-32, 5x5mm), orderable `M0G3518QRHBRQ1` [44] — pin map VERIFIED, standard package for all builds as of 2026-09-06 (`docs/solutions/architecture-patterns/bom-creepage-audit-can485-faraday.md` finding #1; supersedes the PM/LQFP-64 package, same die, ~4x smaller footprint). Supersedes the NXP S32K144 [31] as of 2026-08-10 (`TODO.md` §13.1; migration record in [`docs/HANDOFF-mcu-swap-s32k144-to-mspm0g3518.md`](docs/HANDOFF-mcu-swap-s32k144-to-mspm0g3518.md)), for its AES-128/256 accelerator with GCM/CMAC and hardware keystore, which lifted the AES-128 ceiling the S32K144's SHE-compliant CSEc imposed.

> **The two lines below still describe the S32K144 and its CSEc, which is no longer the MCU in any build.** They are left in place because the swap's *security* consequences are unfinished work, not a documentation lag — `docs/secure-element-architecture.md` has not yet been revisited (`TODO.md` §13.1.e), so rewriting the summary here would assert a conclusion nobody has reached. Treat every CSEc statement below as describing a superseded design until §13.1.e closes. The OPTIGA Trust M's role is unaffected: the MSPM0's AES engine is still symmetric, so the asymmetric layer is still required.

Message authentication: on-chip CSEc (Cryptographic Services Engine, SHE-compliant) security module built into the S32K144 [31] — no discrete TPM (the previously used Infineon SLB9672 [2] has been dropped from this design)
Root of trust: Infineon OPTIGA™ Trust M V3 secure element [45] over I²C (schematic `U2`) — device identity (ECDSA over a fab-provisioned key + X.509 certificate) and ephemeral session-key agreement (ECDHE). This is a secure element, **not** a TPM: it supplies the asymmetric layer CSEc structurally lacks, while CSEc keeps the per-frame AES-128 CMAC hot path. The split, and the 5 s security-monitor budget that forces it, are documented in [`docs/secure-element-architecture.md`](docs/secure-element-architecture.md)

Build Options:

* Motor speed sensor: ADC/DIO/SPI shaft sensor input (Hall / encoder / analog tach / magnetic absolute SSI-SPI, e.g. AEAT-8800-Q24 [64])
* Motor type: Brushed (Tier-1 integrated H-bridge DRV8874-Q1 [63]) / Brushless
* Holding brake: None (default) / Low-side solenoid driver, spring-applied (de-energised = engaged; TPL7407L [66]) — see `docs/decision-matrix.xlsx` "Holding Brake"
* Voltage: 2S, 4S, 6S, 8S, 12S
* Amperage: 10A, 20A, 30A, 40A, 50A, 80A, 120A
* Protocol: PWM, SBus, DBus, UART, TTL, SPI, RS-232 [3], RS-485 [4], CAN2.0 [5], CAN-FD [6], MIL-STD-1553B [7]
* Control: Open, Closed-Diff, Closed-PID
* EMI Hardening: None, Isolation, Grounding, Faraday
* Wire Egress: Opposite-end (default), Same-end opposite faces (both conductor groups leave one board end, phases on F.Cu and pack on B.Cu, shielded by the inner GND planes)
* Form Factor: Flat (default), Faceted rigid-flex (for mounting inside a curved host; strip width and sagitta derive from the host bore radius — see `docs/tools/strip_width.py`)
* Ingress & environmental protection: Splash/spray variants (target IPX4–IPX6, IEC 60529 [56]) air-cooled via an open aspirated path; Sealed/immersion variants (target IPX7–IPX8, up to NEMA 6P equivalent) shall use a metal conduction cooling path with no air exchange — these are two distinct mechanical designs, not one IP-rating dial (see `docs/design-waterproofing-and-thermal-management.md`).

## Cross-build design specifications

Rules every build follows, learned the hard way on earlier builds. Each line
links its evidence; read the source before applying it to a new build.

### High-current conductors

* Carry phase and DC runs of about 50 A and up in a **soldered copper bar
  over a land, not in a pour alone**. By Saturn PCB Toolkit [70] (a
  third-party tool, not IPC-2152), one 2 oz external conductor needs
  0.855 in (21.71 mm) for 57 A at an 81 °F (45 °C) rise, wider than the 70 A
  power bay. The 70 A build uses a rectangular C110 bar, with 16 AWG bus wire
  as the fallback (`docs/briefs/2026-11-29-bus-wire-attachment.md`). Saturn's
  results are UNVERIFIED — needs primary source (see TODO.md) (TODO 19.4.b) until IPC-2152 [46] is read.
* A soldered bar takes its current within about 0.010 in (0.25 mm) of each
  feed point (FET drains, terminals), not along its length. **Inspect wetting
  at the feed points first** (brief BW-1).
* Size the land, the paste (a step stencil where volume is short) and the
  height against the bay's height cap using the **maximum** dimension with
  tolerance. A nominal-only dimension does not pass (U4,
  `builds/6s/70A/CAN_485_faraday_faceted/README.md` §4).

### Current sensing

* Check the shunt and INA240 gain together against the amplifier's linear
  output range ([22] §7.5) at the full current limit. A gain that saturates
  below the limit blinds the overcurrent check: the 50 A build's
  INA240A4 (200 V/V) with 1 mΩ is linear only to 7.25 A (TODO 19.4.f). The
  70 A build uses INA240A1 (20 V/V) with 0.5 mΩ, linear to 145 A, and the ADC
  reference shall be VDD (`builds/6s/70A/CAN_485_faraday_faceted/README.md`
  §1.1).

### Footprints

* Use the OEM's published land and cross-check it against an independent
  source. When a datasheet table has merged cells, read the page image
  (`docs/solutions/developer-experience/datasheet-merged-cells-read-the-image.md`).
  Package variants can renumber pins (INA240 PW against D, [22] Table 6-1).

### Security architecture (all builds)

* MSPM0G3518-Q1 MCU [44] plus an Infineon OPTIGA Trust M V3 secure element
  [45]. The design, its division of labour and the open findings are in
  `docs/secure-element-architecture.md`. Every new build inherits this logic
  side unchanged; its open findings carry into every build. These include
  C-03 (replay freshness) and C-06 (the I²C shielded connection).

### Sourcing

* When a manufacturer's site blocks automated access, the DigiKey Product
  Information API can locate the part and its datasheet URL. **Cite only the
  manufacturer's PDF**
  (`docs/solutions/developer-experience/datasheets-via-distributor-api.md`).

## Repository layout

* `symbols/` — shared KiCad symbol library (one `.kicad_sym` per component),
  generated from citable pin specs; see `symbols/README.md`.
* `builds/<voltage>/<amperage>/<variant>/` — per-build instantiation of the
  axis options above: a descriptive `README.md` (BOM drawn from
  `docs/decision-matrix.xlsx`, with citations), a `kicad/` subfolder
  (schematic + shared-library wiring), and a `gerbers/` subfolder
  (fabrication output once a layout exists). Example:
  `builds/6s/50A/CAN_485_faraday/`.
* `docs/decision-matrix.xlsx` — per-axis BOM/workflow decision matrix that
  every build folder is generated from.
* `PROJECT_INDEX.md` — index of every active folder and file, with the
  conventions worth knowing before editing.

## License

Licensed under the CERN Open Hardware Licence Version 2 — Permissive
(CERN-OHL-P v2) [8]. See `LICENSE`.

## Governance

Contributions (human or AI) are governed by `AGENTS.md`. All citations
above are indexed in `REFERENCES.md`. Work is tracked in `TODO.md`.
