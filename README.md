# Open Source Trustworthy Electronic Speed Control

**Document type: Descriptive**, except the section "Cross-build design
specifications", which is **directive**. Contributions are governed by
[`AGENTS.md`](AGENTS.md); work is tracked in [`WBS.md`](WBS.md), and
[`TODO.md`](TODO.md) lists its open items.

## Common to all builds

* **MCU:** TI **MSPM0G3518-Q1** [44], package RHB (VQFN-32, 5 × 5 mm),
  orderable `M0G3518QRHBRQ1`. Its pin map is verified, and RHB has been the
  standard package since 2026-09-06
  (`docs/solutions/architecture-patterns/bom-creepage-audit-can485-faraday.md`,
  finding 1). It superseded the NXP S32K144 [31] on 2026-08-10 for its AES
  accelerator with GCM and CMAC and its hardware keystore, which lifted the
  S32K144 CSEc's AES-128 ceiling (migration record:
  [`docs/HANDOFF-mcu-swap-s32k144-to-mspm0g3518.md`](docs/HANDOFF-mcu-swap-s32k144-to-mspm0g3518.md)).
* **Message authentication:** the MSPM0G3518-Q1's AES engine (AESADV) and
  Keystore [44] carry the per-frame AES CMAC. No discrete TPM is used; the
  Infineon SLB9672 [2] was dropped.
* **Root of trust:** an Infineon OPTIGA™ Trust M V3 secure element [45] on
  I²C (schematic `U2`) provides device identity (ECDSA over a fab-provisioned
  key and X.509 certificate) and ephemeral session-key agreement (ECDHE). It
  is a secure element, **not** a TPM: it supplies the asymmetric layer the
  MCU's symmetric AES engine lacks. The division of labour, the 5 s
  security-monitor budget and the open findings (including C-08, how a
  runtime session key reaches the Keystore) are in
  [`docs/secure-element-architecture.md`](docs/secure-element-architecture.md).

## Build options

The options below are the axes of [`docs/decision-matrix.xlsx`](docs/decision-matrix.xlsx).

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
* Ingress & environmental protection: splash/spray variants (target IPX4–IPX6, IEC 60529 [56]) are air-cooled through an open aspirated path; sealed/immersion variants (target IPX7–IPX8) use a metal conduction cooling path with no air exchange. These are two distinct mechanical designs, not one IP-rating dial (see `docs/design-waterproofing-and-thermal-management.md`).

## Cross-build design specifications (directive)

Every build shall follow these rules. They were learned on earlier builds;
each links its evidence, which should be read before the rule is applied to
a new build.

### High-current conductors

* Phase and DC runs of about 50 A and up shall be carried in a **soldered
  copper bar over a land, not in a pour alone**. By Saturn PCB Toolkit [70]
  (a third-party tool, not IPC-2152), one 2 oz external conductor needs
  0.855 in (21.71 mm) for 57 A at an 81 °F (45 °C) rise, wider than the 70 A
  power bay. The 70 A build uses a rectangular C110 bar, with 16 AWG bus wire
  as the fallback (`docs/briefs/2026-11-29-bus-wire-attachment.md`).
  Saturn's results are UNVERIFIED — needs primary source (see TODO.md),
  item 19.4.b, until IPC-2152 [46] is read.
* A soldered bar takes its current within about 0.010 in (0.25 mm) of each
  feed point (FET drains, terminals), not along its length. Inspection shall
  check wetting at the feed points first (brief BW-1).
* The land, the paste (a step stencil where volume is short) and the height
  shall be sized against the bay's height cap using the **maximum** dimension
  with tolerance. A nominal-only dimension does not pass (U4,
  `builds/6s/70A/CAN_485_faraday_faceted/README.md` §4).

### Current sensing

* The shunt and INA240 gain shall be checked together against the
  amplifier's linear output range ([22] §7.5) at the full current limit. A
  gain that saturates below the limit blinds the overcurrent check: the 50 A
  build's INA240A4 (200 V/V) with 1 mΩ is linear only to 7.25 A (item
  19.4.f). The 70 A build uses INA240A1 (20 V/V) with 0.5 mΩ, linear to
  145 A.
* The MCU ADC reference shall be VDD, the same rail as the INA240 supply
  (`builds/6s/70A/CAN_485_faraday_faceted/README.md` §1.1).
* Each INA240 shall use the midsupply reference connection, REF1 to GND and
  REF2 to VS ([22] §8.4.3.2 p. 14), not a shared resistor divider read
  single-ended ([22] §8.4.3.4 p. 15; item 19.4.z).

### Footprints

* Each footprint shall use the OEM's published land, cross-checked against an
  independent source. When a datasheet table has merged cells, read the page
  image (`docs/solutions/developer-experience/datasheet-merged-cells-read-the-image.md`).
  Package variants can renumber pins (INA240 PW against D, [22] Table 6-1).
* A KiCad symbol shall declare every pad of its package, so no pin is left
  without a way to be wired (item 19.4.w).

### Security architecture

* Every build shall use the MSPM0G3518-Q1 MCU [44] and the OPTIGA Trust M V3
  secure element [45], and shall inherit the logic side unchanged. Its open
  findings in `docs/secure-element-architecture.md` carry into every build,
  including C-03 (replay freshness), C-06 (the I²C shielded connection) and
  C-08 (session-key path into the Keystore).

### Sourcing

* Only the manufacturer's PDF shall be cited. When the manufacturer's site
  blocks automated access, the DigiKey Product Information API can locate the
  part and its datasheet URL
  (`docs/solutions/developer-experience/datasheets-via-distributor-api.md`).

## Repository layout

* `AGENTS.md` — binding rules for every contributor (directive).
* `WBS.md` — the work breakdown structure, open and closed (directive);
  `TODO.md` is generated from it by `tools/gen_todo.py` and lists open items.
* `REFERENCES.md` — IEEE-format bibliography; every `[n]` tag resolves here.
* `PROJECT_INDEX.md` — index of every active folder and file, with each
  document's type.
* `symbols/` — shared KiCad symbol and footprint library, generated from
  citable pin specs; see `symbols/README.md`.
* `builds/<voltage>/<amperage>/<variant>/` — one folder per build: a
  `README.md`, a `kicad/` project and a `gerbers/` folder. The 70 A builds
  (`builds/6s/70A/`) are current.

  > **Note** — The four 50 A projects and the 10 A project are stored as
  > `*.kicad_pro.wip`, which KiCad CI skips, until their DRC is clean (item
  > 19.4.y). Rename a project back to `.kicad_pro` before editing it in
  > KiCad.

* `firmware/` — host-tested C for the MSPM0G3518-Q1 (current sense and the
  70 A trip); see `firmware/README.md`.
* `docs/` — design documents, plans, briefs, handoffs, learnings
  (`docs/solutions/`), runnable calculations (`docs/tools/`), datasheets and
  the decision matrix (`decision-matrix.xlsx`, exported to
  `decision-matrix.json`).
* `tools/` — repository tooling: `gen_todo.py`, `precommit_doc_wording.py`.

## License

Licensed under the CERN Open Hardware Licence Version 2 — Permissive
(CERN-OHL-P v2) [8]. See `LICENSE`.
