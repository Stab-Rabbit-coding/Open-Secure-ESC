# WBS.md — Work Breakdown Structure

**Document type: Directive.** This is the source of truth for all project
work, open and closed. Governed by `AGENTS.md`. [`TODO.md`](TODO.md) is
generated from it (open work only) by `tools/gen_todo.py`; never edit
`TODO.md` by hand.

Status: `[ ]` open, `[~]` in progress, `[!]` blocked, `[x]` done. `Cn` means
a `REFERENCES.md` tag is needed or used. Keep entries terse; detail belongs
in design docs. Never renumber an item: other documents cite these IDs.

## 1. Governance & Docs

- [x] 1.1 AGENTS.md — contributor/agent rules
- [x] 1.2 REFERENCES.md — IEEE bibliography scaffold
- [x] 1.3 WBS.md — this WBS; `TODO.md` is generated from it by `tools/gen_todo.py`
- [x] 1.4 Verify [1] MSPM0G3507 datasheet doc ID/rev/page (local copy
      verified 2026-08-02; live ti.com fetch blocked: 403). **[1] superseded
      2026-08-03 — project MCU changed, see 13.**
- [x] 1.5 Verify [2] SLB9672 datasheet page refs for compliance claims — DROPPED
      (external TPM removed; see 4.1).
- [x] 1.13 **ti.com/lit datasheet access restored** (2026-09-17): the HTTP 403
      block recorded against [1] (1.4) no longer applies — [62], [63], [65]
      and [66] were fetched live from `https://www.ti.com/lit/ds/symlink/…`
      and verified locally. Entries that still say "live fetch blocked" are
      historical notes, not current state.
- [x] 1.11 Verify [31] NXP S32K1xx Data Sheet claims used historically (local
      copy VERIFIED); S32K144 removed as project MCU (see 13). Keep artifacts
      for audit/history; do not reuse the S32K144 symbol as an active part.
  **Closed (doc audit 2026-11-30):** [31] verified locally; S32K144 retired (13). Artifacts are kept for audit only; no work remains.
- [x] 1.12 `docs/security-mcu-comparison.md` — updated to reflect MCU swap and
      Trust M justification; ensure any claim referencing MCU crypto or SHE
      is traced to an authoritative source (Cn).
      **Closed 2026-08-22** (see `TODO.md` 13.1.h): a superseded-status
      banner now points the document at the actual decision
      (MSPM0G3518-Q1, [44]) and at `docs/secure-element-architecture.md`
      for current architecture; the S32K144-vs-alternatives body is kept as
      historical record, its claims already cited to [31]/[2]/[33]/[35]–[43].

- [ ] 1.14 Decision matrix follow-ups from the doc audit 2026-11-30 (edit `docs/decision-matrix.xlsx`, then re-export with `docs/tools/decision_matrix_to_json.py`):
  - [ ] 1.14.a Recalculate and save the workbook so formula cells carry cached values; the JSON now exports them blank. Store tier values as numbers, not text.
  - [ ] 1.14.b Protocol, Control and Shaft Sensor rows cite the superseded MSPM0G3507 [1] (including "2×OPA", absent from [44] p. 1). Re-cite against [44] (and [39] for peripheral detail) after reading the pages.
  - [ ] 1.14.c Align `README.md` build options and the workbook: "Faceted separate boards" (Form Factor), sensorless/resolver and analog tach (Shaft Sensor), the Ingress axis (no sheet), and 70 A (no row).
- [ ] 1.15 REFERENCES.md follow-ups from the doc audit 2026-11-30:
  - [ ] 1.15.a Move the non-reference narrative (IPC secondary-source analysis, 50 A fab-capability checklist, network-methodology notes) to `docs/solutions/` or the build README, keeping pointers.
  - [ ] 1.15.b Add the missing "Date accessed" and "Cited in" fields to [46]–[55] and URLs to [50]–[52] (mark unfetched URLs as not verified).
  - [ ] 1.15.c Correct "Cited in" for [28], [32], [34], [68], which no repo file cites; mark [S-E] as not a retrievable source.
  - [~] 1.15.d Read [39] (SLAU846E, local) for the items it can close: debug/BSL lock (12.5.ag), ADC transfer function and TIMA fault routing (19.4.h).
    **2026-12-05:** the ADC transfer function, TIMA fault routing and polarity, PA7 reset state (19.4.h) and the `AESADV` questions (13.1.i) are done. Still open: the debug/BSL lock (12.5.ag), which needs the [39] NONMAIN and debug chapters.
- [ ] 1.16 WBS.md wording (doc audit 2026-11-30): replace mandatory "must" with "shall" in directive text (about 42 uses, outside quoted datasheet text), and resolve the duplicated ID 12.5.ac-orig (owner ruling; do not renumber).

## 2. Requirements

- [ ] 2.1 Functional requirements spec (per voltage/amperage/protocol/control/EMI variant)
- [ ] 2.2 Safety requirements (motor runaway, overcurrent, thermal, MSPM0 AESADV/Keystore and secure-element message-authentication trust boundary)
- [ ] 2.3 Regulatory/EMC targets per market (cite standard, Cn)
- [ ] 2.4 Requirements traceability matrix → REFERENCES.md tags
- [ ] 2.5 Motor speed-sensor requirement (ALL variants): define required accuracy, latency, interfaces and failure modes; enumerate supported sensor types (Hall/low-voltage digital, optical encoder/quadrature, analog tachometer → ADC). Trace to authoritative references where applicable (Cn). See `docs/design-speed-sensor-integration.md`.
- [x] 2.6 Environmental & ingress protection requirements: Form Factor × Ingress resolved as a joint axis (two variants: splash/spray air-cooled IPX4–6, sealed/immersion IPX7–8), with the cited standards, layered-boundary design, and thermal/waterproofing interaction fully authored in `docs/design-waterproofing-and-thermal-management.md`. Remaining sub-items tracked below (Cn where marked).
  - [ ] 2.6.a Select an IPC-CC-830C [57]-qualified conformal coating for the faceted board with its Flexibility (§3.5.5) and Thermal Shock (§3.7.2) data obtained from a vendor datasheet, not assumed from coating type alone (Cn).
  - [ ] 2.6.b Select a wire-egress connector/gland series with a manufacturer-stated IP rating at the mated condition; hold its datasheet locally (Cn).
  - [ ] 2.6.c Size the pressure-equalization vent (ePTFE membrane, e.g. [58]) against bay free volume and design altitude/thermal excursion — no sizing method is catalogued yet (Cn).
  - [ ] 2.6.d Verify whether IEC 60529 Amendments 1/2 changed the IPX4/6/7/8 clause numbers or definitions relative to the 2001 text held locally as [56] (Cn).
  - [ ] 2.6.e Decide, for the sealed/immersion variant, whether service access (compression gasket) or potting is required — a requirements decision, currently open.

## 3. Hardware — MCU Subsystem

- [x] 3.1 S32K144 schematic (historical) — kept for record; S32K144 removed as active MCU.
  **Closed (doc audit 2026-11-30):** historical record only; S32K144 retired by 13.1.
- [x] 3.2 Programming/debug interface — update mapping to new MCU (see 13).
  **Closed (doc audit 2026-11-30):** SWD on J1 (12.5.ah), mapped to the MSPM0 RHB pins (12.5.bg).
- [x] 3.3 Peripheral pin mapping vs. protocol variant matrix — update and verify for MSPM0G3518-Q1 (Cn).
  **Closed (doc audit 2026-11-30):** RHB pin map VERIFIED against [44] (`symbols/specs/MSPM0G3518_Q1_RHB.json`; 12.5.bg, 19.4.w).
- [~] 3.4 Motor speed-sensor pin/interface mapping: allocate pins + ADC channels/OPAMP/COMP/interrupts/Quadrature timers for Hall/encoder/analog tach across the active MCU symbol/spec; add to `symbols/specs/*` and per-build variants. Mark pin numbers UNVERIFIED until primary-source pinmap read (Cn).

## 4. Hardware — Trust/Security Subsystem

- [x] 4.1 External SLB9672 TPM (historical) — removed 2026-08-03. OPTIGA™ Trust M (`U2`) integrated for asymmetric identity where required — see `docs/secure-element-architecture.md` and `docs/design-se-integration.md`.
- [ ] 4.2 Secure boot / attestation chain design doc (MSPM0 AESADV/Keystore + Trust M): finish and VERIFY against primary sources (Cn).
- [ ] 4.3 Key provisioning process (Trust M provisioning profile, platform binding secret, SE Shielded Connection) — MUST be specified & verified (Cn).
  **Note (doc audit 2026-11-30):** the detailed items are 12.3.c (Shielded Connection, binding secret), 12.3.f (lifecycle) and 12.3.g (curve).
- [ ] 4.4 CSEc firmware integration: message authentication (CMAC generate/verify per SHE); reconcile clock/CSEc execution budget vs hot-path control timing (Cn).
  **Note (doc audit 2026-11-30):** CSEc is S32K144-only. On the MSPM0G3518-Q1 this is AESADV/Keystore integration, depending on 13.1.i (C-08 key loading, C-04 truncation, C-05 clock modes). **2026-12-05:** 13.1.i closed; see its note.

## 5. Hardware — Power Stage

- [~] 5.1 Gate driver + FET selection per amperage tier (10/20/30/40/50/70/80/120 A; 70 A: 19.4.a) — maintain candidate list; verify datasheets for final BOM lines (Cn).
- [~] 5.2 Voltage tier variants (2S/4S/6S/8S/12S) — component derating table; verify cell choices (Cn).
- [~] 5.3 Current sensing (shunt/hall) selection + citation — verify across tiers; INA240/WSLP candidates remain.
- [~] 5.4 **First instance built 2026-09-17** — `builds/6s/10A/BRUSHED_CAN_485_isolation/` (Tier-1 DRV8874-Q1 [63] integrated bridge, IPROPI current sense, brake driver; see §18). Remaining: Tier-2/3 discrete-FET brushed stages. Original text: Brushed-ESC power-stage variant: add H-bridge / half-bridge design task, BOM candidate(s), protections (reverse current, flyback diodes, current sensing placement), and interaction with control firmware. See `docs/design-brushed-esc-variant.md`. Mark part-selection claims UNVERIFIED until datasheets cited (Cn).

- [ ] 5.5 Amperage-axis engineering decisions from the doc audit 2026-11-30 (owner):
  - [ ] 5.5.a Every Amperage row's INA240 gain and shunt pair saturates below its own tier (the 19.4.f defect, matrix-wide). Choose gain and shunt per tier against [22] §7.5.
  - [ ] 5.5.b FET Part still says IRFB4110PBF [20] in every row, while the 50 A and 70 A builds use TPHR8504PL [49] (40 V V_DSS, which rules out 12S). The "FET Total Rated Capacity" formula hard-codes 120 A per FET.
  - [ ] 5.5.c Add a 70 A row (TPHR8504PL ×2 per position [49], DRV8353S [21], WSLP2512 0.5 mΩ [23], INA240A1 20 V/V [22]).

## 6. Hardware — Protocol Interfaces

- [ ] 6.1 PWM input stage
- [ ] 6.2 SBus input stage (flag UNVERIFIED spec, C-pending)
- [ ] 6.3 DBus input stage (flag UNVERIFIED spec, C-pending)
- [ ] 6.4 UART/TTL transceiver
- [ ] 6.5 SPI interface
- [~] 6.6 RS-232 transceiver per [3]; candidate part ADM3232E [Cn]
- [ ] 6.7 RS-485 transceiver per [4]; candidate part ADM2582E/ADM2587E [Cn]
- [ ] 6.8 CAN 2.0 controller/transceiver per [5]; candidate part ADM3055E/ADM3057E [Cn]
- [ ] 6.9 CAN-FD controller/transceiver per [6]; candidate part ADM3055E/ADM3057E [Cn]
- [ ] 6.10 MIL-STD-1553B interface per [7]; candidate module Alta MEZ-E1553 [Cn]
- [ ] 6.11 Motor speed-sensor interfaces (ALL variants required):
      - 6.11.a Hall-effect: digital input(s) with interrupt and optional differential input path.
      - 6.11.b Quadrature encoder: A/B ±index input with pull resistors and optional hardware quadrature decoder (or ISR fallback).
      - 6.11.c Analog tachometer: analog front-end → ADC channel with anti-alias filtering, input protection and op-amp/comp front-end where needed.
      Add BOM candidates, level shifting, input protection and EMI filtering guidance; cite datasheets/standards where applicable (Cn). See `docs/design-speed-sensor-integration.md`.

## 7. Hardware — EMI Hardening

- [~] 7.1 Define tier requirements: None / Isolation / Grounding / Faraday; source clauses (Cn).
- [ ] 7.2 Layout guidelines per tier
- [ ] 7.3 Pre-compliance test plan
- [ ] 7.4 EMI considerations for speed-sensor inputs: ground referencing, filtered inputs for analog tach, twisted-pair differential routing for encoder/Hall lines, comparator hysteresis, input common-mode and ESD protection. Add to layout checklist and per-build README.

## 8. Firmware

- [ ] 8.1 Control loop: Open-loop
- [ ] 8.2 Control loop: Closed-loop differential — sensorless FOC (where applicable) and sensors fallback.
  **Status (doc audit 2026-11-30):** set to open: no FOC code or design document exists yet.
- [ ] 8.3 Control loop: Closed-loop PID
  **Status (doc audit 2026-11-30):** set to open: no PID code or design document exists yet.
- [ ] 8.4 Protocol drivers (per §6)
- [ ] 8.5 Secure-boot / trust-chain firmware integration (MSPM0 AESADV/Keystore + Trust M)
- [~] 8.6 Fault handling (overcurrent/thermal/comm-loss)
  **2026-11-30 (U7):** overcurrent done for the 70 A builds in `firmware/isense/` (70 A trip, sense-range fail-safe, nFAULT latch, driver-disable hook on PA7; host tests). Thermal and comm-loss remain open.
- [ ] 8.7 Brushed-ESC firmware variant: H-bridge control, commutation strategy, regen handling, and safety limits. See `docs/design-brushed-esc-variant.md`. **2026-09-17:** the first brushed build's firmware requirements (cascade, brake sequencing, nFAULT-as-brake-engage, rail-droop rule, jam detection, trip input, per-side sense, brake-release authorization with asymmetric MAC fail policy) are recorded in `builds/6s/10A/BRUSHED_CAN_485_isolation/README.md` "Firmware requirements" — implement against that list.
- [ ] 8.8 Motor-speed sensor drivers and abstractions (common API): Hall (edge interrupts + debounce), quadrature decoder (hardware timer or ISR fallback), analog tachometer (ADC sampling + filtering). Include failure modes and fallback behavior per safety reqs (2.2).
- [ ] 8.9 Sensor fusion + control use-cases: map sensor input selection to control loop modes (sensorless fallback → sensor-based closed-loop), calibrations, and per-build configuration stored in NVM.

## 9. Verification & Test

- [ ] 9.1 Unit test plan (firmware)
- [ ] 9.2 HIL bench test plan
- [ ] 9.3 EMC pre-compliance test
- [ ] 9.4 Protocol conformance test per interface
- [ ] 9.5 Motor-speed sensor functional tests (Hall pulse-train test, encoder quadrature correctness, analog ADC calibration & accuracy)
- [ ] 9.6 Brushed power-stage test procedures (H-bridge switching, dead-time verification, reverse-current handling)

## 10. Release

- [ ] 10.1 Design review gate (AGENTS.md §5 checklist)
- [ ] 10.2 BOM finalization per variant (include sensor lines for every variant)
- [ ] 10.3 Manufacturing/fab release
- [ ] 10.4 v1.0 documentation freeze

## 11. Shared KiCad Symbol Library (symbols/)

- [x] 11.1 Generator + JSON-spec workflow (`symbols/tools/gen_kicad_symbol.py`, `symbols/specs/*.json`) retained.
- [x] 11.2 Historical S32K144 symbols retained for audit, not active.
- [x] 11.7 Active MCU symbol: author `symbols/specs/MSPM0G3518_Q1_PM.json` + `.kicad_sym` (work in progress). Pin numbers remain `UNVERIFIED PLACEHOLDER` until the primary pinmap is extracted/verified (Cn).
  **Closed (doc audit 2026-11-30):** MSPM0G3518_Q1_PM (13.1.c/d) and MSPM0G3518_Q1_RHB (standard package, 12.5.bg) both carry pin maps VERIFIED against [44].
- [x] 11.4/11.5 previously VERIFIED symbols retained.
- [ ] 11.8 Add sensor symbols & footprint candidates: Hall sensor (digital), quadrature encoder connector, analog-tach front-end parts (OPAMP/COMP), level-shifters and input protection devices. Add generator JSON entries for each and ensure tools can emit them for each build variant.

## 12. Per-Build Instances (builds/`<voltage>`/`<amperage>`/`<variant>`/)

- [!] 12.1 `builds/6s/50A/CAN_485_faraday/` — 6S, 50A, CAN-FD + RS-485
      (concurrent), Faraday EMI tier (sized against a 500 W/m² broadband RF
      requirement, derived ~434 V/m). BOM drafted from
      `docs/decision-matrix.xlsx` (README.md in that folder); `kicad/`
      contains a project skeleton wired to `symbols/` but no placed
      components; `gerbers/` empty pending a PCB layout. Blocked on the
      same open items as 5.1-5.3/6.7-6.9/7.1: most BOM lines are still
      `Candidate (unverified)`, and the CAN-FD/RS-485 transceiver variant
      choice (isolation voltage vs. data rate) and DRV8353S-vs-INA240
      current-sense sourcing are open design questions, not resolved in
      that build's README.
      **2026-08-03: MCU/TPM swap applied to this build** — U1 is now
      S32K144 (was MSPM0G3507), the SLB9672 TPM (U2) was removed, schematic
      and PCB regenerated via `kicad/tools/gen_schematic.py`/`gen_pcb.py`
      (connectivity check clean, `check_shorts.py` clean, kiutils
      round-trip validated). See 1.11/3.1/4.1 for what's still open.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

- [~] 12.3 Secure element (`U2`, OPTIGA™ Trust M V3, [45]) — added to
      `builds/6s/50A/CAN_485_faraday` 2026-08-10. Symbol, footprint, 3D model,
      schematic placement and I²C wiring to U1 (SE_I2C on PA15/PA16, SE_RST on PA14; 13.1.g) are **done and verified** (pin map
      from [45] p.17 Table 6; reference circuit from [45] p.12 §3 Fig. 2; ERC
      shows no new errors). Design rationale and the full assessment are in
      `docs/secure-element-architecture.md`. The items below are **OPEN and
      must be closed before this build flies** — they are firmware and policy
      decisions, not layout work.
  **Note (doc audit 2026-11-30):** items 12.3.a–g are fleet-wide security policy, not 50 A-specific, and are not frozen by 19.4.y.
  - [ ] 12.3.a **(High, safety-critical)** Define the behaviour on MCU AES-CMAC (MSPM0 AESADV; was CSEc)
        verification failure. If a failed MAC hard-stops a motor in flight,
        a single corrupted frame — or a transient bus fault — becomes a
        shutdown primitive, i.e. the security control becomes the attack.
        Decide fail-operational vs fail-safe and over what window of
        consecutive failures. See `docs/secure-element-architecture.md` O-04.
    - [x] 12.3.a.i **Resolved for the 6S/10A brushed build only (2026-09-17):**
          fail-safe = brake engaged, motor coasting; fail-operational applies
          only to a MAC failure on a position frame (hold the last valid
          command, never engage mid-manoeuvre); a MAC failure on a
          brake-release command leaves the brake engaged. Recorded in
          `builds/6s/10A/BRUSHED_CAN_485_isolation/README.md` (fail-state
          table). The fleet-wide question above stays open.
  - [ ] 12.3.b **(High)** Specify an anti-replay freshness scheme. AES-128
        CMAC authenticates content, not recency; without a freshness value a
        recorded throttle command replays as valid. The Trust M's 4 monotonic
        counters ([45] p.10 Fig. 1) are boot-scale and cannot serve per-frame.
        See C-03.
  - [ ] 12.3.c **(High)** Enable the Trust M I²C **Shielded Connection** and
        provision the platform binding secret ([45] p.1 Features, p.10 Fig. 1).
        Without it the agreed session key crosses an exposed 2-wire bus in
        clear and the whole asymmetric layer buys nothing against an attacker
        with board access. See C-06.
  - [ ] 12.3.d **(Medium)** Decide `MAC_LENGTH` for CAN-FD frames and the
        verification-failure rate limit. CAN-FD carries at most 64 byte
        ([6]; section/page not verified, paywalled; the S32K144 manual [31] once cited here is retired); a full 128-bit CMAC is 16 byte.
        Truncation to 32 bit gives 2⁻³² per attempt, which is insufficient
        without a lockout. Interacts directly with 12.3.a. See C-04.
    MSPM0 AESADV truncation support: 13.1.i(b). **2026-12-05:** none; firmware truncates the full 128-bit tag ([39] Table 13-52 pp. 900–902).
  - [x] 12.3.e **(Medium)** Reconcile the control-loop clock budget with the
        CSEc/HSRUN exclusion: [31] §1.1 states the device must drop from
        HSRUN (112 MHz) to RUN (80 MHz) to execute CSEc. Any budget assuming
        112 MHz *and* per-frame CMAC is wrong. See C-05.
    **Closed (doc audit 2026-11-30):** SUPERSEDED by the MCU swap: the S32K144 HSRUN rule (C-05) does not apply to the MSPM0 (13.1.e). The MSPM0 clock-mode question is 13.1.i(c), closed 2026-12-05.
  - [ ] 12.3.f **(Medium)** Design fleet key lifecycle and revocation. With 4
        certificate slots and 3 trust anchors there is no room for a
        conventional CRL, and there is no defined process for retiring a
        compromised controller. See O-05.
  - [ ] 12.3.g **(Low)** Pin the ECC curve in the provisioning profile
        (P-256 minimum, P-384 preferred). The device also supports RSA-1024
        ([45] pp. 8–9 Table 4), which must not be selected. See C-07.
  - [x] 12.3.h Port the secure-element placement into
        `kicad/tools/gen_schematic.py`. It was deliberately **not** written
        blind: `kiutils` is unavailable on the machine where this work was
        done, so the code could not have been executed even once, and
        unverified generator code that silently overwrites a verified
        schematic is precisely what `AGENTS.md` §1.3 guards against. The
        schematic was extended by `kicad/tools/inject_optiga_secure_element.py`
        instead, and `gen_schematic.py` now carries a divergence warning. Do
        this on a machine with `kiutils`, then diff against the committed
        sheet before trusting the result.
    **Closed (doc audit 2026-11-30):** WITHDRAWN 2026-11-29: the committed schematic is authoritative and the generator is not re-run (U6 kickoff §2); `gen_schematic.py` keeps its divergence warning.
  - [x] 12.3.i Annotate the sheet. Every reference on
        `open_secure_esc_6s_50a_can485_faraday.kicad_sch` is still `R?`/`C?`/
        `U?`, which is why a netlist export collapses passives. Pre-existing,
        but it blocks BOM/CPL generation and PCB placement of `U2`.
    **Closed (doc audit 2026-11-30):** closed by 12.4.a (2026-08-15: all 57 symbols annotated).
  - [x] 12.3.j Place `U2` and its three passives on the PCB
        (`gen_pcb.py` / manual). Schematic-only at present.
    **Closed (doc audit 2026-11-30):** U2 placed (12.4.i, then hand placement in 12.5.f).

- [!] 12.4 **Layout completion pass for `builds/6s/50A/CAN_485_faraday`**
      (2026-08-15). The build went from "schematic populated, PCB net-less and
      unrouted" to an annotated schematic with **0 ERC errors** and a
      4-layer PCB carrying every part, real nets, poured planes and routed
      copper. Generators live in that build's `kicad/tools/`. What was closed:
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.4.a Schematic annotated — all 57 symbols; closes 12.3.i. The 8
        `PWR_FLAG` symbols were also virtualised (`#FLGnn`, out of BOM, off
        board); they had been ordinary in-BOM parts.
        (`tools/finish_annotate_and_footprints.py`)
  - [x] 12.4.b **DRV8353S footprint authored** from TI's own RTA0040B
        EXAMPLE BOARD LAYOUT / EXAMPLE STENCIL DESIGN sheets [21] — closes the
        "No footprint for U5" gap. Land, paste apertures and the 12x 0.2 mm
        thermal vias are manufacturer values, not an IPC derivation.
        (`symbols/tools/gen_drv8353s_rta0040b_footprint.py`)
  - [x] 12.4.c **WE-SHC 3670375 frame footprint authored** from Wurth's own
        Recommended Land Pattern [30]. The 3671375 COVER correctly gets no
        footprint — it clips on and is not soldered, so it is now
        schematic/BOM-only like BT1-BT6.
        (`symbols/tools/gen_we_shc_3670375_footprint.py`)
  - [x] 12.4.d **Missing SDO pull-up added (R14, 10k).** [21]'s pin table
        gives DRV8353S SDO (pin 27) as type **OD** and states "This pin
        requires an external pullup resistor." There was none, so every SPI
        register read from the gate driver would have failed. nFAULT already
        had its pull-up (R11); SDO did not.
  - [x] 12.4.e **Gate-driver thermal pad given electrical existence.** Pin 41
        added to the DRV8353S symbol and tied to GND, so the exposed pad is
        not imported as an isolated copper island under the power stage. The
        GND assignment is an engineering default — see 12.4.n.
  - [x] 12.4.f **Four isolated-side power flags reconnected.** #FLG04-07 and
        their L-routes never touched their target pins (legs landed on the
        right Y at x = 381.5 while the pins are at x = 380.01), leaving 4
        `power_pin_not_driven` errors on the transceivers' isolated supplies.
        Replaced with short stubs and rail labels.
  - [x] 12.4.g **32 `lib_symbol_mismatch` warnings cleared** by moving the
        generic R/C/connector/flag stand-ins into a repo-owned library,
        `symbols/Open_Secure_ESC_Generic.kicad_sym`. They had been stored
        under KiCad's own `Device:`/`Connector_Generic:`/`power:` names
        despite different pin geometry. `kicad/README.md`'s claim that these
        are "KiCad's own standard" parts was wrong and is now corrected.
  - [x] 12.4.h **Battery input added (J5).** VM had no connector at all — the
        pack is off-board, so the board could not be energised. The previous
        PCB had a J5 footprint with no schematic counterpart, i.e. two netless
        pads. J5 is now a real schematic part on VM/GND.
  - [x] 12.4.i **PCB rebuilt from the exported netlist** — 44 footprints, 73
        nets, every pad netted from the schematic rather than left on net 0.
        4-layer stack: In1.Cu solid GND, In2.Cu VM over the power stage and
        GND elsewhere, GND pours on both outer layers.
        (`tools/build_pcb.py`)
  - [x] 12.4.j **Isolation barrier made real** — a copper keepout removes
        every plane and pour from the isolated band, and both transceivers are
        rotated so their isolated pin rows face the board edge. Without it the
        GND plane ran straight under the isolation barrier.
  - [!] 12.4.k **(High, blocks fab) Size the power conductors against
        **Cross-reference added 2026-08-20:** 12.5.ba now carries the
        conductor/via arithmetic and the corroborated secondary sources
        ([S-A]-[S-F] in `REFERENCES.md`); 12.5.bb adds the altitude question.
        This item remains the one that closes when a primary standard is in
        hand. **IPC-2152 is the document to buy.**
        IPC-2152 [46].** No conductor width in this build is a computed value.
        VM and GND are poured planes so they do not depend on track width, but
        the three PHASE nets reach the motor connector partly as routed
        track, and that IS load-bearing at 50 A. [46] is paywalled: only its
        Table of Contents has been read, so per `AGENTS.md` §1.3 nothing may
        be derived from it yet. Buy the standard, then size the phase copper,
        the plane cross-sections, the vias and the connector pads, and choose
        the copper weight to match.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.4.l **(High, blocks fab) Select real power connectors.** J4
        **Partly stale as written, verified 2026-08-20:** J4A/B/C are now
        `SolderWirePad_1x01_SMD_5x10mm` and J5A/B are
        `SolderWire-6sqmm_1x01_D3.5mm_OD7mm` converted to SMD, so the
        footprints have moved on. **The substance stands: no connector has
        been selected and no current rating verified.**
        (phases) and J5 (pack) are currently KiCad 6 mm^2 (~10 AWG) solder-wire
        pads — the largest in the stock library, chosen because the previous
        J4 was a 2.54 mm pin header, which is not a 50 A part. No connector
        has actually been selected and no current rating verified. Depends on
        12.4.k.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.4.m **(Medium) Set the isolation barrier width from the chosen
        **DUPLICATE of 12.5.ae (2026-08-20) — track it there.**
        transceiver variant.** The keepout band is sized to clear the isolated
        pin rows, not to any creepage/clearance table. The real figure follows
        from the still-open ADM3055E-vs-ADM3057E (5000 vs 3750 V rms) and
        ADM2582E-vs-ADM2587E choices in this build's README.
    **Closed (doc audit 2026-11-30):** DUPLICATE: barrier keepout is tracked in 12.5.ae, transceiver variant in 12.5.bh.
  - [!] 12.4.n **(Medium) Confirm the DRV8353S exposed pad may be tied to
        **Verified 2026-08-20: the board does tie it to GND** (`U5` pad 41 net
        = GND). The open question is the datasheet confirmation, not the
        implementation.
        GND.** [21] requires the pad to be soldered (RTA0040B note 3) and
        requires a ground-plane connection at the GND pin (§11.1), but does
        not state that the pad is internally common with GND. Currently an
        engineering default per `AGENTS.md` §4.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.4.o **SUPERSEDED 2026-08-20 — the part it asks about is not on
        the board.** This concerned the WE-SHC **3670375** locating holes. The
        shield was swapped to **3670209** in 12.5.c; verified on the board
        2026-08-20, `SH1` is `Wurth_WE-SHC_3670209_Frame_15.3x20.9mm`, 8 pads.
        If the 3670209's locating features need the same plating decision,
        raise it against [51]/[52] as a new item, not this one.
  - [x] 12.4.p **(Medium) Model the MCU's remaining 36 package pins.**
        **Verified 2026-08-20: still exactly true** — `symbols/specs/
        MSPM0G3518_Q1_PM.json` maps 28 pins and U1 has 28 of 64 pads on a real
        net.
        `symbols/specs/MSPM0G3518_Q1_PM.json` maps 28 of the LQFP-64's 64
        pins, so 36 pads import with no net. Fine electrically (unused GPIO),
        but the symbol does not describe the package.
    **Closed (doc audit 2026-11-30):** SUPERSEDED: U1 is now the RHB package (12.5.bg), and the RHB symbol models all 32 pads plus EP 33 (19.4.w).
  - [x] 12.4.q **SUPERSEDED 2026-08-20 — `build_pcb.py`'s placement table
        has not been the board's placement since 2026-08-16.** The repo owner
        hand-placed it (12.5.f); it has since been widened (12.5.ac), aligned
        (12.5.ap), symmetrised (12.5.aq), had U7/U8 re-assigned (12.5.ar),
        U1/U5/SH1 centred (12.5.as), and seven passives moved out of the
        shield ring (12.5.ay). The remaining placement questions are tracked
        specifically in 12.5.z, 12.5.ax and 12.5.ay rather than as one
        open-ended item. **The thermal/EMI human review this item asks for is
        real and still outstanding** — carried to 12.4.k and 12.5.bb.
  - [!] 12.4.r **(Low) 347 `endpoint_off_grid` ERC warnings.** `genlib.py`
        **Count corrected 2026-08-20: 463, not 347** — it grew with the
        isolated-supply and J1 schematic work. 7 `global_label_dangling` also
        remain; 470 ERC violations total, 0 errors. The analysis below is
        unchanged and still correct.
        lays the sheet out on a 10 mm grid, which is not a multiple of KiCad's
        1.27 mm connection grid. **Do not "fix" this with a coordinate
        snap** — it was tried and reverted: the generator separates parallel
        routes by 0.01-0.02 mm lane offsets, and snapping merges them
        (VM shorted to GND, all six PWM lines merged, CPH shorted to CPL;
        73 nets collapsed to 63). See `tools/snap_to_grid.py`, which now
        refuses to write without `--force`. A real fix means re-laying out
        the drawing with >= 1.27 mm lane spacing.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.4.s **SUPERSEDED 2026-08-20 — the counts are from a board three
        respins ago.** Measured on the current board: **11 `silk_over_copper`,
        7 `silk_overlap`, 2 `isolated_copper`, 0 `starved_thermal`** — 20 DRC
        violations, all cosmetic; zero shorts, clearance or isolation.
        Silkscreen carries forward as 12.5.u, the `isolated_copper` as
        12.5.at.
- [!] 12.5 **Compact respin of `builds/6s/50A/CAN_485_faraday`, landed at
      25.4 x 60.1 mm** (2026-08-16). Triggered by the repo owner: the
      150 x 140 mm board from 12.4 was "way too big for a single channel ESC
      ... it won't fit where it needs to". Drawn for a 30 x 60 envelope, then
      hand-placed by the repo owner and narrowed to 1 inch wide without
      shrinking any phase pour. Schematic complete and ERC-clean; placement
      converged. **Next session starts at 12.5.t.**
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.a **FET swapped to Toshiba TPHR8504PL** [49], package 2-5W1A
        "SOP Advance(N)", chosen by the repo owner over TI CSD19532Q5B [48].
        Symbol, spec and footprint authored. TO-220 -> SMD is what makes
        double-sided assembly possible at all.
  - [x] 12.5.b **Land pattern taken from Toshiba's catalog** [50] p.46, not
        derived. An IPC-7351 derivation made first (before [50] was located)
        was 46% short on drain-land area and 86% short on lead-pad area.
        Toshiba does not publish land patterns in part datasheets.
  - [x] 12.5.c **Shield swapped to WE-SHC 3670209/3671209** [51]/[52],
        saving 812 mm^2 -- the single biggest area win available.
  - [x] 12.5.d Shunts 1 mOhm -> **0.5 mOhm**; C1 radial -> 1210 SMD;
        J4/J5 split into per-terminal pads; J1-J4 moved to SMD solder pads.
  - [x] 12.5.e **Schematic swap complete, 0 ERC errors.** All six gate nets
        preserved by placing the new symbol so its gate pin lands on the old
        gate pin's exact coordinate; drains and sources rewired and the
        netlist verified pin-by-pin (high-side drains on VM, low-side drains
        on the phases, low-side sources on the shunts).
  - [x] 12.5.f **Hand-place the PCB -- DONE by the repo owner** (2026-08-16),
        then narrowed to 25.4 x 60.1 mm. DRC: **0 courtyard overlaps, 0
        clearance, 0 hole-clearance, 0 same-layer pad conflicts.** Tightest
        copper-to-edge 0.83 mm (U3). Constraints that must survive future
        edits are tabulated in `kicad/README.md` "Placement guide".
        Re-running `tools/build_pcb.py` discards this placement -- its
        PLACEMENT table still describes the old 30 x 60 layout.
  - [x] 12.5.g **(High, electrical) U5's thermal via field vs the FETs --
        RESOLVED by the hand placement** (verified 2026-08-16: no U5 thermal
        via intersects any pad of any other footprint). Kept below as the
        standing re-check after any move of U5 or a Q.**
        U5 sits on the bottom directly beneath the top-side MOSFETs and its
        footprint carries 12 thermal vias on GND. A via under a FET drain pad
        shorts **GND to VM or to a phase**. [21] RTA0040B note 5 makes the
        vias optional, so deleting them is a legitimate fix. Check after any
        move of U5 or any Q.
  - [x] 12.5.p **Conductor sizing answered as an interim derivation**
        (2026-08-16). `docs/tools/conductor_sizing.py` derives phase-pour
        resistance and dissipation from copper's resistivity: **2 oz outer is
        the floor**, because at 1 oz the three phase pours dissipate 13.3 W
        against the FETs' 10.5 W -- the copper would be the dominant heat
        source. A phase changing layers needs ~23 x 0.3 mm vias to match the
        pour. This is an AGENTS.md Sec.4 engineering derivation giving WATTS,
        not degrees; **IPC-2152 [46] stays open** (12.4.k) because turning
        watts into temperature rise is exactly what it provides and this does
        not.
  - [!] 12.5.q **(High) Set IDRIVE from a bench measurement, not a table.**
        Overshoot is 25.2 + L_loop x dI/dt. At 5 nH every IDRIVE setting is
        survivable; at 20 nH almost none are. Minimise the commutation loop
        first, then raise IDRIVE as far as measured V_DS allows. Table in
        `kicad/README.md`. Closes the open half of 12.5.n.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.r **(Low) Two PCB reference sets were consulted 2026-08-16 and
        both need treating with care.** One labelled the **IPC-2221**
        Appendix A equation (k=0.048/0.024, b=0.44, c=0.725) as "the IPC-2152
        formula" -- different standards, and 2152 exists because 2221's curves
        were found inaccurate -- and its own quick-reference table disagreed
        with that formula by ~2x at 10 A. Neither was used as a source. Noted
        so nobody adopts those numbers later believing they are IPC-2152.
    **Closed (doc audit 2026-11-30):** a note, not a task: two 2026-08-16 web tables mislabel the IPC-2221 Appendix A equation as IPC-2152; neither is used as a source.
  - [x] 12.5.h Route (`tools/autoroute.py`), then DRC to zero errors.
        **2026-08-20: superseded in practice by 12.5.av (the routing pass) and
        blocked by 12.5.bf.** Kept as the parent goal; do not work it directly.
    **Closed (doc audit 2026-11-30):** DUPLICATE of 12.5.w (routing), which is blocked on 12.5.bf.
  - [!] 12.5.i Fab outputs, then documentation.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.j **Where the next session picks up** -- superseded; placement
        is done (12.5.f) and 12.5.g is resolved. See 12.5.t.
  - [!] 12.5.k **(Medium) Strain relief for J2/J3.** They are now bare SMD
        solder pads with no mechanical retention, and they leave the board in
        service. J1 (debug) is fine as-is. Needs a tie-down, potting, or a
        real connector selected.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.l **(Medium) On-board bulk capacitance.** C1 went from a 10 mm
        radial to a 1210, which holds far less. [47] carries 470 uF 63 V
        EXTERNAL to the board. Decide whether external bulk is required.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.m **(Medium) Confirm the sense chain still resolves.** Halving
        the shunt halves the sense voltage; check the DRV8353S CSA gain and
        the INA240 range against the overcurrent trip threshold.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.n **(High, carried from the FET choice) Bound the drain
        overshoot.** [49] is a 40 V part on a 25.2 V pack -- 1.59x, down from
        3.97x. Set the DRV8353S IDRIVE slew rate via SPI and bench-measure
        V_DS at the switching node before fab.
    **Closed (doc audit 2026-11-30):** merged into 12.5.q (set IDRIVE from a bench V_DS measurement). 70 A equivalent: 19.4.d.
  - [!] 12.5.o (Low) `tools/respin_30x70_schematic.py` is named for the
        70 mm target that became 60 mm. Rename or note it.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.s **(electrical) VM HAD NO TOP-SIDE COPPER -- top-side half
        DONE 2026-08-16, via stitching still open.** The VM
        plane is on **In2.Cu only**, but every part carrying pack current is
        on **F.Cu**: J5A (pack +), C1 (bulk), and the three high-side drains
        Q1/Q3/Q5. KiCad reports **8 unconnected VM items** -- J5A to Q1, Q1 to
        Q3, Q3 to Q5, Q3 to C1, and the rest. Nothing joins them to each other
        or down to the plane. Top-side VM pads span x 2.20..22.81,
        y 4.60..13.05 mm, so a single **F.Cu VM pour of about 22.6 x 10.5 mm**
        reaches all of them; stitch it to In2 where there is room. Worst-case
        lateral run J5A -> far Q5 drain is ~20.6 mm; at 2 oz that is **5.2 W
        as a 3.0 mm router track vs 0.7 W as the full pour**. The band is
        already reserved for the pack input and the high-side drains, so the
        pour costs no area. **Do not let the autorouter close this.**
        **DONE:** `tools/add_vm_top_pour.py` poured 235.1 mm^2 of VM on F.Cu
        over y 0.60..15.50 at priority 2 (below the phase pours' 3, above the
        F.Cu GND pour's 0), pad connection FULL so no thermal spokes sit in
        series with a 50 A drain. J5A, C1 and all three high-side drains are
        now one piece of copper; 4 of the 8 VM connections closed. The other 4
        are bottom-side low-current taps (U5 supply, R8 sense divider, C6
        decoupling) and are ordinary routing.
        **STILL OPEN -- the pour alone is NOT the finished conductor.**
        Measured on the filled result, it necks to **2.39 mm of copper height
        at x = 17.3 mm**, pinched between J5B (the GND pack terminal,
        y 1.10..8.10) above and the PH_C pour (y >= 11.10) below. That neck is
        the sole F.Cu path to Q5's drain: ~2.2 mm long, ~0.9 squares,
        0.28 mOhm, **0.7 W concentrated in about 5 mm^2** -- a hot spot, not a
        margin. Fix is via stitching to the unobstructed In2 VM plane so the
        neck stops being the sole path. NOT done here because it needs two
        decisions: (a) via count/placement -- ~23 x 0.3 mm vias to match 2 oz,
        with free pour area either side of the neck, versus putting them in
        the drain lands; (b) **via-in-pad is a paid fab option** -- filled and
        capped costs extra, unfilled wicks paste and starves the joint. On
        flight hardware that is the repo owner's call. Also check any new via
        against U5's 12 GND thermal vias directly underneath -- that pair has
        already produced one verified GND-to-VM short on this board.
        REFERRED TO USER.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.t **(BLOCKING, electrical) THE PHASE GAP -- the phase nets do
        **Status 2026-08-20 — partly addressed, not closed.** The phase pours
        now extend to y 85.50 and reach J4A/B/C (`tools/fix_phase_pours.py`,
        12.5.av(g)). **Connectivity is unproven** because the board is
        unrouted, and 12.5.av recorded the pours fragmenting into 3-4 islands
        each once routing ran. Re-verify with the `kicad` skill's
        `connectivity_graph` after the next successful route.
        not reach their own terminals in copper.** Measured off the board
        2026-08-16: the PH_A/PH_B/PH_C pours are on **F.Cu** and end at
        y = 33.10 mm; their terminals J4A/J4B/J4C are on **B.Cu** starting at
        y = 48.10 mm. Each phase therefore has a **15 mm gap AND a layer
        change** between its pour and its terminal. The x-alignment is
        already correct -- each terminal sits under its own column.
        **This must not be handed to the autorouter.** `tools/autoroute.py`
        puts PH_* in a 3.0 mm "power" class, and at 2 oz a 3.0 mm track
        across this gap dissipates **11.4 W across the three phases -- more
        than all six FETs' conduction loss combined (10.5 W)**, in series
        with the pours' own 6.7 W. Run `docs/tools/conductor_sizing.py`,
        which now models this gap. Three closures, cheapest first:
        (1) **move J4A/B/C to F.Cu and extend each pour down to its terminal**
        -- zero vias, zero added dissipation, but J2 (x 6.0) and J3 (x 18.5)
        currently occupy that top-side band, so it is a PLACEMENT decision
        and the repo owner's call; (2) keep the terminals on B.Cu, add a B.Cu
        phase pour per column and stitch with **23 x 0.3 mm vias per phase**
        (69 total, 2.2 A each) in a region that must also clear U1/U2 and the
        resistor columns; (3) widen to full pour width on B.Cu without a
        matching via count -- easiest to draw, easiest to get wrong, because
        the via field then becomes the narrowest point. **Option 1
        recommended:** 2 and 3 both pay for a layer change the geometry does
        not require. REFERRED TO USER.
    **Closed (doc audit 2026-11-30):** phase gap closed geometrically (12.5.y, 12.5.av g). Connectivity is re-verified after routing in 12.5.w.
  - [x] 12.5.y **Front/back re-placement by the repo owner (2026-08-17).**
        Front now carries power (pack -> FETs -> phase terminals), back
        carries control and comms (U1/U2, U3/U4, J2/J3), comms and pack input
        at the same end. **This opened the F.Cu corridor U3/U4 used to block**
        -- the structural fix for 12.5.t. `tools/fix_after_replacement.py`
        applied the four mechanical consequences: swapped J4A<->J4C (they were
        crossed -- J4A sat at x 21.6 with its FETs at x 2.2-6.0, a 19.4 mm
        span with two 50 A nets having to cross; now 3.8 mm each), pulled 5
        footprints off the board edge, removed 400 stale FreeRouting items,
        and rebuilt the 3 phase pours + the F.Cu VM pour from the pads they
        actually have to reach. DRC 713 -> 63 violations; 0 shorts, 0
        clearance, 0 edge-clearance. Remaining: 43 silkscreen (12.5.u), 12
        drill (12.5.x), 8 starved_thermal on GND.
    **Closed (doc audit 2026-11-30):** front/back re-placement applied (`fix_after_replacement.py`); drill and starved-thermal residuals are cleared. Remaining residuals: 12.5.at (isolated copper) and 12.5.w (routing).
  - [x] 12.5.z **(BLOCKING, electrical) The isolation keepout now sits on top
        of the phase terminals.** It is a 4-layer no-copper-pour rule area at
        x 0.85..24.65, y 50.60..59.30 -- placed when the isolated parts were
        at the bottom. They are now at y 0.19..22.77 on the back, so the
        keepout protects nothing and instead blocks the phase pours from
        their own terminals: PH_B is cut clean at y 50.60, and PH_A/PH_C only
        get past through a **0.30 mm strip** along the board edge (x 0.55..0.85
        and 24.65..24.95) that does not even reach the pads. All three phases
        still read 1 unconnected each. **The phase gap is NOT closed until
        this moves.**
        Moving it is not mechanical. The pack input is now at the top
        (y 1.10..8.62) and the FETs are in the middle (y 23.35..44.35), so VM
        has to traverse the band a relocated keepout would occupy. Barrier
        geometry measured 2026-08-17: U3 isolated pins x 1.98 / non-isolated
        x 11.28; U4 isolated x 14.45 / non-isolated x 23.75; both y
        10.38..21.82. A keepout as two narrow edge bands (rather than one
        full-width rectangle) would clear the middle for VM -- but that
        depends on 12.5.aa. REFERRED TO USER.
    **Closed (doc audit 2026-11-30):** DUPLICATE of 12.5.ae (rule-area scope) and 12.5.an (pour-to-pad clipping).
  - [x] 12.5.aa **J2/U3 isolation RESOLVED 2026-08-17** -- the repo owner
        rotated U3 by 180 deg, putting its isolated row at x 11.28 facing J2.
        The CAN runs are now **0.05 mm and 2.59 mm** (were 9.35 and 11.89).
        U4/J3 was already correct at 0.58/3.12 mm. Original finding kept
        below for the record.
  - [x] 12.5.aa-orig **(was BLOCKING) J2 was on the wrong side of U3 --
        the CAN channel's isolation is defeated.** Measured 2026-08-17:
        U3's isolated pins sit at x 1.98, but J2's pads are at x 11.33..13.87,
        on the far side of U3's own NON-isolated row (x 11.28). The isolated
        CAN conductors therefore run **9.35 mm and 11.89 mm in x**, straight
        across the U3 package and past its non-isolated pins. J3/U4 is fine by
        contrast (0.58 and 3.12 mm, directly adjacent to U4's isolated row).
        Fix is either mirroring U3 so its isolated row faces J2, or moving J2
        to the left edge beside U3's isolated pins. Which one is chosen sets
        the keepout shape in 12.5.z, so decide these two together.
        REFERRED TO USER.
  - [x] 12.5.ac **(electrical) ISOLATION CREEPAGE — board widened to 32 mm
        2026-08-19; the U1 half is CLOSED, the pack-versus-comms half is not.**
        `tools/widen_board_to_32mm.py` took the board **25.40 -> 32.00 mm**
        (length unchanged at 60.10). U1 is centred and U4 re-anchored to the
        new right edge. **U1's closest approach to an isolated conductor went
        4.27 mm -> 9.50 mm** (U3.11 <-> U1.48), clearing the 7.5 mm
        requirement with 2.0 mm spare.
        The power stage did not move and did not need to: SH1 is a Wurth
        WE-SHC 3670209 [51] with a fixed 22.2 mm land that must sit under the
        FETs, so the FET columns are capped at the shield width however wide
        the board gets. Every added millimetre went to the isolated section
        and U1 — which is what needed it.
        **STILL OPEN — the pack terminals and the isolated comms share the top
        end:**
            J2.1  <-> J5A.1   4.35 mm
            J3.2  <-> J5B.1   4.83 mm
            U3.20 <-> J5A.1   6.35 mm
        Widening cannot fix this: J5A spans x 1.10..8.10 and J5B x 17.60..24.60,
        overlapping in x with where both isolated groups must live, so they can
        only separate in Y. The options remain as recorded below — (a) pack
        terminals to the bottom beside the phase terminals, (b) isolated
        section to the bottom, (c) accept the added length. REFERRED TO USER.
        **Also outstanding from this move:** U1's new centred position overlaps
        J1 and several of the parked isolated capacitors (58 electrical DRC
        violations). Those parts were already outside [9]'s 10 mm lead-length
        limit and were always going to be re-placed — 12.5.af.
    **Closed (doc audit 2026-11-30):** creepage closed: board widened to 32 mm (U1 half); pack terminals moved to the opposite face (12.5.ak b) close the pack-versus-comms half. `score_placement.py` reports 7.83 mm against 7.5 mm, [9] Table 6, PASS (12.5.al, 12.5.ax).
  - [x] 12.5.ac-orig **(was BLOCKING) the constraint set was over-determined
        at 25.4 mm width.** Repo owner's decision 2026-08-18: **do not weaken the
        isolation.** Reason recorded verbatim, because it should not be
        silently revisited — "the whole reason for isolation and an emi shield
        is that this board is designed to survive harsh emi environments,
        which is also why it has redundant control paths. so weakening its
        design isn't the correct course." The IEC 60664-1 route (deriving a
        smaller creepage from a lower system working voltage) is therefore
        CLOSED. 7.5 mm per [9] Table 6 stands.
        **Arithmetic established 2026-08-18, U1 half:** with U3/U4 rotated so
        both isolated rows face the board edges (x 1.98 and x 23.75), the
        7.5 mm exclusions leave only x 9.48..16.25 = 6.77 mm of legal
        non-isolated width, and U1 is 13.45 mm wide -- so U1 cannot sit
        beside the isolated section at any x and must clear it in y. Centred,
        U1's top must reach y >= 27.63 (binding pad U3.11 at (1.98, 21.32),
        dx 4.04), a 4.76 mm move down; SH1 cannot absorb it because it is
        locked under the FETs. Rounded to 4.80 mm, the board goes
        60.20 -> 65.00 mm. `tools/grow_board_for_creepage.py` implements this.
        **NOT APPLIED, because it does not finish the job.** Running it and
        re-measuring showed creepage still fails, now against the PACK
        TERMINALS rather than U1:
            J2.1  <-> J5A.1   4.35 mm
            J3.2  <-> J5B.1   4.83 mm
            U3.20 <-> J5A.1   6.35 mm
            U4.11 <-> J5B.1   6.36 mm
        The 50 A pack input and the isolated comms section both live at the
        top of the board, overlapping in x (J5A spans x 0.73..9.28; U3's
        isolated group must live at x ~2). They can only separate in y, and
        J5A's bottom edge at y 8.62 would push the isolated section down to
        y >= 16.12 -- about 7 mm, on top of U1's 4.8 mm. That is ~72 mm of
        board, past the original 70 mm target.
        **This is an architecture question, not a length question:** the pack
        input and the isolated section cannot share the top end. Options:
        (a) pack terminals move to the bottom beside the phase terminals --
        VM then runs the board length, ~1.9 W at 50 A across the In2 plane at
        full width, which is tolerable; (b) the isolated section moves to the
        bottom -- gives up the same-end wiring convenience that motivated the
        current arrangement; (c) accept ~72 mm of board length. REFERRED TO
        USER.
  - [x] 12.5.ac-orig **(was BLOCKING) creepage measured 3.49 mm against a
        7.5 mm requirement.** [9] Table 6 (verified 2026-08-17 in
        `docs/datasheets/analog-devices-adm2582e-adm2587e-datasheet.pdf` p.5)
        specifies **7.5 mm minimum external air gap (clearance) AND 7.5 mm
        creepage, measured input terminals to output terminals**, with
        footnote 2: "Consideration must be given to pad layout to ensure the
        minimum required distance for clearance is maintained." Measured on
        the 2026-08-17 placement, closest isolated-to-non-isolated pads on a
        shared layer, different parts:
          U4.11 (isolated) <-> U2.10  **3.49 mm**
          U4.11 (isolated) <-> U2.9     3.97 mm
          U4.11 (isolated) <-> U1.1     4.58 mm
        The board therefore undercuts the transceiver's own 5 kV rating --
        the barrier is only as good as its weakest external gap. U1 (MCU) and
        U2 (OPTIGA) need to move about 4 mm further from U4's isolated row,
        or the transceivers need to move. PLACEMENT CALL. REFERRED TO USER.
  - [x] 12.5.ad **DONE 2026-08-17 -- isolated-supply ferrites fitted, and
        they turned out to be fixing a BROKEN SUPPLY, not adding EMC polish.**
        Reading [9] p.8 and [10] p.15 pin tables showed the isolated side of
        both transceivers was simply unwired: `CAN_VISOOUT` reached only
        U3.19, `CAN_VISOIN_OPEN` only U3.16, `RS485_VISOOUT` only U4.12,
        `RS485_VISOIN_OPEN` only U4.19 -- all dangling. Both datasheets
        require VISOOUT to feed VISOIN ([10]: "Connect this pin through a
        ferrite bead and short the PCB trace to VISOIN **for operation**";
        [9]: "This pin must be connected externally to VISOIN"). It did not,
        so neither bus side had a supply at all. Both also had their isolated
        grounds MERGED where the datasheets require a ferrite split, and [9]'s
        pin-16 entry says outright "Ground, Bus Side. **Do not connect this
        pin to Pin 14 and Pin 11**" -- the pre-existing net merged exactly
        those pins.
        Fitted four Murata BLM15HD182SN1D [53] (1800 Ohm @100 MHz / 2700 Ohm
        @1 GHz, meeting [9] p.17's "approximately 2 kOhm between the 100 MHz
        and 1 GHz frequency range"; the part [10] Table 12 names by number for
        this role). `tools/add_isolated_supply_ferrites.py` (schematic) and
        `tools/add_ferrites_to_pcb.py` (PCB). Resulting topology:
          FB1  CAN_VISOOUT(U3.19)   -- CAN_VISOIN(U3.16)
          FB2  CAN_GNDISO(U3.18,20) -- CAN_ISO_GND(U3.11,12,15)
          FB3  RS485_VISOOUT(U4.12) -- RS485_VISOIN(U4.19)
          FB4  RS485_GNDISO(U4.11,14) -- RS485_ISO_GND(U4.16,20)
        **ERC 0 errors** (was 0, but `CAN_VISOOUT`/`RS485_VISOOUT` dangling
        warnings are now gone); **DRC 0 electrical violations.** Current
        rating checked, not assumed: [53] rates 200 mA / 2.2 Ohm max DCR, and
        the beads carry only isolated-side transceiver current -- [9] Table 14
        confirms the ADM2582E has "no current available externally on
        VISOOUT". Correction recorded: an earlier note in this file claimed
        the ADM3055E did not want ferrites. It does ([10] p.25, "filter both
        the VISOOUT power supply pin and GNDISO power supply return pin ...
        Use surface-mount ferrite beads in series"); what [10] says is NOT
        required is stitching capacitance and HV safety capacitors.
  - [x] 12.5.af **(placement, WITH THE REPO OWNER) The isolated section's
        twelve support parts are on the board and PARKED OFF-BOARD for hand
        placement** (2026-08-17, at the repo owner's request). All twelve now
        exist and are netted: FB1-FB4 [53] in a staging column at x = 32 mm,
        C11-C18 at x = 40 mm, both outside the 25.45 mm board outline.
        **ERC 0 errors, DRC 0 electrical violations.** Capacitor values and
        pin pairings are quoted, not chosen: [10] p.15 pin 19 "requires
        0.22uF and 10uF capacitors to GNDISO" and pin 16 "requires 0.01uF and
        0.1uF decoupling capacitors"; [9] p.17 "0.1 uF and 10 uF for VISOOUT
        at Pin 11 and Pin 12 ... 0.01 uF and 0.1 uF ... for VISOIN at Pin 19
        and Pin 20". Package (0805) and voltage rating are AGENTS.md Sec.4
        engineering defaults matching C2..C10; no MPN is claimed for the
        capacitors -- none has been selected.
        **When placing, the two isolated grounds are NOT interchangeable:**
        the VISOOUT reservoirs return to the dc-to-dc converter ground
        (CAN_GNDISO / RS485_GNDISO), the VISOIN decouplers to the bus-side
        ground (CAN_ISO_GND / RS485_ISO_GND), and the beads bridge the two.
        Constraints to honour: [10] p.15 "short the PCB trace to VISOIN";
        [9] p.17 "total lead length between both ends of the capacitor and
        the input power supply pin should not exceed 10 mm"; and [9]'s
        ordering "the C1 capacitor connects between VISOOUT (Pin 12) and GND2
        (Pin 11) on the device side of the L1 and L2 ferrites".
        Still needs room: U3's isolated pin row is at x 11.28 and U4's at
        x 14.45, 3.17 mm apart with a 0.55 mm channel between courtyards,
        J2/J3 above and U1/U2 below. The same move also fixes 12.5.ac
        (creepage 3.49 mm against 7.5 mm required).
    **Closed (doc audit 2026-11-30):** FB1–FB4 and C11–C18 are inside the board outline. Isolated lead 9.76 mm against [9] 10 mm (12.5.aq); creepage 7.83 mm (12.5.al).
  - [x] 12.5.af-orig **(was BLOCKING) The isolated section had no room for
        its own support components.** The four beads are on the board with
        correct nets but are PARKED at x 19.4..24.9, y 24.5..28.6 -- the only
        free back-side pocket -- 9.3 to 16.9 mm from the pins they serve,
        against [10] p.15's "short the PCB trace to VISOIN". There is nowhere
        closer: U3's isolated pin row is at x 11.28 and U4's at x 14.45,
        facing each other across 3.17 mm, with the two courtyards (U3 to
        12.59, U4 from 13.14) leaving a 0.55 mm channel. Everything else
        adjacent is J2/J3 above and U1/U2 below.
        Worse, the datasheets also require **eight capacitors** this board
        does not have: [10] wants 0.22 uF + 10 uF on VISOOUT to GNDISO and
        0.01 uF + 0.1 uF on VISOIN; [9] wants 10 uF + 0.1 uF on VISOOUT and
        0.1 uF + 0.01 uF between pins 19 and 20 -- and [9] fixes their
        position relative to the beads ("the C1 capacitor connects between
        VISOOUT (Pin 12) and GND2 (Pin 11) on the device side of the L1 and L2
        ferrites"). Twelve parts total need a channel along both isolated pin
        rows. This compounds 12.5.ac (creepage 3.49 mm vs 7.5 mm required),
        which also wants U1/U2 moved away from U4. Both are solved by the same
        move. REFERRED TO USER.
  - [x] 12.5.ad-orig **(was High, EMC) The ADM2582E's recommended L1/L2
        ferrites are absent from the design.** [9] "PCB Layout and Electromagnetic
        Interference (EMI)" (p.17) instructs: "filter both the GND2 pins
        (Pin 11 and Pin 14) and VISOOUT signals of the integrated dc-to-dc
        converter for high frequency currents. Use surface-mount ferrite
        beads in series with the signals before routing back to the device",
        impedance ~2 kOhm over 100 MHz-1 GHz, to suppress the 180 MHz
        primary and 360 MHz secondary switching harmonics; Figure 35 is the
        recommended layout. The board carries **no ferrites at all** --
        reference designators present are only J, U, R, Q, C, SH. This is a
        schematic/BOM gap, not a layout one, and it matters directly to the
        Faraday EMI tier. Note the ADM3055E (CAN, [10] p.25) states the
        opposite for itself: "Neither PCB stitching capacitance nor high
        voltage surface-mounted technology (SMT) safety capacitors are
        required" -- so this applies to the RS-485 part, U4.
  - [!] 12.5.ae **PARTLY RESOLVED 2026-08-31 — inner layers stripped.**
        Option (b)'s inner-layer half is done: In1.Cu/In2.Cu removed from the
        rule area by `tools/restore_inner_planes.py`, restoring the
        plane-to-plane overlap [9] p.17 asks for. **Still open:** whether the
        remaining F.Cu/B.Cu scope should be deleted (option a) or shrunk to
        the U3/U4 package bodies (option b) — that moves 50 A current paths
        and still needs sign-off. Original entry follows.
        **(Medium) The isolation keepout is not datasheet-driven and
        should be replaced, not relocated.** The existing rule area is a
        full-width, 4-layer no-copper-pour rectangle. [9] p.17 asks for the
        **opposite** on a 4-layer board: "place an embedded stitching
        capacitor between GND1 and GND2 using internal layers of the PCB
        planes. An embedded PCB capacitor is created when two metal planes in
        a PCB overlap each other and are separated by dielectric material.
        This capacitor provides a return path for high frequency common-mode
        noise currents across the isolation gap." The **only** keepout [9]
        specifies is narrow and conditional: "there must not be a GND2 fill
        on any layer below the L1 and L2 ferrites" -- i.e. a keepout of the
        ISOLATED ground fill around ferrites this design does not yet have
        (12.5.ad). So the full-width cut removes the plane overlap AD wants,
        while the constraint that actually binds is creepage (12.5.ac).
        Two options, both needing sign-off:
        (a) delete the rule area and rely on creepage + the stitching-
            capacitor plane overlap, per [9];
        (b) keep a cut but shrink it to the U3/U4 package bodies between the
            pin rows, and drop F.Cu from its layer set -- F.Cu is the far
            face, 1.6 mm of FR4 from the B.Cu isolated pads, and it is the
            layer VM must cross to get from the top-end pack to the
            mid-board FETs.
        Either way the current rectangle must go: it sits at y 50.60..59.30,
        on top of the phase terminals, where it blocks all three phase pours
        (12.5.z) and protects nothing.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.ab **(High, electrical) Two constraints regressed in the
        re-placement.** Measured before -> after:
        **shunt to sense amp 1.2/2.6/2.6 mm -> 28.0/22.0/28.0 mm** (millivolt
        differential taps across a 0.5 mOhm shunt, now running the length of
        the board past three switching nodes -- the README constraint was
        "each sense amp under its own shunt"); and **C1 to high-side drain
        4.1/7.1/9.7 mm -> 17.6/23.6/24.0 mm**, the commutation loop the 40 V
        FET choice on a 25.2 V pack depends on. Per the README's own table a
        ~20 nH loop leaves only IDRIVE <= 300 mA under 40 V, and that lands at
        38.2 V -- under 5% margin. Gate loops also stretched to 3.8-13.9 mm
        (Q3 worst) from U5 sitting directly under the array. All three are
        placement calls. REFERRED TO USER.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [ ] 12.5.ag **(High, security) Permanent write/debug lock — use the MCU's
        internal capability, NOT a board-level fuse** (repo owner's decision,
        2026-08-18). The board keeps a plain 4-pad SWD probe pattern at J1
        (12.5.ah); **no fusible link, solder-bridge or series fuse is added**.
        Rationale: a board-level fusible link is re-bridgeable by anyone who
        can solder, so it provides tamper-evidence rather than a seal. The
        MSPM0G3507's own one-time configuration is the only irreversible
        option, and it costs no board area.
        **Verified locally from [1]** (`docs/datasheets/mspm0g3507.pdf`, read
        2026-08-18): §8.33 p.73 — "Access to the device memory and
        configuration through the BSL is protected by a 256-bit user-defined
        password, and it is possible to completely disable the BSL in the
        device configuration, if desired. The BSL is enabled by default from
        TI." §7 memory map — the NONMAIN configuration NVM sits at
        0x41C0.0000–0x41C0.0200 (512 bytes), separate from main flash, and is
        where boot/debug configuration lives.
        **NOT verified locally, and required before implementation:** the
        register-level debug-disable mechanism. [1] §8.32 p.73 defers it
        entirely — "For a complete description of the debug functionality
        offered on MSPM0 devices, see the debug chapter of the technical
        reference manual." That manual is [54] and **is not in
        `docs/datasheets/`**. Obtain it, then specify: which NONMAIN field
        sets the debug policy, whether the permanent state is genuinely
        one-way, the interaction with the 256-bit BSL password, and the
        production sequence (program → verify → seal), since sealing before a
        verified image is unrecoverable.
        Note the ordering constraint against 12.5.b/12.5.q: the lock must be
        the LAST production step, after the IDRIVE bench measurement and any
        firmware trim, or the board is bricked for tuning.
  - [x] 12.5.ah **J1 shrunk to a 1.27 mm probe pattern** (2026-08-17),
        `SolderPad_1x04_SMD_P1.27mm_Probe`: 9.22 x 3.20 mm / 36.0 mm^2 ->
        4.71 x 1.80 mm / 12.0 mm^2. J1 is SWD only (SWDIO/SWCLK to U1.12/13
        plus 3V3 and GND) and is a bring-up interface, not a flight
        connection, so it does not need J2/J3's wire-solder pad area. 1.27 mm
        is the standard pogo-jig pitch; single-row keeps the fixture trivial.
        Rejected: Tag-Connect TC2030 — its three through-board alignment holes
        cost their area on both sides, a net loss here. J2/J3 keep the 2.54 mm
        wire variant (12.5.k).
  - [x] 12.5.ai **50 A RATING VALIDATED against the load it actually drives**
        (2026-08-18). The airframe this build feeds — Serenity-UAV — turns
        four XFly Galaxy X5 50 mm 12-blade 6S EDFs, two per nacelle, each
        with its own ESC. Manufacturer figures [55]: **38 A draw, 843 W,
        1240 g thrust, recommended ESC 50 A**, with the note "The controller
        should be chosen 20% over rated due to the long lasting load."
        38 A x 1.20 = 45.6 A, so **50 A is the manufacturer's own answer and
        this build matches it at 1.32x the draw.** 843 W / 22.2 V = 38.0 A
        confirms the figures are self-consistent. Four fans draw 152 A / 3372 W
        from the pack in total.
        This closes a spread that looked alarming: the Serenity archive
        `docs-superseded/POWER_SYSTEM_Q.md` carries 55 A peak (L241) and
        84 A peak / 55 A continuous (L248) for these fans, recommending 60 A
        and 120 A ESCs. Those are superseded and do not match the fan's own
        published 38 A. Every figure sized in this repo against 50 A — the
        TPHR8504PL choice, the 0.5 mOhm shunts, the 7.5 mm phase pours, the
        2 oz copper floor — stands.
    **Note (doc audit 2026-11-30):** valid for the XFly X5 EDF load only. The Serenity 64 mm nacelle load (QF2822, 57.0 A sustained) is sized in 19.4.
  - [!] 12.5.aj **(Medium, cross-repo) Serenity-UAV's own ESC line is
        under-spec and still names a different part.** `airframe/README.md`
        L57 and `TODO.md` L546 specify **40 A BLHeli32** ESCs for these fans.
        Against [55] that is 40/38 = **1.05x the draw**, well under the
        manufacturer's own 20% margin rule, where this build's 50 A gives
        1.32x. Two further notes for that repo, found while checking:
        (a) the BOM specifies **BLHeli32**, whose control path is DShot —
        replacing those units with Open-Secure-ESC moves command onto CAN-FD
        or RS-485, and DShot is not on this project's protocol axis at all;
        (b) `airframe/README.md` L57 budgets "battery + PDB + ESCs" at ~500 g
        while its own §4.3 puts the two batteries alone at 1,180 g;
        (c) [55] gives the EDF unit mass as **75 g**, not the 70 g in
        `bom_revS.json` — 4 x 75 = 300 g, not 280 g, which bears on the
        EDF-mass discrepancy already open in that repo's
        `SPEC_VERIFICATION_0.6.1.md`. Raise upstream; not actionable here.
    **Status (doc audit 2026-11-30):** blocked: not actionable here; raise as a Serenity-UAV issue. Superseded in practice by the 70 A builds (19).
  - [x] 12.5.ak **Two isolation placement rules encoded as harness checks**
        (2026-08-19, repo owner's direction: "commit these details to the
        harness for all future boards"). Both now pass/fail in
        `tools/score_placement.py`, and written up in
        `docs/solutions/architecture-patterns/isolation-geometry-sets-board-aspect.md`
        because the harness is build-local and the doc is what reaches a
        future board:
        (a) **an isolating IC's pin rows must run ACROSS the board's long
        axis**, so its isolated side faces a short edge. Isolated copper near
        a long edge poisons that edge for the board's whole length on both
        faces; rotating the transceivers 90 deg moved the nearest isolated
        copper from 0.72-0.82 mm off the side edges to ~2.94 mm and relaxed
        the required opposite-inset from 5.08 mm to 2.96 mm.
        (b) **pack terminals must not share a copper layer with the isolated
        section.** A through-hole terminal spans every layer and always makes
        an in-plane creepage pair; SMD on the opposite face leaves only the
        longer around-edge path -- worth 2.80 -> 4.64 mm on its own.
        Both regression-tested by deliberate violation: (a) reports
        "PARALLEL, rotate 90" per IC, (b) names the offending refs. Neither is
        scored -- a violation is an arrangement that cannot be nudged into
        compliance.
  - [x] 12.5.al **CORRECTED AND RESOLVED — creepage is 7.83 mm with 0.33 mm
        of margin. The "ceiling" was a bug in the harness, not the board.**
        The original entry claimed 7.51 mm was structural and could only be
        improved by widening the board. That rested on `edge_path()` computing
        `insetA + thickness + insetB`, which assumes two opposite-face parts
        sit at the same position ALONG the edge. They rarely do. U3 against Q2
        are ~26 mm apart in y, so the true unfolded path is 27.15 mm, not the
        7.83 mm being reported. Corrected to
        `sqrt(along_edge_sep^2 + (insetA + T + insetB)^2)`.
        With that fixed the FETs stop being binders at all — every
        around-edge pair sits at 7.98 mm or better — and the only real
        constraint is the in-plane U3.20 <-> U4.10 pair, which spreading the
        two transceiver groups relieves. The size of the safe step was itself
        overstated on the first pass and is corrected here:

        | spread   | creepage | DRC-el | unconnected |
        |----------|----------|--------|-------------|
        | +/-0.00  | 7.51     | 0      | 159 (base)  |
        | +/-0.25  | 7.66     | 0      | 159         |
        | +/-0.50  | 7.83     | 0      | 159 APPLIED |
        | +/-0.75  | 7.98     | 0      | 160         |
        | +/-1.00  | 7.98     | 0      | 161         |

        **+/-0.5 mm is the largest spread that costs nothing**: creepage
        7.51 -> 7.83 mm, isolated lead unchanged at 9.76 mm, no new broken
        nets. +/-0.75 and +/-1.0 buy a further 0.15 mm by SEVERING GND
        connections — refilling the pour around the moved parts fragments the
        B.Cu GND pour, and two of the casualties are on U5, which never moved.
        Revisit that extra 0.15 mm only with deliberate GND stitching.
        **Three claims in the original entry were wrong and are withdrawn:**
        that the FET columns must stay within SH1's 22.20 mm land (they
        already overhang it — Q1/Q2 by 0.75 mm, Q5/Q6 by 2.75 mm, with 5.30
        and 6.30 mm of inter-column slack); that more board width was the only
        lever; and that +/-1.0 mm was clean, which held only because the
        harness was not counting broken connections. None survived checking.
  - [x] 12.5.am **WITHDRAWN — the claim was false and the board is fine.**
        This item asserted that none of the 59 footprints carried a courtyard
        and that every courtyard-clean DRC result was therefore vacuous. Both
        halves were wrong, and the cause was a one-line bug in the check, not
        anything on the board.
        The check tested `"CrtYd" in board.GetLayerName(layer)`. In KiCad 9
        `GetLayerName()` returns the **display** name, which is
        `"F.Courtyard"` / `"B.Courtyard"` — the canonical `F.CrtYd` string
        never appears in it, so the test could not match and reported 0 of 59.
        Verified three ways 2026-08-19: comparing `GetLayer()` against the
        `pcbnew.F_CrtYd`/`B_CrtYd` layer IDs gives **59 of 59**; the raw
        `.kicad_pcb` contains 306 `CrtYd` lines; and all 16 distinct source
        footprints (11 KiCad system, 5 `Open_Secure_ESC.pretty`) carry
        courtyards.
        The DRC rules are live, not suppressed: `.kicad_pro` sets
        `courtyards_overlap` = **error** and `malformed_courtyard` = **error**,
        and both report zero. (`missing_courtyard`, `pth_inside_courtyard` and
        `npth_inside_courtyard` are set to `ignore`, which is worth a
        deliberate decision but is not what this item claimed.)
        Lesson for future checks: compare layers by **ID**, never by
        substring of a display name. `tools/restore_courtyards.py` was written
        against this false premise and has been deleted.
  - [!] 12.5.an **PARTLY RESOLVED, and one claim in the original corrected.**
        The board has exactly one *authored* rule area — board-local
        x 0.85..31.25, y 56.60..65.30, all four copper layers — prohibiting
        `copperpour` only. It does clip the phase pours: PH_A/B/C fills stop
        at y 56.60 while the J4A/B/C pads span y 55.60..65.60, so pour meets
        pad over 1.00 mm of a 10 mm pad, and a 0.3 mm strip of each phase
        fills separately past y 65.30.
        **Correction:** the original entry called those strips "stranded" and
        blamed them for the 2 `isolated_copper` warnings. Wrong on both
        counts — each strip is connected through its own J4 terminal pad, and
        DRC never flagged them. The real isolated fill was a **4.313 mm² VM
        pocket on In2.Cu** inside U5's thermal-via ring, fenced off by the
        via clearance cutouts on three sides and the VM zone's own y = 40.60
        lower boundary on the fourth, with nothing on net VM inside it —
        a floating plate under a switching gate driver.
        `tools/remove_vm_island.py` excludes it with a scoped In2.Cu rule
        area. The zone's `island_removal_mode` was already `ALWAYS` and did
        not remove it; a clean reload-fill-save cycle reproduced it, so this
        was not the stale-fill trap. `isolated_copper` 2 -> 1.
        **Answered 2026-08-31 for the inner layers:** it was NOT intended
        there. The rule area was authored when U3/U4 sat at that end; they
        are now at y 34.50 on B.Cu, so it guarded nothing while cutting both
        GND planes across the full board width. In1.Cu/In2.Cu stripped by
        `tools/restore_inner_planes.py`; the In2.Cu VM-island rule area is
        the one justified inner-layer keepout and was kept.
        **Still open:** whether the remaining F.Cu/B.Cu scope over the phase
        terminals is intended (see 12.5.ae), and identify the last remaining
        `isolated_copper` (1, warning).
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.ao **DONE 2026-08-19 — 11 starved GND thermals given solid zone
        connections.** `.kicad_pro` sets `min_resolved_spokes = 2`; these pads
        each resolved one, hanging off the GND pour by a single 0.5 mm neck.
        `tools/fix_starved_thermals.py` set them solid. A spoke cannot be
        conjured where the pour does not reach, so widening spokes or
        shrinking the thermal gap would not have helped.
        It is also the better design here rather than merely the expedient
        one: this board carries galvanic isolation, redundant control paths
        and a Faraday shield specifically to survive harsh EMI, and shield
        effectiveness is set by the impedance of the ground bond — SH1 bonded
        through one narrow spoke is mostly inductance. Same repo precedent as
        `add_vm_top_pour.py`.
        **DECIDED 2026-08-19 — repo owner specified professional reflow
        assembly, so all 16 pads KEEP their solid
        connections and `--skip-passives` is NOT to be used on this build.**
        A controlled reflow profile handles a solid 0805 GND bond; the relief
        was only ever worth it to protect hand-soldering and rework. The
        original trade is kept below for the record.
        **Assembly trade, as it stood before that decision:** solid pads sink heat during
        reflow. The 9 IC/shield pads (SH1 x4, U5.25, U6.1/.2, U8.1/.2) are
        low risk. The 5 two-terminal 0805 passives (**C7 C9 C10 R5 R10**) are
        the tombstoning-asymmetry case — 0805 is far more forgiving than
        0402/0201, but if this board is to be hand-soldered or reworked, run
        `tools/fix_starved_thermals.py --skip-passives` to leave those five
        on thermal relief and accept their 5 warnings.
        C7 only appeared on the second pass: solid-bonding the first ten
        changed the pour around it enough to drop it from two spokes to one.
        Zone fills are coupled, so this class of fix is iterated to a fixed
        point. `starved_thermal` 11 -> 0.
  - [x] 12.5.as **DONE 2026-08-19 — U1, U5 and SH1 centred by the repo owner;
        two follow-on defects found and fixed.** The owner moved U1 and U5
        with their surrounding components +1.000 mm in x, putting U1, U5 and
        SH1 all exactly on the centreline (x = 16.000). This is the move
        `symmetrize.py` had REFUSED (DRC electrical 1 and 28) — the guard was
        right about the tool's version, which moved the ICs *alone*; moving
        each IC together with its supporting parts is a different move and it
        passes cleanly.
        As saved it showed 155 errors, **all of them stale zone fill**. After
        a refill: 0 errors. (Same lesson as the J5B move — a GUI part move
        leaves the fill stale; refill before judging.)
        **Real cost, accepted by the owner:** the worst gate loop grew
        16.53 -> 17.36 mm, because centring the driver moves it away from
        phase A. Measured per-phase driver-pad-to-gate-pad distance is now
        Q1 12.17 / Q2 13.73 / Q3 6.85 / Q4 5.89 / Q5 14.30 / Q6 14.86 mm —
        note centring did **not** balance A against C (they still differ by
        ~1.5 mm), because U5's gate pads are not symmetric on the package.
        Worth revisiting if switching performance on phase C matters.
        **Follow-on 1 — `remove_vm_island.py` had a stale hardcoded box.**
        It carried the island extent as a literal rectangle measured once.
        When U5 moved, the via ring went with it and the rule area did not,
        letting a 1.117 mm² sliver of VM plane escape through exactly the
        millimetre no longer covered. Now DERIVED from U5.41's actual via
        positions every run, so it follows U5 anywhere. *A constant that
        describes another object's position goes stale the moment that object
        moves.*
        **Follow-on 2 — `tools/close_edge_orphans.py` (new).** The authored
        phase-terminal rule area stopped at y 85.20 while the board outline
        runs to 86.05. Pour refilled that 0.85 mm gap and, cut off from
        everything above by the rule area itself, formed orphan strips along
        the bottom edge on every layer — including 8.747 mm² of GND on In2.Cu
        running the full board width, a floating conductor on a board built to
        survive harsh EMI. Rule area extended 0.5 mm past the edge; orphan
        polygons 18 -> 14. The three phase strips were never a problem (each
        connects through its own J4 pad), confirming the correction already
        recorded in 12.5.an.
  - [!] 12.5.au **Assembly prep for professional reflow, 2026-08-19.
        `tools/prep_for_assembly.py`. NO VENDOR CHOSEN** — the repo owner
        specified "JLCPCB or another similar manufacturer", so this build
        targets the capability envelope mainstream prototype-assembly houses
        have in common, not any one vendor's spec.
        Three defects found and fixed:
        (a) **J1, J2 and J3 would have reached the placement machine.** They
        are bare wire/probe landing pads, like J4A/B/C and J5A/B — but unlike
        those they were NOT flagged `exclude from BOM` / `exclude from
        position files`, so they would have appeared as parts to buy and
        place. Now flagged to match.
        (b) J5A/J5B carried no SMD/THT attribute (leftover from
        `convert_j5_to_smd.py`, which changed the pads but not the attribute).
        Set to SMD.
        (c) **No fiducials existed, on either side, on a DOUBLE-sided
        assembly** (18 footprints F.Cu, 41 B.Cu) carrying a 0.5 mm pitch
        WQFN-40 and a 0.5 mm pitch LQFP-64. Added 3 per side, non-collinear so
        rotation is resolvable, at corner sites with a 2.2 mm clear radius;
        excluded from BOM and position files. DRC unchanged at 17 warnings.
        **OPEN — needs a verified source before ordering (AGENTS.md §3):**
        no vendor capability document has been read, because no vendor has
        been chosen. 3 × 1 mm copper with 2 mm mask opening is ordinary
        industry practice, not a sourced requirement from any house. Once the
        manufacturer is picked, check its published policy and record it in
        REFERENCES.md with a validated URL.
        **Also open for the fab order:** `docs/tools/conductor_sizing.py`
        argues 2 oz copper minimum for the 50 A phase pours; the order must
        specify that explicitly, and 4-layer 2 oz is a non-default stackup
        that needs confirming with whichever house is chosen. REFERENCES.md
        carries the board's tightest features as a table for checking against
        any candidate vendor.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

  - [!] 12.5.at **(Low) Two `isolated_copper` warnings remain, unexplained.**
        **Verified 2026-08-20: still exactly 2 `isolated_copper`** on the
        current board.
        kicad-cli reports one on `Zone [VM] on In2.Cu` and one on
        `Zone [GND] on In2.Cu`, but neither zone fills as more than one
        polygon — checked directly via `GetFilledPolysList().OutlineCount()`,
        which returns 1 for both. So the polygon-count method that found and
        fixed the earlier islands does not reproduce these, and the cause is
        not yet understood. Both are warning severity with DRC electrical at
        0, so this is not fab-blocking. Needs a look in the KiCad GUI, where
        the violation can be selected and located directly. Do not guess at a
        fix; the last two "obvious" island explanations on this board were
        both wrong.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

  - [x] 12.5.ap **DONE 2026-08-19 — rows and phase columns aligned.**
        `tools/align_rows_columns.py`. Every target is a position the board
        already used; a part >0.6 mm off its group is read as intent, not
        slip, and left alone. Each move is applied, refilled, scored and
        REVERTED unless DRC electrical stays 0, unconnected does not rise,
        creepage does not fall, and gate/commutation loops do not grow.
        **The majority row is not automatically the right row.** The first
        version snapped outliers to whatever position most of the group
        shared; on the high-side FETs that moved Q1 up to join Q3/Q5, pulling
        it away from U5 and lengthening the worst gate loop 16.49 -> 16.74,
        so the guard reverted it and the row stayed crooked. The right move
        was the opposite — bring Q3/Q5 DOWN to Q1 — which aligns all six FETs
        AND shortens the commutation loop 19.60 -> 19.40. The tool now scores
        every distinct position a group occupies, not just the popular one.
  - [x] 12.5.aq **DONE 2026-08-19 — board made left/right symmetric.**
        `tools/symmetrize.py`. Centreline is **x = 16.000** from the true
        outline polygon; `GetBoardEdgesBoundingBox()` says 32.100 because it
        measures the outer edge of the 0.05 mm Edge.Cuts stroke, which would
        have put the centreline at 16.050 and every pair 0.05 mm off-grid.
        Both halves of a pair shift by the same delta, so separations set by
        hand survive exactly and only the midpoint moves.
        **Result: 12/12 mirror pairs symmetric, phase pitch 10.500/10.500,
        phase B exactly on the centreline, 0 parts off the 0.5 mm grid in x.**
        Two bugs caught in the tool before it ran: `group_x` used the mean, so
        R2's deliberate +0.5 offset would have parked phase B at 15.900 and
        called it centred (now median); and deltas were snapshotted up front,
        so the "R2 alone" job would have used a stale number after phase B
        moved (now recomputed per move).
        **Symmetry and grid conflict unless a pair's separation is a whole
        millimetre** — centring splits it in half, so 8.500 apart becomes
        +/-4.250. Centring alone dropped grid adherence 83.1% -> 44.1%.
        Fixed by rounding each half-separation to 0.5 mm, preferring the
        SAFE direction: pack terminals went outward 8.500 -> 9.000 (more
        pack+/pack- clearance, not less). "iso caps outer" outward pushed the
        isolated lead to 10.03 mm, over the limit, so the guard took inward
        instead — which improved the lead to 9.76 mm.
        **Refused and left off-centre:** U5+SH1 and U1, both needing +0.950 mm
        (DRC electrical 1 and 28). They were grid-snapped 0.05 mm instead.
        The left and right stacks are different circuits, not a mirrored pair.
  - [x] 12.5.ar **DONE 2026-08-19 — U7/U8 swapped onto their own phases.**
        Found while mapping parts to phases for 12.5.aq: every part sat on its
        own phase column except the two sense amplifiers. U8 stood in the
        phase-B column carrying `ISENSE_C_HI`; U7 stood in phase C carrying
        `ISENSE_B_HI`. FETs and shunts were all consistent (Q2/R1 = A,
        Q4/R2 = B, Q6/R3 = C) — only the amps were crossed.
        Not merely untidy: this is a millivolt-scale shunt signal running
        beside half-bridge nodes slewing 25.2 V, and crossed placement forced
        each pair across a phase column to reach its own shunt — longer
        differential loop, more pickup from the node being measured.
        `tools/swap_u7_u8.py` exchanges the two positions. Nets NOT edited —
        the parts move to match the wiring, so the schematic stays
        authoritative. Cost measured at zero: unconnected, creepage, both
        loops and DRC all unchanged (they were not yet routed).
        Follow-on: U7 then inherited the starved-thermal position and was
        added to `fix_starved_thermals.py` — the starvation belongs to the
        POSITION, not the part, so all three sense amps are now listed.

  - [!] 12.5.w **(BLOCKER for fabrication) The board is NOT ROUTED. This
        **Verified 2026-08-20: still true, and now deliberate.** 151 unrouted.
        The route was cleared rather than committed because the shield-ring
        part moves invalidated it. Blocked on 12.5.bf.
        entry previously overstated the state and is corrected here.**
        It claimed "352 segments, 48 vias, 57 open" from the FreeRouting run.
        Measured 2026-08-19, the board carries **0 track segments, 2 vias and
        157 unconnected items.**
        Traced through history: commit `15eeaa4` ("Route the signal nets")
        did have 352 segments and 49 vias. The very next commit, `8f4791a`
        ("Repair the front/back re-placement"), dropped it to 0 segments and
        1 via — `fix_after_replacement.py` removed ALL routing, not only the
        stale segments its message described. The board has been fully
        unrouted since, through every session that followed, while this entry
        kept describing the pre-repair state.
        Nothing on this board can be fabricated or assembled until this is
        done. Everything else recorded as "ready" — creepage, symmetry,
        thermals, fiducials, assembly attributes — is necessary and none of it
        is sufficient.
        The 157 count is what the copper pours do NOT already connect. Re-run
        FreeRouting or route by hand, then re-run
        `tools/strip_high_current_tracks.py` every time, so a 3 mm signal-class
        trace never stands in for 50 A copper (12.5.s).
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

  - [x] 12.5.x **DONE 2026-08-19 — U5's 12 thermal vias resized to the
        board's own via spec.** `tools/fix_u5_thermal_vias.py` took them from
        0.400 mm pad / 0.200 mm drill to **0.600 / 0.300**, which is exactly
        the `Default` net class `via_diameter`/`via_drill` already in
        `.kicad_pro` — no new number was chosen. Resulting geometry satisfies
        all three governing rules by construction: drill 0.30 = the 0.30
        `min_through_hole_diameter`; annular ring 0.150 vs 0.100 minimum;
        hole-to-hole 1.15 pitch − 0.30 = 0.85 vs 0.25 minimum.
        The GND-to-VM/phase short hazard that this stack-up has produced once
        before was measured, not assumed, before growing the copper: the via
        array spans y 58.275..61.725, Q3's pads end at y 56.750 and Q4's begin
        at y 62.750, so the array sits in the ~6 mm gap between the FET rows
        with 0.725 mm of clearance at the new radius. `drill_out_of_range`
        12 -> 0.
  - [x] 12.5.v **SUPERSEDED 2026-08-20 — measured at the 25.4 mm placement,
        which no longer exists** (the board is 32.10 x 66.20 mm). Current
        board: **0 `starved_thermal`, 2 `isolated_copper`**. The two
        `isolated_copper` carry forward as 12.5.at.
  - [!] 12.5.av **FIRST REAL ROUTING PASS, 2026-08-19.** The board was found
        fully unrouted -- 0 track segments, 0 vias, 157 ratsnest connections --
        and getting it to route surfaced seven defects, **none of them routing
        defects.** Full write-up:
        `docs/solutions/architecture-patterns/what-the-autorouter-is-never-told.md`.
        Fixed in this pass:
        (a) **Net classes were gone from the `.kicad_pro`** -- only `Default`
            remained, so VM, GND and all three phases would have routed at the
            0.2 mm signal default. `tools/set_netclasses.py` re-run and
            `tools/autoroute.py` now hard-stops if they are not in effect.
        (b) **Two class net names no longer existed** (`CAN_VISOIN_OPEN`,
            `RS485_VISOIN_OPEN`, renamed by the isolated-supply ferrite
            respin). A class naming a missing net is silent; now a hard stop.
        (c) **KiCad exports every rule area as a total no-route keepout**,
            losing `tracks allowed`. The isolation rule area therefore
            declared y 76.50..86.55 unroutable on all four layers -- the band
            holding U1, U2 and J1. The MCU was unroutable.
            `strip_pour_keepouts()` in `tools/autoroute.py`.
        (d) **Inner plane layers export as `(type signal)`.** The first run
            cut 59 segments / 196.7 mm of signal through the In1.Cu GND plane
            and 29 segments / 218.3 mm through the In2.Cu VM plane. Now marked
            `(type power)`; verified 0 segments on both.
        (e) **The DSN routing boundary carries no edge-clearance margin** and
            FreeRouting holds the track centreline, not its edge, inside it.
            Boundary now inset by edge clearance + half the widest track.
        (f) **`Power` 0.4 mm / `Sense` 0.3 mm net-class clearance was
            unsatisfiable inside U5's 0.5 mm-pitch WQFN-40** (0.28 mm pin gap)
            -- 24 violations no routing could clear. This is the same defect
            already recorded for the `Isolated` class in
            `tools/set_netclasses.py`; the lesson had not been carried across.
            Clearances -> 0.2 mm, with the real conductor spacing moved to a
            scoped custom rule in the new
            `open_secure_esc_6s_50a_can485_faraday.kicad_dru`. 59 -> 35
            violations.
        (h) **Insetting the DSN routing boundary DOES NOT WORK on this board
            and is now disabled.** It cost two full router runs, each hanging
            to its time limit (2700 s, 3000 s) with no `.ses` and no error.
            First cause: a flat 0.75 mm inset put J4A/B/C (5 x 10 mm phase
            terminals, reaching y 85.50) outside the boundary. Clamping the
            inset to the pads fixed that and it hung again, because the real
            blocker is the pours -- GND, VM and the three phase `(plane ...)`
            polygons reach the board edge at x 20.45..51.45, y 20.50..85.50,
            so any inset leaves conductor outside the routable region and
            pours cannot be clamped away. `inset_boundary()` is kept, disabled
            behind `--inset-boundary`, with the finding in its docstring.
            Edge clearance is still unsolved -- see 12.5.az.
        (i) **`tools/autoroute.py` destroyed the board before it had a
            result.** It cleared tracks and SAVED over the project file before
            exporting the DSN, so each hang above left the real board with 548
            segments deleted and nothing to replace them. Recovered from
            backups twice. It now writes the cleared board to scratch and only
            touches the project file once a routed result exists.
        (g) **The three phase pours were stale**, left behind by the
            2026-08-19 alignment pass: PH_A and PH_C stopped 3.04 mm short of
            their high-side FET source pads, splitting each half-bridge switch
            node in two. PH_B was correct, so the defect was not even
            symmetric. `tools/fix_phase_pours.py` (new) re-derives the pour
            edge from the pads it has to reach.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.aw **(BLOCKING, electrical) The board had ZERO vias -- all four
        poured planes were floating.** In1.Cu (solid GND) and In2.Cu (VM) were
        poured, DRC-quiet, and tied to nothing. A zone fill makes every
        same-net pad on its own layer look connected, so the ratsnest stays
        quiet and the board reads as routed while the inner planes do no work.
        `tools/stitch_planes.py` (new) now places the stitching; see 12.5.ax
        for what it could NOT place.
        **STILL OPEN:** the via count needed to carry 50 A between layers is
        **UNVERIFIED**. IPC-2152 and IPC-2221 Table 6-1 govern it and neither
        is in `REFERENCES.md` (both paywalled, neither read), so per
        `AGENTS.md` Sec.1.3 no current rating is asserted. The stitching is
        sized geometrically only. Resolve before fabrication.
    **Closed (doc audit 2026-11-30):** planes stitched (`stitch_planes.py`). Via current rating: 12.5.ba; standard: 12.4.k ([46] body unread).
  - [x] 12.5.ax **(BLOCKING, electrical) The pack return has no path to the
        ground system, and the isolation strategy is what forbids it.**
        REFERRED TO USER -- this is a placement/architecture decision.
        **Correction first.** An earlier note in this session claimed
        isolated-to-non-isolated separation had degraded to 0.000 mm. That was
        a planar pad-to-pad measurement that ignored layers and it is WRONG.
        `tools/score_placement.py` measures the closest isolated/non-isolated
        pair **on a shared layer, between different parts** and reports
        **creepage 7.83 mm against the 7.5 mm requirement of [9] Table 6 --
        PASS**, with `pack_layer_separated` PASS. Both exclusions are correct
        and deliberate: J5A/J5B are SMD on the face opposite the isolated
        parts, so the only surface path is around the board edge, and that is
        a recorded decision worth 2.80 -> 4.64 mm on this build. The barrier
        holds. The 7.25 mm figure between U3's own pin rows is the SOIC-20W
        package's internal pitch, not a layout dimension, and is likewise
        excluded by design.
        **The real problem.** J5B (pack -, 50 A return) is a 7.00 x 7.00 mm
        SMD pad on **F.Cu only**, and across the top of the board F.Cu carries
        the VM pour, not GND. Its only route to the ground system is therefore
        a via -- and a via under J5B punches GND to B.Cu a fraction of a
        millimetre from U4's isolated pin row, destroying exactly the layer
        separation the barrier depends on. `tools/stitch_planes.py` placed
        **0 of 18** pack-terminal vias; that refusal is correct, not a bug.
        **The connection the pack return needs is the connection the isolation
        forbids.** Scale of the gap, from `tools/via_current_budget.py`:
        J5B needs ~40 vias at 0.60 mm drill on the optimistic basis and ~126
        on the conservative one (12.5.ba). It can have none.
        **Options, with what each costs.**
        (1) **Pack terminals to the bottom edge, beside the phase terminals.**
            Frees the top entirely; pack vias become legal. VM then runs the
            board length -- 12.5.ac estimated ~1.9 W at 50 A across In2 at
            full width. All four high-current terminals end up at one end,
            which is arguably better for the harness. Cost: the bottom already
            holds U1, U2, J1 and J4A/B/C (3 x 5 x 10 mm); this is a packing
            problem, and the commutation loop (now 19.40 mm) grows.
        (2) **Isolated section to the bottom, pack stays at the top.** 12.5.ac
            showed the 7.5 mm exclusions leave only 6.77 mm of legal
            non-isolated width against U1's 13.45 mm, so U1 must move too.
            Gives up same-end comms wiring.
        (3) **Accept a longer board, ~72 mm** (12.5.ac's figure). Simplest;
            costs 6 mm on top of the 60.1 -> 66.1 mm already spent.
        (4) **Split the F.Cu top pour so GND reaches J5B in-plane.** NEW, and
            the only option that moves nothing: give J5B its own F.Cu GND
            region beside J5A's VM region, at Power-class clearance. The
            return then leaves the terminal on F.Cu and the F.Cu-to-plane
            stitching happens further down the board, away from the isolated
            section, where vias are legal. **Can be done now regardless of
            which of (1)-(3) is chosen later.** Cost: F.Cu at the top must
            carry VM and GND side by side, roughly halving the width each
            gets (~15 mm of the 32 mm), and the split must not shorten the
            around-edge creepage path. Both need checking before it is
            adopted.
        **Ruled out by measurement, so they need not be re-explored:**
        (5) *Separate them laterally* -- U3's isolated pins span x
            22.735..34.165 and U4's x 37.735..49.165; the only gap is
            x 34.165..37.735 = **3.57 mm**, against a 7.00 mm pad. They can
            only separate in y, confirming 12.5.ac with a fresh number.
        (6) *Shrink the pack pads to make room* -- makes it worse. At 7.0 mm
            the pad holds 36 vias at 0.60 mm drill, at 6.0 mm it holds 25, at
            5.0 mm it holds 16, against ~40 needed (12.5.ba).
    **Closed (doc audit 2026-11-30):** pack return: owner chose option 4, implemented in 12.5.bc. Current rating of the F.Cu GND corridor: 12.5.ba.
  - [!] 12.5.ba **(High) Via-current budget — CORRECTED 2026-08-19 after the
        repo owner supplied a dedicated via calculator [S-F]. The earlier
        figures in this item were wrong in two ways and are superseded.**
        **Correction 1 — barrel geometry.** This project modelled the plating
        as growing OUTWARD from the drill
        (A = pi/4 ((d+2t)^2 - d^2)). Plating grows **inward**: the copper is
        the ring between the drilled radius and the finished radius,
        A = pi ((d/2)^2 - (d/2 - t)^2) per [S-F]. The old model overstated
        barrel area by ~7 %.
        **Correction 2 — which constant.** This item previously used the
        INTERNAL constant (k = 0.024) for load-bearing figures and applied a
        50 % array derate, giving 78-126 vias. [S-F], which is specifically a
        via calculator, uses the **outer-layer** constant k = 0.048 for vias
        and advises a **20-25 % design margin**, not a 50 % derate. The old
        numbers were roughly 2x over-conservative.
        **Corrected results** (dT 10 C, barrel annulus, k = 0.048 IPC-2221 /
        0.064 IPC-2152):
            0.30 mm drill  Class 2  1.45 A / 1.94 A
            0.40 mm drill  Class 2  1.81 A / 2.42 A
            0.60 mm drill  Class 2  2.46 A / 3.28 A
            (Class 3, 25 um plating, is ~17 % higher throughout.)
        For a 50 A terminal with the 25 % margin: **0.60 mm Class 2 needs 28
        vias and 36 fit the 7.00 mm pad — OK.** At 0.30 mm drill, 46 needed
        against 81 that fit. **This reverses the earlier claim that the
        as-built terminal could not carry 50 A through vias on any reasonable
        basis.** It can, on this basis.
        **What it does NOT change:** J5B still cannot have vias at any count,
        because the isolation barrier forbids them there, not the current
        budget (12.5.ax). Option (4) remains the right call for the reason it
        was chosen. This budget now applies to J5A and to the hand-off point
        of the new F.Cu GND corridor.
        **OPEN — the source disagrees with itself.** [S-F]'s reference table
        gives ~0.65 A for a 0.30 mm via at 25 um / 10 C where its own formula
        gives 1.69 A, a factor of 2.6. Its two table columns are mutually
        consistent (0.87/0.65 = 1.34 = 0.064/0.048), so the standard-to-
        standard ratio is sound and only the absolute scale is in doubt. **The
        two readings straddle the answer**: formula basis 28 vias (fits),
        table basis ~61 (does not). `tools/via_current_budget.py` prints both
        and uses the formula, because its constants are corroborated by
        [S-A]/[S-E] and the table's are not reproducible from the page.
        **Resolving this is the single best reason to obtain IPC-2152.**
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
    **Note (doc audit 2026-11-30):** the via counts above rest on [S-F], a wiki page, not a primary source (`AGENTS.md` §1.1): UNVERIFIED — needs primary source (see TODO.md) (IPC-2152 [46], 12.4.k).
  - [x] 12.5.bc **DONE 2026-08-19/20 — pack return given an F.Cu path
        (12.5.ax option 4, repo owner's decision). Implemented twice; the
        first implementation is recorded because its failure mode is not
        obvious.**
        **Final implementation:** `tools/split_top_pour.py` **cuts the F.Cu VM
        zone back** so its top stem ends at the board centreline
        (outline vertices x 46.78 -> 35.95), letting the existing whole-board
        GND zone fill the J5B side by itself. **No zone is added.** J5B is
        verified on F.Cu GND copper as a post-condition before the board is
        saved.
        **First implementation, withdrawn:** adding a priority-4 F.Cu GND
        region over the J5B side to out-rank the VM pour. Electrically it
        worked -- J5B joined the main 66-pad GND island, GND went 25 -> 20
        islands, unrouted 66 -> 63. But it left **two overlapping GND planes
        on F.Cu**, and KiCad exports every zone as its own
        `(plane GND (polygon F.Cu ...))`. Two overlapping same-net planes are
        pathological input for FreeRouting: **the router failed to complete a
        single pass in 53 minutes**, twice, on a board it had routed in 23-34
        minutes before. Diagnosed by diffing the DSN plane inventory against
        the last board that routed normally -- the only structural difference
        was 2 F.Cu GND planes where there had been 1. **Rule of thumb: one
        plane per net per layer in the DSN, always.**
        Isolation unaffected either way: the area handed to GND was already
        primary-side copper (VM), so the net changed but not the layer or
        extent; `score_placement.py` reports creepage 7.83 mm PASS.
        **NOT VERIFIED:** whether the resulting F.Cu GND corridor carries
        50 A. No current rating asserted per AGENTS.md Sec.1.3 -- see 12.5.ba.
  - [!] 12.5.bd **(BLOCKING, electrical — DEFECT INTRODUCED AND FIXED THE SAME
        DAY, kept for the lesson) Plane stitching put 48 vias through the
        isolation barrier.**
        `tools/stitch_planes.py` as first written had no isolation rule. It
        placed vias across the whole board wherever a net was poured on both
        an outer and an inner layer -- including the top band, where the
        isolated section lives. Audit 2026-08-19: **26 vias sat at y < 34**,
        several directly over U3/U4's isolated pin rows and the isolated
        supply capacitors. Worst measured clearance from a via to isolated
        copper: **0.340 mm** (a VM via at (29.40, 20.90) against C13.1,
        CAN_VISOIN) **against the 7.5 mm requirement of [9] Table 6**.
        A via defeats the barrier by definition: this board's isolation is
        held by keeping primary copper on the face OPPOSITE the isolated
        section (`pack_layer_separated`), and a via punches every layer. It is
        the same reason J5B cannot be stitched.
        **Nothing in the flow caught it.** KiCad DRC has no rule for it, and
        `score_placement.py`'s creepage metric compares **pads on a shared
        layer** -- a via is invisible to it. It surfaced only from an explicit
        audit of via positions against the isolated nets.
        **FIXED:** `ISOLATION_CLEARANCE_MM = 7.5` guard added to
        `stitch_planes.py`; 48 offending vias removed; worst via-to-isolated
        clearance now **7.75 mm**, creepage 7.83 mm PASS.
        **STILL OPEN:** add this as a standing check. Either a custom rule in
        `open_secure_esc_6s_50a_can485_faraday.kicad_dru` scoped to vias
        versus the isolated net class, or a new metric in
        `score_placement.py` that measures **all copper items**, not just
        pads, against the isolated nets. Until one exists, any tool that
        places copper unattended can reintroduce this silently.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.be **(BLOCKING, process) The custom design rules had never fired,
        and one of them still cannot be written the obvious way.**
        Found 2026-08-20 while adding an isolation rule. Two separate defects
        in `open_secure_esc_6s_50a_can485_faraday.kicad_dru`:
        **(a) A multi-line `(condition "...")` silently invalidates the WHOLE
        FILE.** Not just the offending rule -- every rule in it, including
        ones above the offending line. No error, no warning, exit 0. Verified
        on KiCad 9.0.2: a rule that fires 154 times alone fires **0** times
        with a multi-line condition anywhere in the file. `power_conductor_
        spacing` and `sense_conductor_spacing` were written multi-line on
        2026-08-19 and had therefore **never fired**. **The DRC improvement
        attributed to them in 12.5.av(f) came entirely from the net-class
        clearance change; the conductor spacing was never enforced.** Now
        single-lined and verified firing.
        **With the rules actually running**, the board shows **61
        `power_conductor_spacing` and 18 `sense_conductor_spacing`**
        violations that were hidden the whole time. Triage them before fab.
        **(b) Clause order in a two-item condition is not commutative.**
        Measured against a board known to contain 48 violating vias:
            `A.Type == 'Via'`                              -> 502 hits
            `B.NetClass == 'Isolated'`                     -> 499 hits
            `A.Type == 'Via' && B.NetClass == 'Isolated'`  ->   0 hits
            `(A&&B) || (B&&A)` (containing the working clause) -> 0 hits
            `A.NetClass == 'Isolated' && B.Type == 'Via'`  -> 154 hits
        Both halves match alone; the obvious conjunction matches nothing; even
        an OR containing the working clause matches nothing. Only one ordering
        fires. The working form and a negative-control procedure are recorded
        in the `.kicad_dru` beside the rule.
        **STANDING REQUIREMENT: every rule in that file needs a negative
        control** -- a board known to violate it, on which the rule must be
        seen to fire. A rule that matches nothing reads exactly like a rule
        passing, which is how (a) survived a full day of DRC runs being quoted
        as evidence.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.bf **(High, tooling) FreeRouting completes the session and does
        not write the .ses, and autoroute.py hides why.** Found 2026-08-20
        after three consecutive routing runs failed (45-53 min each).
        **Symptom:** the router logs
        `Auto-router session completed: ... final score ... (N unrouted)` and
        then produces **no output file**. Reproduced standalone at `-mp 2`
        (53 s, 58 unrouted) and `-mp 5` (1 min 59 s, 51 unrouted) -- both
        completed, neither wrote a `.ses` anywhere on the filesystem. The one
        run that DID write (2026-08-19, `-mp 60`, 33 min) logged an explicit
        `Saving '...board.ses'` line that the failing runs never reach.
        **Two wrong diagnoses were made before this, both recorded so the
        reasoning is not repeated:** (1) overlapping same-net planes in the
        DSN -- a real defect, fixed in 12.5.bc, but not the cause; (2) CPU
        starvation from running `analyze_pcb --full` and `kicad-cli drc`
        concurrently with the router -- plausible, and also not the cause, as
        the standalone runs were unloaded.
        **`tools/autoroute.py` must stream the router's output.** It uses
        `subprocess.run(..., capture_output=True)`, so on `TimeoutExpired` the
        router's entire stdout is discarded -- all three failed runs produced
        logs containing **zero** router lines. That is why the board was
        blamed three times: there was no evidence about what the router was
        doing. Redirect to a file the caller can tail, and print the tail on
        timeout as well as on success.
        **Then determine the real cause:** compare the DSN/invocation of the
        2026-08-19 run that saved against one that does not, and check whether
        `-mp` below some threshold, or completing before convergence, skips
        the write path. Until this is understood the board cannot be routed
        reproducibly.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.bg **(High) MCU package swap PM (LQFP-64) -> RHB (VQFN-32) for
        `U1`, MSPM0G3518-Q1 -- now the STANDARD package for all builds.**
        Full BOM/creepage audit
        (`docs/solutions/architecture-patterns/bom-creepage-audit-can485-faraday.md`)
        found and verified a conflict-free pin remap of every signal onto
        RHB's 28 GPIOs (no Port B/C on this package), with 4 spare, cutting
        `isolation_envelope.py`'s "widest non-isolated part" from 12.90 mm to
        ~6.5 mm. **DONE 2026-09-06/07, schematic + PCB staging, for ALL 4 build
        variants:** `CAN_485_faraday`, `CAN_485_faraday_sameend`,
        `CAN_485_faraday_sameend_faceted`, and (once the repo owner closed
        the live KiCad session on it, 2026-09-07) `CAN_485_faraday_faceted`.
        For the two with a schematic (`CAN_485_faraday`,
        `CAN_485_faraday_sameend`): the prior generic, unwired
        `symbols/MSPM0G3518_Q1_RHB.kicad_sym` (built for a different board,
        character-named) was scrubbed and re-wired with this build's
        ESC-specific pin roles (`symbols/specs/MSPM0G3518_Q1_RHB.json`), `U1`
        swapped from `MSPM0G3518_Q1_PM` to `MSPM0G3518_Q1_RHB` in both
        `.kicad_sch` files, and `kicad-cli sch erc` re-verified at 0 errors
        with the identical warning set as before each swap. For all four
        `.kicad_pcb` files: the old `LQFP-64_10x10mm` `U1` footprint was
        replaced in place with `Package_DFN_QFN:Texas_RHB0032E_VQFN-32-1EP_
        5x5mm_P0.5mm_EP3.45x3.45mm`, every pad wired to its correct net
        (verified against each board's own net table, same IDs across all
        four), and the whole footprint staged OFF-BOARD (at coordinates
        clear of each board's own outline) rather than placed in the old
        LQFP-64's spot or auto-placed, so the final position is a manual
        decision, not a guessed one. `kicad-cli pcb drc` re-run on each:
        violation categories and unconnected-item counts are unchanged
        (or, in some cases, one fewer `silk_over_copper`/`silk_edge_clearance`
        finding, from removing the old footprint's silkscreen at its old
        spot) — no new DRC findings introduced by any of the four swaps.
        **`CAN_485_faraday_faceted` NOTE:** the repo owner had already begun
        manually repositioning components on this board to compact the
        layout (started before the RHB footprint was staged, continued
        after) — the committed state of this specific `.kicad_pcb` is a
        snapshot of that in-progress manual work plus the staged RHB
        footprint, not a finished layout; do not treat its current placement
        as settled or re-run any placement generator against it, per the
        established "never regenerate after manual packing" rule. Manual
        final placement of the staged RHB footprint on all four boards
        (moving it from its off-board staging position into the actual
        layout) is deliberately left to the repo owner — that positioning
        call, and the re-route it implies, was the point of staging rather
        than auto-placing.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [x] 12.5.bg.2 **(High) Fix the 18 `pin_not_connected` ERC errors on
        `CAN_485_faraday_sameend` (Q1-Q6, TPHR8504PL drain pins 5/6/7).**
        DONE 2026-09-07. These were flagged by CI's `KiCad ERC/DRC` check
        (`kicad-cli sch erc --severity-error`) and are independent of
        component placement — a pure schematic-connectivity gap, not a
        layout one. Root cause found via netlist export: each FET's drain
        pins 5/6/7 (redundant parallel leads on the same physical drain,
        per `symbols/specs/TPHR8504PL.json`) were left floating when the
        symbol was expanded from a simplified 3-pin stub to the verified
        8-pin one; only pin 8 carried the real net (VM for Q1/Q3/Q5, PH_A/
        PH_B/PH_C for Q2/Q4/Q6). Fixed by adding 3 short wire segments per
        FET (18 total) bussing pins 5-6-7-8 together at each pin's own
        connection point, verified point-by-point via netlist re-export
        before being trusted (a first attempt, computed from the wrong sign
        on the pin's Y-offset, silently failed to land on the real pins and
        was caught and reverted the same way, by re-checking the netlist
        rather than assuming the coordinates were right). `kicad-cli sch
        erc --severity-error` now returns 0 violations, exit code 0,
        matching CI's exact invocation. The analogous defect on the SOURCE
        side (pins 1/3 wired to each other but not to pin 2's real PH_x/
        ISENSE_x net — invisible to ERC since 1/3 aren't floating, just on
        the wrong net) was found in the same investigation and is
        **NOT fixed** — out of scope for "the 18," tracked separately below.
  - [!] 12.5.bg.3 **(Medium) `CAN_485_faraday_sameend` Q1-Q6 source pins 1
        and 3 are wired to each other but not to the FET's real phase/
        sense net (only pin 2 carries it).** Same root cause as 12.5.bg.2
        (symbol expanded from 3 pins to the verified pin count, new pins
        never wired) but on the source side, and ERC does not flag it
        because pins 1/3 aren't floating — they're just isolated from pin
        2's net, which ERC has no rule for. Confirmed via netlist export;
        not yet fixed.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.bg.1 **(Low) Verify whether the RHB package's exposed thermal
        pad (pad 33) must be tied to a net.** Left WITHOUT a net in all
        three staged footprints above: no statement was found in the local
        copy of [44] that the exposed pad is internally bonded to VSS (unlike
        some MSPM0 QFN parts where this is explicit). Per `AGENTS.md` Sec.1.3
        this is marked `UNVERIFIED` rather than assumed to be GND by
        convention. Resolve before fab, one way or the other, with a primary
        source (TI's generic QFN/SON PCB attachment application note, or an
        E2E confirmation) — not by guessing from other parts' behavior.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
    **Note (doc audit 2026-11-30):** the 70 A fork ties EP 33 to GND by owner decision (19.4.w). Confirm from [44] or [39] that this is permitted.
  - [!] 12.5.bh **(Low, free) Close the "ADM3055E vs. ADM3057E left open"
        decision to ADM3057E.** REFERENCES.md [10]'s 2026-09-06 addendum
        confirms the two variants are timing-identical (shared Table 2, both
        12 Mbps) at the same reinforced working-voltage class; ADM3057E's
        RW-20 package needs 7.8 mm creepage against ADM3055E's RI-20-1 at
        8.3 mm. The PCB's placed footprint for `U3`
        (`SOIC-20W_7.5x12.8mm_P1.27mm`) already matches RW-20 dimensionally.
        Update the schematic `Value`/`Description` and this repo's README to
        state ADM3057E explicitly, and independently verify the KiCad
        footprint's pads against [10] p. 27 "Outline Dimensions" for RW-20
        (not yet checked — the footprint's *name* matching is not the same as
        its *pad geometry* being confirmed correct).
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [ ] 12.5.bi **(Medium, research spike, not a BOM commitment) Investigate
        consolidating the CAN (`U3`) and RS-485 (`U4`) isolation barriers into
        one shared multi-channel isolator** (e.g. ISOW7841 [61], quad-channel
        + integrated DC-DC — checked and found to need exactly 4 channels if
        RS-485's DE/RE is combined into one line or an automatic-direction
        RS-485 transceiver is used instead of the current 3-signal
        ADM2582E-style interface). Open before this can be a BOM item: select
        and verify a specific automatic-direction RS-485 transceiver against
        its own primary datasheet; verify ISOW7841's DC-DC output actually
        covers both bare transceivers' combined current at 16 Mbps/50 Ω
        loading; and make an explicit, cited decision (`AGENTS.md` §4) on
        whether removing today's CAN/RS-485 fault separation (both isolated
        from the MCU, but also from EACH OTHER today) is acceptable — this is
        a functional-safety trade, not just a part count reduction.
  - [!] 12.5.bj **(Low) Trace `isolation_envelope.py`'s `EDGE_MARGIN_MM = 0.55`
        to the target fab's actual copper-to-board-edge design rule.** Currently
        unsourced in this repo's citation trail; may be tighter than the real
        fab minimum (small potential width saving, ≤0.5 mm total) or may
        already be at the fab's floor. Either way, mark it verified one way or
        the other rather than leaving it an assumed constant.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [ ] 12.5.bk **(Low, standards research) Obtain and cite the IEC 60664-1
        clause governing creepage-path extension via PCB grooves/ribs/slots.**
        Every isolator datasheet checked in the creepage audit ([9], [10],
        [59], [60], [61]) names the technique in its own footnote but none
        quantify it; do not apply a groove/slot to any layout for creepage
        credit until the governing clause and its slot-width/depth rule are
        held locally and cited, per `AGENTS.md` §1.3.
  - [!] 12.5.bb **(Medium, NEW) The conductor-spacing basis is sea-level, and
        this is an airborne ESC.** [S-D] records that IPC-2221C (2023) revised
        conductor spacing as a function of **altitude**, and that IPC-2221
        specifies fixed spacing only up to 500 V (above which a per-volt
        increment applies -- worked example: 580 V on column B1 gives
        0.25 mm + 80 V x 0.0025 mm/V = 0.45 mm). The 6S pack is ~25.2 V so the
        voltage band is not the issue; the **altitude derating column** is,
        and nothing in this build has been checked against it. Note this is
        separate from the isolation barrier, which is governed by [9] Table 6
        and is unaffected. Determine the airframe's service ceiling, then
        confirm which IPC-2221 column applies and whether
        `open_secure_esc_6s_50a_can485_faraday.kicad_dru` needs to change.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.ay **(High) U5's escapes are blocked by SH1's shield land, not
        by trace width.** ROOT CAUSE FOUND 2026-08-19, partially mitigated.
        **The finding.** SH1 (Wurth WE-SHC 3670209) solders to a **closed
        rectangular land on B.Cu**, x 24.85..47.05, y 51.70..68.30, 1.5 mm
        wide. U5's pads (x 32.75..39.15, y 56.80..63.20) sit entirely inside
        it. **No B.Cu trace of any width leaves that ring.** That is why 27 of
        U5's pad connections were unrouted, and it is a placement fact, not a
        routing one.
        **What this killed.** A "Fine" net class at 0.10 mm track / 0.09 mm
        clearance -- sized so exactly one trace fits the 0.280 mm gap between
        U5's 0.5 mm-pitch pads -- was built and routed on the theory that
        Default geometry was the constraint. Measured: **72 -> 69 unrouted, a
        gain of three connections**, in exchange for leaving the fab envelope
        `kicad/README.md` commits to. **Withdrawn.** Recorded here so it is
        not retried: trace width was never the binding constraint.
        **What actually works.** The land is **B.Cu only**, so F.Cu is free to
        cross the ring. Every U5 escape has to be
        `pad -> short B.Cu stub -> via -> F.Cu -> over the ring`, and that via
        needs annulus space between U5's pads and the shield land.
        **DONE — annulus freed, minimum-movement (repo owner's instruction).**
        `tools/move_out_of_shield.py` (new) moved the seven support passives
        that can leave the ring **without adding any new B.Cu crossing**:
        R6, C2, R14, R4, R13, R5, R10. Total displacement 35.20 mm over seven
        parts, mean 5.03 mm; six of the seven are pure-y moves that preserve
        their x column, and R13/R5/R10/R4 land on one new shared row at
        y 69.80. The split is derived from the netlist, not chosen: a part may
        leave only if every one of its nets already crosses the ring or is GND
        (which the shield land itself carries). Seven parts **must stay** --
        R9, R11, C5, C6, C7, C8, C9 -- because they carry U5-only nets, and
        they are exactly U5's charge pump and supply decoupling, which belong
        within a few millimetres of the chip anyway.
        **Effect, measured with tracks cleared:** U5 escapes with a legal via
        site went **9/27 -> 13/27**; a control run that parked all 20 nearby
        parts off-board reached only 14/27, so the minimal legal move captured
        substantially all of the available gain.
        **STILL OPEN.** The residual 14 are blocked by **Q3 and Q4 on F.Cu,
        directly over U5** (6 and 5 sites respectively), plus R11 and C1. The
        FET columns are locked under the shield by design, so closing the rest
        needs either a different U5 orientation, a shield land broken into
        segments (a slot in a Faraday-tier shield -- an EMI trade, not a free
        move), or accepting hand-routing. REFERRED TO USER.
        U1 is a separate and lesser problem: its B.Cu neighbours pinch the
        escape corridors, but its binding constraints are the 1.1 mm to the
        board edge below it and J4A/J4C on F.Cu overhead. Moving its
        neighbours took it only 13/19 -> 15/19.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
  - [!] 12.5.az **(Medium) 11 `copper_edge_clearance` violations, 6 of them
        on the isolated comms nets.** Routed tracks sit as close as 0.317 mm
        to the board edge against a 0.500 mm rule, because
        `min_copper_edge_clearance` is a KiCad board-setup constraint that
        never reaches the Specctra DSN. Moving the boundary is ruled out --
        see 12.5.av(h) for the two runs that proved it. **UNTESTED candidate:**
        a Specctra clearance rule of type `wire_area` / `via_area`, which
        states clearance TO the boundary rather than moving it. Verify it is
        honoured by FreeRouting 2.2.4 before relying on it; otherwise fix the
        11 tracks by hand after 12.5.ay's fanout work re-routes the board.
        Also still open: 5 `starved_thermal`, plus 15 silkscreen warnings
        already tracked in 12.5.u.
    **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

- [x] 12.6 **Decision matrix gained its two missing axes** (2026-08-16).
      `docs/decision-matrix.xlsx` now carries **Motor** (brushed vs brushless)
      and **Shaft Sensor** (sensorless / Hall / quadrature / resolver) sheets,
      added by `docs/tools/add_motor_and_shaft_sensor_sheets.py`. The whole
      workbook exports to `docs/decision-matrix.json` via
      `docs/tools/decision_matrix_to_json.py` (`--check` fails when the JSON
      goes stale against the workbook hash), so a build can be walked
      programmatically. Cells with no sourced part read `TBD -- requires
      primary-source verification` and their rows are `Open / unresolved`:
      the brushed-DC gate driver, all three sensored shaft-sensor options,
      and SBus/DBus. `unresolved_cells()` exists so a build script refuses
      them rather than emitting a BOM line.
  - [x] 12.6.a **CLOSED 2026-09-17** — the brushed row is resolved to the TI
        DRV8874-Q1 integrated H-bridge [63] (non-Q1 twin [62]), datasheet
        held locally, pin map VERIFIED (`symbols/specs/DRV8874_Q1.json`);
        shunt qty 0 (IPROPI mirror). Applied by
        `docs/tools/add_holding_brake_axis.py`; `decision_matrix_to_json.py
        --check` passes. The two-half-bridges-of-a-DRV8353S option was not
        needed for Tier 1.
  - [ ] 12.6.b Source a resolver-to-digital converter for the resolver row.
  - [ ] 12.6.c Verify a Hall-sensor part (TI DRV5013 is carried from the
        Control sheet as a candidate only).

## 13. MCU Swap — S32K144 → MSPM0G3518-Q1 (applied; security research open in 13.1.f and 13.1.j)

> **Status corrected 2026-08-15.** This section was headed "NOT STARTED",
> but the swap is already in the design: `symbols/MSPM0G3518_Q1_PM.kicad_sym`
> and `symbols/specs/MSPM0G3518_Q1_PM.json` exist, `kicad/sym-lib-table`
> records the MSPM0G3518 as "Project MCU as of 2026-08-10; supersedes
> S32K144", and U1 in the build schematic **is** the MSPM0G3518-Q1. So
> 13.1.c, 13.1.d and 13.1.g below are done — the pin numbers are VERIFIED,
> not placeholders, and `SE_I2C_SCL`/`SE_I2C_SDA`/`SE_RST` survived the swap
> (the OPTIGA is still connected). 13.1.b is also closed: `C_VCORE` is
> **470 nF ±20 %**, read from [44]'s Recommended Operating Conditions and
> confirmed by its "A 0.47 µF tank capacitor is required for the VCORE pin",
> and C3 on the sheet is 470 nF.
>
> **Status update 2026-08-22 — verified against the schematic and closed the
> documentation gap.** This pass re-checked every 13.1.\* claim directly
> against `open_secure_esc_6s_50a_can485_faraday.kicad_sch` (not just the
> JSON spec's own self-description): `U1`'s `lib_id` is
> `MSPM0G3518_Q1_PM:MSPM0G3518_Q1_PM` (line 4489); `VDDA` appears nowhere as
> a net (only inside doc-string text); the `VCORE` net has two
> `global_label` instances (lines 3147, 3329) plus an explicit note at line
> 5267 requiring a dedicated 470 nF cap and nothing else on that net,
> matching 13.1.a's decision; `NRST` has a mandatory 10 kΩ pull-up (note at
> line 6064) that the superseded S32K144 design lacked; `SE_I2C_SCL`/
> `SE_I2C_SDA`/`SE_RST` each have two `global_label` instances tying `U1`
> pins 8/9/7 to `U2` (OPTIGA Trust M). The hand-authored `.kicad_sym` pin
> list matches the JSON spec pin-for-pin (28 pins, same numbers/names/
> `etype`s). **13.1.e is now closed**: `docs/secure-element-architecture.md`
> was rewritten — C-01 (AES-128 ceiling) marked RESOLVED, C-05 (CSEc/HSRUN)
> marked SUPERSEDED with the MSPM0 equivalent explicitly flagged
> `UNVERIFIED` (not silently assumed absent), §1.1 and §2 rewritten for the
> MSPM0's `AESADV`/Keystore per [44]/[40], and a **new finding C-08** raised:
> the S32K144's CSEc had a documented volatile `RAM_KEY` slot for runtime
> session-key loading; [40] p.2 Table 1-1 describes the MSPM0 Keystore as
> CSC-configured only, and no primary source read so far confirms an
> equivalent runtime-loadable path exists. **13.1.h is now closed** as a
> status-banner update (not a full rewrite): `docs/security-mcu-comparison.md`
> now carries a superseded-status note; its S32K144-vs-alternatives body is
> kept as the historical research that the swap decision actually drew on,
> per this repo's convention of not erasing superseded analysis.
> **13.1.f is only partly closed** — see its own entry below; it opened
> C-08 rather than closing cleanly. **13.1 stays `[~]`**, not `[x]`: C-08,
> plus the new 13.1.i verification items, are genuinely open engineering
> questions, not paperwork.

- [~] 13.1 **Replace the NXP S32K144 with the TI MSPM0G3518-Q1**, package PM
      (LQFP-64), orderable `M0G3518QPMRQ1` [44]. Decided 2026-08-10: the
      S32K144's CSEc is SHE-compliant and therefore **AES-128 only**, which
      capped the authenticated hot path; the MSPM0G351x provides an
      **AES-128/256 accelerator with GCM/CMAC** and a 4-key secure keystore
      ([44] p.1; crypto architecture in [40]). This retires finding C-01 in
      `docs/secure-element-architecture.md`.
      **Full plan, verified facts, and constraints:**
      `docs/HANDOFF-mcu-swap-s32k144-to-mspm0g3518.md`. Start there.
  - [x] 13.1.a **CAUTION:** do not connect VCORE to a rail; it is a regulator output. `VCORE` is
        NOT the equivalent of the S32K144's `VDDA`. `VDDA` is an analog supply
        input tied to 3V3; `VCORE` is a regulator **output**, and [44] p.52
        states "The VCORE pin must only be connected to C_VCORE. Do not supply
        any voltage or apply any external load to the VCORE pin." A
        slot-for-slot swap would tie VCORE to 3V3 and violate the datasheet.
        **Decided 2026-08-10: drop VDDA's rail connection and give VCORE its
        own dedicated capacitor to VSS, with nothing else on that net.**
        **Verified 2026-08-22 directly against the schematic:** `VDDA`
        appears nowhere as a net on `open_secure_esc_6s_50a_can485_faraday
        .kicad_sch` (only inside doc-string text); the `VCORE` net (2
        `global_label` instances, lines 3147/3329) carries only the C_VCORE
        note at line 5267, which states explicitly "This net carries the cap
        and nothing else." Decision implemented as specified.
  - [x] 13.1.b `UNVERIFIED — needs primary source` : the C_VCORE capacitance
        value. It is in the [44] p.51 Recommended Operating Conditions table,
        whose columns do not survive `pdftotext`. Do not guess it. The ±20%
        tolerance requirement IS verified and belongs on the BOM line.
        **Closed 2026-08-15, re-verified 2026-08-22:** 470 nF, read from [44]
        p.51 §7.3 via `pdftotext -layout` (the bare-`pdftotext` column
        collapse this item warned about was the actual blocker, not the
        value being unobtainable). Schematic note at line 5267 states the
        value and cites [44] p.51 §7.3 directly.
  - [x] 13.1.c Author `symbols/specs/MSPM0G3518_Q1_PM.json` + `.kicad_sym`,
        mirroring the S32K144's functional signal-role names so the existing
        schematic wiring survives. Do not reuse
        `symbols/MSPM0G3518_Q1_RHB.kicad_sym` — that is the VQFN-32 package.
        **Verified 2026-08-22:** both files exist; the hand-authored
        `.kicad_sym`'s 28 pins match the JSON spec's 28 pins exactly (number,
        name, `etype`) pin-for-pin; `U1` on the build schematic instantiates
        `MSPM0G3518_Q1_PM:MSPM0G3518_Q1_PM`, not the RHB symbol.
  - [x] 13.1.d Pin numbers will again be an `UNVERIFIED PLACEHOLDER PIN MAP`
        unless [44]'s Table 6-2 can be read. **Try `pdfdetach -list` on
        `docs/datasheets/mspm0g3518-q1.pdf` first** — that trick is what
        unblocked the S32K144 map (see 1.11(a)) and may avoid the caveat.
        **Closed 2026-08-15, re-verified 2026-08-22:** not a placeholder.
        `symbols/specs/MSPM0G3518_Q1_PM.json`'s `"verification"` field records
        the actual method used — `pdftotext -layout` (not `pdfdetach`) against
        Figure 6-3 and Table 6-2, cross-checked against the §6.3 per-peripheral
        signal tables, all 64 PM pads accounted for with zero discrepancies
        between the two independent extractions. This environment has neither
        `pdftotext` nor any Python PDF library available, so the extraction
        itself could not be independently re-run this pass; the verification
        record's own cross-check methodology was reviewed instead and is
        credible (two independent extraction methods, explicit per-pad
        conflict check, agreement with zero discrepancies).
  - [x] 13.1.e Rewrite `docs/secure-element-architecture.md`: C-01 becomes
        RESOLVED, C-05 (CSEc/HSRUN exclusion) no longer applies, and every
        "CSEc" reference needs revisiting. **The Trust M's justification does
        NOT change** — the MSPM0's AES engine is still symmetric, so the
        asymmetric layer is still required.
        **Done 2026-08-22.** C-01 marked RESOLVED (ceiling lifted to AES-256,
        original finding kept as history). C-05 marked SUPERSEDED — the
        S32K144-specific HSRUN/CSEc exclusion no longer applies verbatim, but
        per `AGENTS.md` §1.3 the doc does **not** claim the MSPM0 has no
        equivalent constraint (that would be asserting absence from absence
        of a citation); it is flagged `UNVERIFIED`, needs the MSPM0 TRM
        clock/power chapter ([39]), and is carried forward as 13.1.i. §1.1
        rewritten for `AESADV`/Keystore per [44] p.1 and [40] p.2 Table 1-1
        (software-only ECDSA-P256/SHA-256, no hardware acceleration, no
        certificate path — same structural gap, different citation). §2's
        division-of-labour table updated; the Trust M rows are explicitly
        unchanged, the MCU-side "session-key custody" row now points at the
        new C-08 finding instead of asserting a settled mechanism. Every
        other finding (C-02, C-03, C-06, C-07, O-01–O-05) reviewed and
        annotated "unaffected by the MCU swap" where that's true, since none
        of them actually depend on which MCU sits next to the Trust M.
  - [~] 13.1.f Check the keystore reduction: MSPM0 holds **4** AES keys
        ([44] p.1) against CSEc's 17 ([31] Table 36-75). Confirm that suits the
        intended key hierarchy before closing 13.1.
        **Analysed 2026-08-22, not fully closable — it surfaced a bigger open
        question than a slot count.** Headroom alone is not the problem: this
        design's only *named* MCU-side key use is the CSEc `RAM_KEY` role
        (one volatile session-key slot) plus, per
        `docs/security-mcu-comparison.md` §7, a `BOOT_MAC_KEY` role for
        secure-boot verification — both fit inside a 4-slot budget with room
        to spare, and the S32K144's 17 general-purpose user-key slots were
        never all committed to a design in this repo (TODO.md §4.2/§4.3, the
        secure-boot/key-provisioning design docs, are still `[ ]` open). The
        real finding is that CSEc's `RAM_KEY` was explicitly volatile and
        runtime-loadable, and the only primary-source description of the
        MSPM0 Keystore found so far ([40] p.2 Table 1-1) describes it as
        CSC-configured only, with no documented runtime-load path for a
        freshly-negotiated ECDHE session key. That is worse than a slot-count
        regression — it's a mechanism gap. Filed as **new finding C-08** in
        `docs/secure-element-architecture.md` §4 (High, OPEN). This item
        cannot close until C-08 does; tracked together with 13.1.i.
  - [x] 13.1.g Preserve `SE_I2C_SCL` / `SE_I2C_SDA` / `SE_RST` on the new
        symbol, or the OPTIGA Trust M silently disconnects.
        **Verified 2026-08-22 directly against the schematic:** all three
        nets carry two `global_label` instances each (`SE_I2C_SCL`/
        `SE_I2C_SDA` at lines 3959–3973 near `U2` and 4022–4036 near `U1`;
        `SE_RST` likewise), tying `U1` pins 8/9/7 (pads `PA15`/`PA16`/`PA14`)
        to `U2`. The OPTIGA block is not disconnected.
  - [x] 13.1.h Update `docs/security-mcu-comparison.md` — its S32K144-vs-
        alternatives argument is the document this decision overturns.
        **Done 2026-08-22 as a status banner, not a full rewrite** — added a
        prominent superseded-status note pointing at the actual decision
        (MSPM0G3518-Q1, [44]) and at `docs/secure-element-architecture.md`
        for the current architecture; corrected the "Context" paragraph to
        read as historical. The comparative research body (§2–§10, including
        the §9 MCU survey that the swap decision drew on) is preserved
        verbatim as the historical record, consistent with this repo's
        practice of not erasing superseded analysis (cf. TODO.md §13's own
        history section, §9 added to `secure-element-architecture.md` this
        same pass). Also closes the doc side of TODO.md 1.12.
  - [x] 13.1.i Resolve three `AESADV` questions filed in
        `docs/secure-element-architecture.md` §4 from the MSPM0 G-Series TRM
        ([39], SLAU846E, held locally). [44] §8.18, §8.20, §8.21 and §8.27
        (pp. 88–91) were read 2026-12-05: (a) **C-08** — can application
        code write a key directly into the `AESADV` key registers outside
        Keystore ([44] §8.20 lists "32-bit word access to provide key data",
        unconfirmed), and do the [44] §8.18 SRAM firewall features protect a
        RAM-held key; (b) **C-04** — does the CMAC/GCM path expose tag
        truncation, or must firmware truncate a full tag; (c) **C-05** —
        `AESADV` is supported in RUN and SLEEP ([44] §8.20 p. 89); does it
        run in STOP/STANDBY, and does any clock-frequency limit apply. None
        of these may be answered by inference; per `AGENTS.md` §1.3 each
        needs its own citation or its own explicit `UNVERIFIED`.
        **Closed 2026-12-05 (U8 sprint; [39] and [44] read locally):**
        (a) **C-08** — yes, software may write KEY0–KEY7 directly; the KEY
        registers are write-only, and after a Keystore transfer STATUS.KEYWR
        blocks software writes until a module reset ([39] §13.2.1 p. 832,
        Table 13-40 p. 888). A runtime key cannot enter a Keystore slot,
        which is locked after Customer Secure Code ([39] §15.2 p. 941). The
        [44] §8.18 SRAM firewall is write-execute mutual exclusion only; no
        SRAM read restriction is described ([39] §2.5.26–2.5.27
        pp. 278–279). (b) **C-04** — no CMAC tag-length field exists; the
        engine returns a full 128-bit tag and firmware truncates ([39]
        Table 13-52 pp. 900–902, p. 850 step 7h). (c) **C-05** — `AESADV` is
        OFF in STOP0–2 and STANDBY0–1, with no configuration retained; it
        runs from MCLK, which reaches PD1 at 80 MHz only in RUN0/SLEEP0
        ([44] Table 8-1 pp. 75–76; [39] §2.8.1 p. 426, Table 13-1 p. 832).
        `docs/secure-element-architecture.md` C-04, C-05 and C-08 are
        re-cited. C-08 stays OPEN as a design item (session-key custody,
        §12.3); one source gap is carried to 13.1.j.
  - [ ] 13.1.j UNVERIFIED — needs primary source (see TODO.md): [39]
        §2.4.4 p. 241 refers SRAM write protection to a "Global Security
        Controller (GSC)" chapter that SLAU846E does not contain. Find the
        TI document that holds it, and check whether it adds any SRAM read
        protection for a session key held in SRAM (C-08).

---

## 14. Repo-Resident ESC Build Skill (planned — not started)

**Goal.** One invocable skill that walks an agent from a chosen point on the
decision matrix to a fabrication-ready build, grounded in artifacts this repo
already holds rather than prose re-derived each session. The matrix admits
5 × 7 × 2 × 4 × 11 × 3 × 4 = **36,960 combinations**, so the skill must be
parameterised; enumerating builds is not an option.

**Why now.** `builds/6s/50A/CAN_485_faraday` was taken from netless PCB to
placed, poured and part-routed across many sessions. Roughly two thirds of
that effort was rediscovery — traps, calculations and datasheet topology that
are now written down but are not yet *reachable* from a cold start. The
grounding already exists and is the whole point of the skill:

| Artifact | Count | What it grounds |
| --- | --- | --- |
| `docs/solutions/` | 2 docs | traps and decisions already paid for |
| `docs/tools/*.py` | 4 calculations | conductor sizing, isolation envelope, matrix export, sheet authoring |
| `symbols/specs/*.json` | 17 | citable pin maps, source of truth for symbols |
| `REFERENCES.md` | 55 entries | every value that may be asserted |
| `docs/decision-matrix.json` | 7 axes | the parameter space itself |
| `builds/…/kicad/tools/*.py` | 24 scripts | the build steps, currently build-local |

- [ ] 14.0 **(High) Promote `score_placement.py` to repo-level `tools/`.**
      It is the measurement harness all the placement work runs on: creepage
      (edge-to-edge, including the around-the-edge path for opposite-face
      pairs), isolated lead length against [9]'s 10 mm, gate and commutation
      loops, DRC electrical count, grid/row/column regularity, and the two
      pass/fail isolation rules from 12.5.ak. It is generic apart from a
      handful of named nets and part refs at the top, which 14.2's build
      descriptor would supply. Every future build needs it BEFORE placement
      starts, not after — that is the whole lesson of 12.5.ac.
- [ ] 14.1 **Separate the generic build scripts from the build-specific ones.**
      The 24 scripts under `builds/6s/50A/CAN_485_faraday/kicad/tools/` are the
      raw material. Triage each into: **generic** (works for any build given
      parameters — `autoroute.py`, `set_netclasses.py`, `check_shorts.py`,
      `strip_high_current_tracks.py`, `snap_to_grid.py`, `trace_nets.py`),
      **generic-after-parameterisation** (`build_pcb.py`,
      `finish_annotate_and_footprints.py`, `add_power_connectors.py`,
      `add_vm_top_pour.py`, `fix_after_replacement.py`), and **one-off**
      (`swap_s32k144_for_mspm0g3518.py`, `respin_30x70_schematic.py`,
      `inject_optiga_secure_element.py` — history, not tooling). Promote the
      first two classes to `tools/` at repo root; leave the one-offs where they
      are. **Verification:** every promoted script runs against the existing
      build and produces byte-identical output apart from UUIDs.
- [ ] 14.2 **Give the skill a machine-readable build descriptor.** One JSON
      per build — the seven axis choices plus envelope (width, length, layer
      count, copper weight) and the mount constraint. `decision_matrix_to_json.py`
      already exports the axes; this is the per-build selection against them.
      The descriptor is what every promoted script takes instead of module-level
      constants. **Verification:** a descriptor reconstructed from
      `builds/6s/50A/CAN_485_faraday` reproduces its current net classes,
      keepout and pour geometry.
- [ ] 14.3 **Make the pre-placement calculations gate the build, not follow
      it.** `docs/tools/isolation_envelope.py` and `conductor_sizing.py` must
      run from the descriptor *before* placement and their results recorded in
      the build README — that is the specific failure this whole exercise came
      from (§12.5.ac). Add the missing third calculation: **component stack
      height against the mount envelope**, which the nacelle annulus
      (4.00–11.65 mm radial, 185.2 mm long) made binding on this build and
      which nothing currently checks. **Verification:** running the gate
      against the 25.4 mm envelope reports the creepage failure that cost this
      build several re-placements.
- [ ] 14.4 **Encode the datasheet-derived support topology as data, not
      prose.** Each isolator, gate driver and sense amp brings required support
      components with datasheet-fixed values, pin pairings and ordering — the
      ADM2582E/ADM3055E ferrite-and-reservoir topology (§12.5.ad) is the worked
      example, and it existed only because the pin tables were read line by
      line. Extend `symbols/specs/<PART>.json` with a `support_topology` block
      carrying required parts, values, which pins they bridge, and the
      REFERENCES tag and section each came from. **Verification:** generating
      U3/U4's support network from the spec reproduces FB1–FB4 and C11–C18 with
      their current nets exactly.
- [ ] 14.5 **Author the skill itself.** `SKILL.md` at repo root under the
      project's skill convention, whose body is mostly *pointers*: read the
      descriptor, run the §14.3 gates, consult `docs/solutions/` by
      `applies_when`, generate from `symbols/specs/`, cite from
      `REFERENCES.md`, then run the promoted scripts in order. It must assert
      no electrical value of its own — every number comes from a cited
      artifact, per `AGENTS.md` §1.3. **Verification:** a cold agent given only
      the skill and a descriptor reaches ERC-clean on a new build without
      re-deriving anything already in the repo.
- [ ] 14.6 **Capture the remaining learnings first — the skill is only as good
      as what it points at.** Three are known and uncaptured; each is a
      separate `ce-compound` run: (a) **datasheet-derived support topology** —
      reading a pin table found an isolated supply that was never wired and
      grounds merged in the way the datasheet explicitly forbids; (b) **KiCad
      scripting traps** — threshold-on-an-exact-edge (a part failed its own
      test at 22879999 nm vs 22880000 nm), courtyard-vs-bounding-box,
      through-hole parts blocking both sides, zones stretching instead of
      translating; (c) **rating validation against the actual load** — the
      manufacturer's own page resolved a 40/50/55/84/120 A spread in minutes
      (§12.5.ai). This item gates 14.5, not 14.1–14.4.
- [ ] 14.7 **(Low) Re-point the existing workflow doc.**
      `docs/solutions/architecture-patterns/esc-build-instantiation-workflow.md`
      treats placement as the starting point; it should defer to the §14.3
      gates first. Candidate for `ce-compound-refresh`.

**Sequencing.** 14.6 → 14.1 → 14.2 → 14.3 → 14.4 → 14.5, with 14.7 any time.
14.1–14.4 are independent of each other once 14.2's descriptor shape is fixed.

**Scope boundary.** The skill builds *supported* matrix options only. New axis
options (a protocol the repo has never carried, an amperage tier with no
verified FET) remain manual work that ends in a new `REFERENCES.md` entry —
the skill must refuse rather than extrapolate, per `AGENTS.md` §1.3.

**Deferred.** Firmware generation, gerber/CPL emission, and BOM sourcing are
out of scope; the skill stops at a DRC-clean routed board.

## 15. Single-End Wire Egress Variant (instantiated 2026-08-31; frozen with the 50 A builds, 19.4.y)

Design plan: `docs/design-single-end-wire-egress-variant.md`. Pocket-mount
variant: all five 50 A conductors leave the same board end, **phases on F.Cu
(unchanged) and pack on B.Cu**, with the two inner GND planes carrying the
shield between them. Owner confirmed the opposite-**faces** reading
2026-08-31; the earlier long-edge reading is withdrawn (plan §9.2).

**Two findings drive this section.** (a) The board has **no stackup** — four
copper layers are declared and `(thickness 1.6)` is KiCad's default, but no
dielectric height, copper weight or laminate `εr` is specified anywhere.
(b) The unnamed rule area at x 20.75–51.15, y 76.50–86.55 mm sets
`copperpour not_allowed` on **all four** copper layers, so In1.Cu and In2.Cu
are cut away exactly where the two terminal groups must face each other —
the shield this variant depends on is currently perforated by design.

- [x] 15.1b **Same-end build instantiated 2026-08-31.**
      `builds/6s/50A/CAN_485_faraday_sameend/` created from the parent build
      under KiCad **9.0.2** only (board still `version 20241229` / `9.0`,
      NOT advanced to KiCad 10). Geometry applied by
      `kicad/tools/make_same_end_egress.py`: outline +10.00 mm at the terminal
      end (32.00 x 66.10 -> 32.00 x 76.10 mm, +15.1% area), phases J4A/B/C
      stay on F.Cu on their pours at y 90.50, pack J5A/J5B moved to B.Cu at
      y 90.50 opposite them, zones and outer-layer rule area stretched to
      match, FID3/FID6 moved with the band. DRC: 20 violations / **0 errors**
      / 150 unconnected — identical warning profile to the parent and one
      fewer unconnected.
      **The design doc's original partition is DEAD and was not implemented:**
      U1's courtyard is 13.45 mm, not 12.90 mm, so with U1 at the logic end
      `isolation_envelope.py` demands 32.41 mm against an actual 32.00 mm —
      fails by 0.41 mm on [9] Table 6 creepage. Length was bought instead, at
      the 2.7x width:length rate the tool prices. U1/U2/J1 never move, so the
      gate-drive and current-sense regressions the old partition carried are
      gone. Plan section 3.3 and open item 3 are superseded — **the design doc
      still describes the dead partition and needs rewriting.**
      **Still open:** VM cannot reach J5A on B.Cu (pour stops at y 60.3/60.5),
      and J5B's GND pad is cut off from the B.Cu pour by the relocated rule
      area — both are the 12.5.ae decision, inherited unresolved.
- [x] 15.1 **Wire Egress axis added to the decision matrix** 2026-08-31 via
      `docs/tools/add_wire_egress_sheet.py`; `decision-matrix.json`
      regenerated and `decision_matrix_to_json.py --check` passes. Values:
      `Opposite-end` (as-built default) and `Same-end, opposite faces`.
      **Still open:** add the axis to root `README.md` build options, and
      instantiate `builds/6s/50A/CAN_485_faraday_sameend/` per
      `docs/solutions/architecture-patterns/esc-build-instantiation-workflow.md`.
- [!] 15.2 **(Blocking) Define the stackup.** Specify layer count, per-layer
      copper weight, every dielectric height, laminate and `εr`, and surface
      finish; write them into the `.kicad_pcb` stackup block. Settle 4 layers
      at 2 oz against 6 at 1 oz (plan §6.3). Gates 15.3–15.9. No "TBD".
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 15.3 **Terminal-end rule area re-scoped 2026-08-31 — inner planes
      restored.** `tools/restore_inner_planes.py` stripped In1.Cu/In2.Cu from
      rule area 7c9dc61f, leaving F.Cu/B.Cu. Verified against **filled-polygon
      data**, not the edited rule area: probe points inside the window went
      0/6 → 6/6 in copper on both inner planes, In1.Cu/GND +273.36 mm² and
      In2.Cu/GND +273.36 mm², every other layer/net delta 0.00 mm². DRC
      unchanged at 20 warnings / 151 unconnected. The In2.Cu VM-island rule
      area (923717e9) was inspected and **kept** — it is the justified case
      (12.5.an).
      **Still open:** the placement rule barring phase and VM vias from
      x 20.75–51.15, y 76.50–86.55 mm is not yet authored.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [x] 15.4 **Re-place `U1`, `U2`, `J1`** off B.Cu y ~76–86 mm to the logic
      end (y ~25–45 mm). **Re-run `isolation_envelope.py` with the new widest
      non-isolated part** — the LQFP-64 may displace the 12.90 mm input and
      push the minimum width past the as-built 32.00 mm, which invalidates
      the partition rather than justifying a wider board. Re-check the
      lengthened DRV8353S SPI/PWM/current-sense runs against [21].
  **Closed (doc audit 2026-11-30):** WITHDRAWN 2026-08-31: the length-extension partition keeps U1/U2/J1 in place (15.1b), and the LQFP-64 concern is moot after the RHB swap (12.5.bg).
- [!] 15.5 **Extend VM to a B.Cu pad at the terminal end.** Re-partition
      B.Cu y > 60.5 mm into VM and GND regions; place `J5A`/`J5B`. Re-run
      `docs/tools/conductor_sizing.py` for the new pack-side gap; it must be
      pour, not track. No "TBD" copper weight.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 15.6 **Stitch In1.Cu to In2.Cu** around the terminal window at a pitch
      justified against a stated highest frequency of interest. **Every new
      DRC rule needs a negative control before it is trusted** — see
      `CLAUDE-MEMORY.md` *kicad-dru-silent-failure*: one-line conditions only
      (a multi-line condition silently voids the whole `.kicad_dru`, exit 0),
      and clause order is not commutative.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 15.7 **Common-mode choke on the pack input** — new for this variant.
      Inside the board the planes handle separation; outside it both
      harnesses leave the pocket in one bundle. Quote insertion loss at the
      switching fundamental from the part's own datasheet (Cn); needs the
      edge rate from 15.2/`IDRIVE`, currently unspecified.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 15.8 **Thermal re-run** over the new placement. Junction temperatures
      for `Q1`–`Q6`, `U5`, `U1` at a stated ambient. No "TBD".
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 15.9 **Obtain a fabrication quote**: 4 vs 6 layers; 1 oz vs 2 oz; 1.6
      vs 2.0 vs 3.2 mm thickness; max via aspect ratio accepted at each
      thickness. **No price enters this repo until it comes from a vendor
      quotation** (`AGENTS.md` §1.3). Confirms or revises plan §5/§6.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 15.10 **Conducted-emissions pre-compliance for this variant.** The
      baseline §7.3 result does not transfer. Add this variant and its
      harness dress (twisted phase triplet, twisted pack pair, stated bundle
      separation) to the §7.3 test plan.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

**Sequencing.** 15.2 → 15.3 → 15.4 → 15.5 → 15.6 → 15.7 → 15.8 → 15.9 →
15.10, with the 15.1 remainder any time. 15.2 gates the rest.

**Answered in the plan, recorded here so they are not re-asked.** Thickening
the laminate is not a useful lever for face-to-face separation (one factor of
two per doubling, against a grounded plane that terminates the path outright
and is already in the stackup — plan §5). A fifth layer is not needed and is
not a normal fabrication count; the real choice is 4 vs 6, and 6 would be
justified by copper cross-section, not shielding (plan §6). The dominant
coupling on this board is the phase pour to the In1.Cu plane, ~190x the
face-to-face pad figure, and it is set by a dielectric height 15.2 has yet
to specify (plan §5.2).

## 16. Form Factor Axis — curved-host mounting (axis added; 50 A faceted placement done; 70 A in §19)

Raised 2026-08-31: an ESC mounted inside a 30 mm-radius nacelle bore. A rigid
PCB is flat, so it sits as a CHORD of the bore and its sagitta is radial depth
stolen from the annulus. Axis added to `docs/decision-matrix.xlsx` with values
`Flat` (default), `Faceted rigid-flex` and `Faceted separate boards`;
calculator in `docs/tools/strip_width.py`, cut/fold optimiser in
`docs/tools/hinge_placement.py`.

**The governing numbers.** At R = 30.0 mm with a 2.5 mm radial depth budget
the widest flat strip is 23.98 mm, taken as 24.00 mm nominal (sagitta
2.505 mm, facet arc 47.16 deg, so 4 facets cover 180 deg). Confirmed against
the figure the repo owner supplied.

**Curvature is not the blocker — creepage is.** [9] Table 6 forces a 31.86 mm
minimum width while the isolated transceivers flank the control section.
24.00 mm is 7.86 mm under that, and no amount of bending changes it.

- [x] 16.1 **Form Factor axis added** 2026-08-31 via
      `docs/tools/add_form_factor_sheet.py`; JSON regenerated,
      `decision_matrix_to_json.py --check` passes. Carries max strip width,
      sagitta, max board width, max board length and the component-driven
      dimension, with both derivation formulas in a machine-readable preamble.
      Root `README.md` build options updated for this axis and for Wire Egress
      (closes the remainder of 15.1).
- [ ] 16.2 **(Blocking) Acquire and cite a flex design standard.** No flex or
      rigid-flex standard is catalogued: neither IPC-2223 (flex design) nor
      IPC-6013 (flex qualification) has been obtained. Until one is in
      `REFERENCES.md` per `AGENTS.md` §2, bend radius, flex-zone layer count
      and copper limits cannot be stated (Cn). **Gates the
      `Faceted rigid-flex` row ONLY** — `Faceted separate boards` is standard
      rigid FR-4 on both panels and needs no new standard, which is that
      option's main schedule advantage.
- [!] 16.3 **Confirm the host envelope with Serenity-UAV.** R = 30 mm and the
      2.5 mm depth budget are the repo owner's figures; the nacelle's internal
      LENGTH has not been checked against the ~105–115 mm this layout needs.
      A cross-repo constraint — verify before laying anything out.
  **Status (doc audit 2026-11-30):** for the 64 mm nacelle builds this is 19.6 (Gate E, issue 23). R = 30 mm applies only to the frozen 50 A faceted builds.
- [ ] 16.4 **Re-run the width/length trade at the target strip width.**
      `strip_width.py` for the confirmed host, then
      `isolation_envelope.py --board-width <w>` for the length it costs. At
      24.00 mm that is +19.50 mm from restacking the isolation section alone.
- [!] 16.4b **Place the hinge from `docs/tools/hinge_placement.py`, not at
      max strip width.** Folding at the widest legal facet is almost always
      wrong: nothing rigid may straddle a hinge, every net crossing becomes a
      flex conductor, and a 50 A pour through a bend is a conductor-sizing
      problem. Measured on the `_sameend` board 2026-08-31:
      **no interior fold line exists at all** — the only free corridors are
      the two ~1 mm board edges, because SH1 (22.75 mm), U3, U1 and U4 span
      x 21.77–50.26 unbroken. A hinge corridor must therefore be a PLACEMENT
      CONSTRAINT in the re-layout, reserved before parts are placed.
      Optimiser output for R = 30 mm, s = 2.5 mm (cost = pour crossings, then
      flex conductors, then parts to move):

      | fold x | panels mm | flex nets | parts to move | phase pours bent |
      | --- | --- | --- | --- | --- |
      | 28.35 | 8.45 + 23.65 | 17 | 13 | none |
      | 43.05 | 23.15 + 8.95 | 22 | 10 | none |
      | 43.25 | 23.35 + 8.75 | 22 | 13 | none |

      Both families put one phase alone on the small panel and two on the
      large one, so no PH_ pour crosses the bend — the arrangement the repo
      owner specified. GND and VM cross at every position; they are
      board-wide pours and their flex cross-section is a
      `conductor_sizing.py` question, not a layout one. x 28.35 costs five
      fewer flex conductors than the 43.x family.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [x] 16.4c **(Decides the CoA) Choose rigid-flex vs separate boards from
      what crosses the cut, not from preference.** `hinge_placement.py`
      classifies every crossing conductor by netclass and reports a verdict:
      - **Signal-only joint** → rigid-flex is the lighter answer: no
        connector on the BOM, self-locating, compliant in a vibration
        environment.
      - **Power-netclass conductors crossing** → separate boards, because a
        flex hinge cannot realistically pass 50 A; `conductor_sizing.py`
        already needs 2 oz for the phase pours alone. The joint becomes a
        busbar, tab or board-to-board power connector (part not selected, Cn).

      Measured on the `_sameend` board 2026-08-31: **every** candidate cut
      crosses 3 Power conductors (GND, VM, one PH_) and **every** candidate is
      blocked by SH1 straddling it. So the current layout supports neither
      faceted option as it stands.
  **Closed (doc audit 2026-11-30):** the functional partition gives a signal-only joint (16.4i), so both options are viable. The 70 A builds use separate rigid boards (70 A plan KTD6); rigid-flex is gated on 16.2.
- [ ] 16.4d **Faceting drives the logic-vs-power partition — re-orient it.**
      The layout currently partitions functionally along **Y** (logic at the
      ends, power in the middle) while the fold/cut axis is **X**: the power
      stage spans 26.96 mm in X, logic spans 28.74 mm, and they overlap over
      26.96 mm, so every X cut splits both groups. Putting the **whole 50 A
      power stage on one panel** is what turns the joint signal-only and
      re-opens rigid-flex as an option. This is a placement-strategy decision
      that must precede placement, like the hinge corridor itself.
- [ ] 16.4e **Shielding and isolation constrain the panel assignment.**
      Both are checked by `hinge_placement.py`:
      - **Shield:** a rigid can cannot straddle a fold or a joint. SH1 is
        22.75 mm against a 23.98 mm max facet, so it very nearly fills a
        panel by itself — the panel carrying it has almost no width left.
        Revisit whether the Faraday tier's can [51]/[52] is still the right part
        at this form factor, or whether per-panel shielding is better.
      - **Isolation:** a panel holding both sides of a barrier must still
        meet the 31.86 mm from `isolation_envelope.py` ([9] Table 6) — which
        **no facet can satisfy**, since max strip width is 23.98 mm.
        Therefore the isolated section gets its OWN panel, or the barrier
        falls ON the cut, where the inter-panel gap supplies the separation
        instead of 7.5 mm of board surface. The second option is a genuine
        advantage of faceting and should be evaluated deliberately.
- [x] 16.4f **(CORRECTION) Vibration does NOT discriminate between the two
      faceted options — the mounting scheme does.** Evaluated 2026-08-31
      using the `statics-and-dynamics` and `mechanical-engineering` skills.
      An earlier claim in this session — that a rigid board-to-board joint is
      a fatigue site while a flex hinge is compliant — was **too loose and is
      withdrawn as a discriminator**. Setting up the free-body diagram shows
      why: the fatigue driver at the joint is *relative motion between
      panels*, which is set by how the panels are MOUNTED, not by the joint
      technology.
      - Both panels independently mounted → relative motion small, joint
        carries little cyclic load, **either joint type is acceptable**.
      - One panel cantilevered off the other → the joint carries that panel's
        full inertial load and the connector's solder joints are the fatigue
        site.

      The consequence runs opposite to the original claim: a flex hinge is
      **not a structural member**, so it forces independent support of both
      panels. A rigid connector will carry load, which tempts a design into
      cantilevering panel 2 off panel 1 — the arrangement that actually
      fails. **Isolation:** one panel, separated from the nacelle at its
      mounts and from its neighbour at the joint. **Idealisations:** uniform
      rectangular plate, uniform areal mass (false in detail — SH1 is 22.75
      mm of can, plus local FET and connector masses), simply supported on
      all four edges, rigid-body inertial loading, no dynamic amplification.
      **Determinacy:** a panel on ≥3 mounts plus a joint reaction is
      statically INDETERMINATE — load sharing needs compatibility, so the
      joint loads below are an upper bound, not a distribution.

      **Faceting itself helps, and this part needs no material data.** Both
      panels share laminate and thickness, so `E`, `ρ` and `t` cancel in a
      frequency ratio for a plate mode-1 shape factor `(1/a² + 1/b²)`:

      | Partition | Panel | f_n / f_ref |
      | --- | --- | --- |
      | x=28.35 | 8.45 × 76.1 mm | 3.51 |
      | x=28.35 | 23.65 × 76.1 mm | 1.31 |
      | x=43.25 | 23.35 × 76.1 mm | 1.32 |
      | x=43.25 | 8.75 × 76.1 mm | 3.39 |

      Every panel is stiffer than the single 32.00 × 76.10 mm board, because
      the short dimension dominates the plate mode. Higher `f_n` moves the
      structure away from excitation. **This applies equally to both faceted
      options**, so it is an argument FOR faceting, not for either joint.

      Cantilevered joint load, parametric in panel mass because no board mass
      exists: `F = m·n`, `M = F·d`. Per 1.0 lbm at 1 g → F = 1.000 lbf
      (4.448 N); at d = 11.83 mm (0.466 in) → M = 0.466 lbf·in (0.0526 N·m)
      per lbm per g.

      **Failure modes.** Governing for a cantilevered panel: solder-joint
      fatigue at the connector. Governing only if the flex is load-bearing
      (which it must not be): flex-hinge bend fatigue. Not governing:
      laminate fatigue in the panel. **Not checked:** mount-point fastener
      fatigue (no mount scheme exists), and component lead fatigue on SH1 —
      the largest local mass, sitting over the fold region.

      **No fatigue life or margin is produced**, per `mechanical-engineering`
      rule 2: a remembered allowable is not an allowable. Allowables and
      margins are out of scope for this item and belong to PE Mechanical
      Machine Design once the inputs below exist.
  **Closed (doc audit 2026-11-30):** a finding, not a task (see the section's sequencing note): the mounting scheme, not the joint type, governs vibration. Task: 16.4h.
- [!] 16.4g **(NEW, blocking for any vibration claim) Five missing inputs.**
      None of these exist anywhere in this repository, and the vibration
      question cannot be closed without them:
      1. **Vibration environment** — EDF blade-passing frequency, RPM,
         broadband spectrum. Serenity-UAV data, unverified here (Cn).
      2. **Board mass and mass distribution** — never computed; with no
         stackup (15.2) even areal density is unavailable.
      3. **Mounting scheme** — not designed anywhere. **This is the variable
         that actually decides the answer** and it has no owner yet.
      4. **Material properties** — no laminate spec, no `E`, no `ρ` (15.2).
      5. **Fatigue allowables** — no solder-joint fatigue model and no
         vibration standard in `REFERENCES.md`. Steinberg's octave rule and
         MIL-STD-810 are the usual authorities; **neither is catalogued**, so
         both are acquisition candidates, NOT citations (Cn).
  **Status (doc audit 2026-11-30):** blocked on five missing inputs (environment, mass, mounting, material, allowables).
- [ ] 16.4h **(NEW) Design the panel mounting scheme.** Per 16.4f this is
      what decides vibration survival, and it does not exist in any document.
      Requirement: **both panels independently mounted to nacelle structure**,
      so neither is cantilevered off the other through the joint. Applies to
      both faceted options. Must precede any fatigue assessment.
- [x] 16.4i **Functional partition measured 2026-09-01 — the joint is
      SIGNAL-ONLY, which reverses 16.4c's conclusion.**
      `builds/6s/50A/CAN_485_faraday_faceted/` instantiated;
      `kicad/tools/partition_panels.py` seeds both panels by function and
      propagates the rest by net majority to a fixed point. Result:
      **19 interconnect nets** — 18 Default plus GND, whose L-side is
      decoupling and logic only (no power-stage part). **No 50 A crosses**;
      the pack path runs J5A → Q1/Q3/Q5 → phases → shunts → J5B wholly
      inside Panel P. **No Isolated net crosses** either — both transceivers
      sit on Panel L, so the barrier never reaches the joint and the
      "no facet can meet 31.86 mm" problem of 16.4e is sidestepped.
      **Consequence:** 16.4c's "separate boards only" verdict was a property
      of cutting the EXISTING layout geometrically, not of faceting. With the
      functional partition **both faceted options are viable again**, and the
      choice reverts to the flex-standard gate (16.2), which only rigid-flex
      must clear.
      Panel P 30 parts / widest 22.75 mm (SH1); Panel L 35 parts / widest
      13.48 mm (U4); both fit the 23.98 mm strip. U6–U8 are assigned to
      Panel P deliberately so the joint carries amplified ADC_Ix rather than
      the noise-sensitive differential shunt pairs.
      **Still open:** placement (16.5), SH1's 0.6 mm/edge margin (16.4e),
      whether VREF_MID should be generated locally on Panel P instead of
      crossing the joint.
- [x] 16.5 **Initial placement done 2026-09-05, both egress variants.**
      `docs/tools/facet_placement.py` shelf-packs each panel from the
      partition, at a 23.00 mm strip width (tightened from the 23.98 mm
      reference figure per the repo owner). Built for BOTH egress parents:
      `builds/6s/50A/CAN_485_faraday_sameend_faceted/` (from the same-end
      parent) and `builds/6s/50A/CAN_485_faraday_faceted/` (from the
      opposite-end parent, renamed from the sameend-derived build that
      previously held this name — see each README's opening note). Both
      produce **identical** panel results — Panel P 30 parts / 23.00 x
      89.51 mm, Panel L 35 parts / 23.00 x 61.68 mm — confirming Form
      Factor and Wire Egress are independent axes on this design.
      **SH1 fit resolved by rotation, not re-selection:** 22.75 mm
      un-rotated left 0.25 mm total margin against 23.00 mm (16.4e);
      rotated 90 deg it presents 17.15 mm across the strip with 5.85 mm
      margin. **Not re-verified: whether the rotated can still shields the
      same physical area relative to the switching node** — flagged
      explicitly in both READMEs, not assumed clean.
      Verified: 0 courtyard overlaps (65 parts, geometric check), 0 DRC
      errors on both boards (43-48 silkscreen warnings, 184 unconnected —
      both expected on an unrouted, repositioned board), board format
      unchanged at `version 20241229` / `"9.0"` on both outputs (KiCad
      9.0.2 throughout, not advanced to KiCad 10).
      **This is a placement floor, not a routing-aware layout** — the
      packer is a greedy largest-area-first row-packer with no routing or
      thermal awareness; a routing-aware pass will likely produce
      different panel lengths. Length is confirmed as the component-driven
      dimension per the Form Factor axis's own column.
      **Tool debugging note:** the pcbnew 9.0.2 (Debian) binding segfaults
      at process exit after bulk zone/track/drawing removal unless
      `item.thisown = False` is set post-`Remove()` — see
      `docs/solutions/architecture-patterns/pcbnew-bulk-removal-segfault.md`
      and the new `CLAUDE-MEMORY.md` entry. The crash lands after
      `Save()` already wrote a correct file; every "crashed" output was
      verified by reload before being trusted.
      **Still open:** routing, stackup (15.2), interconnect part selection,
      SH1's rotated shielding geometry, host envelope (16.3), mounting
      scheme (16.4h).
- [!] 16.6 **Re-run `conductor_sizing.py`** for the re-laid geometry; no
      "TBD" copper weight.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).

**Sequencing.** 16.3 → 16.4d → 16.4e → 16.4 → 16.4b → 16.4c → 16.4h → 16.2 (only if 16.4c picks rigid-flex) → 16.5 →
16.6. 16.4f/16.4g are findings, not tasks; 16.4h is the task they raise. 16.3 first because an
unconfirmed host envelope makes the rest speculative.

**Scope note.** This is a NEW layout sharing the BOM, not a variant of the
flat board — estimated 24 x 105–115 mm against the current 32.00 x 76.10 mm.
True curved rigid FR-4 does not exist; the laminate is pressed flat, so
"curved" means faceted, whether the facets are joined by flex hinges or are
separate boards with an interconnect.

## 17. Holding Brake Axis (added 2026-09-17)

**Goal.** Record the holding-brake output as a build axis with a Fail-state
column, because a spring-applied brake's fail behaviour is a safety property
of the build, not a part number. First instance: §18.

- [x] 17.1 Holding Brake sheet added to `docs/decision-matrix.xlsx` by
      `docs/tools/add_holding_brake_axis.py` (rows `None` /
      `Low-side solenoid driver, spring-applied`; Fail-state column;
      TPL7407L [66] as the driver); Legend updated; JSON re-exported and
      `decision_matrix_to_json.py --check` passes; root `README.md` Build
      Options lists the axis.
- [x] 17.2 Same script resolves the Motor sheet's Brushed (DC) row (12.6.a)
      and adds the `Magnetic absolute (SPI/SSI)` Shaft Sensor row
      (AEAT-8800-Q24 [64]); the Amperage sheet carries the brushed override
      note (bridge row overrides its FET/driver/shunt/CSA columns).
- [ ] 17.3 Add the axis to the build-skill parameter space (§14) when that
      skill is written; `unresolved_cells()` already refuses nothing on the
      driver row (the solenoid itself is a host-side part outside the axis).

**Sequencing.** Done except 17.3, which waits on §14.

## 18. Build — 6S / 10A / BRUSHED / CAN-FD+RS-485 / Isolation (Serenity nacelle tilt)

**Goal.** The Serenity-UAV nacelle-tilt controller as a build instance of
this platform, replacing a proposed LibreServo_v4 variant (Serenity-UAV
`docs/plans/2026-09-17-001-feat-tilt-controller-open-secure-esc-build-plan.md`).
State on 2026-09-17: **schematic + BOM readiness** — ERC 0 errors / 0
warnings, netlist verified, no PCB.

- [x] 18.1 Datasheets and citations: DRV8874 [62], DRV8874-Q1 [63],
      AEAT-8800-Q24 [64], TPS54560B [65], TPL7407L [66] held locally;
      `ti.com/lit` fetches succeed again (1.13).
- [x] 18.2 Symbols and footprints: `DRV8874_Q1`, `TPS54560B`, `TPL7407L`,
      `AEAT_8800_Q24`, `MSPM0G3518_Q1_RHB_TILT` specs (all pin maps
      VERIFIED); TI PWP0016J and DDA0008B footprints from TI's own land
      patterns (`symbols/tools/gen_ti_powerpad_footprints.py`);
      `gen_kicad_symbol.py` gains a kiutils-free emitter.
- [ ] 18.3 **(High) Complete the BOM values and the unselected parts** —
      buck inductors L1/L2 and catch diodes D1/D2 (≤ 4 mm height on the
      web-facing side; primary datasheets required), buck design values per
      [65] §8.2 (UVLO, RT, FB, compensation), ITRIP / RIPROPI / VREF against
      the 20D's 2.9 A stall ([63] Eq. 3), connector part numbers J1–J8
      against the Serenity harness spec. Every line reads `UNVERIFIED` or
      `pending` in the build README until then.
      **2026-12-28:** L1/L2 (Vishay IHLP2525CZER100M01 [81]), D1/D2 (Vishay
      SS5P6 [82]), UVLO, RT, FB, ITRIP, RIPROPI and VREF set in the
      generator. **Two schematic faults found and fixed the same day:** U3 VCC
      sat on 3V3 but needs 4.5–5.5 V ([10] p. 15; the 19.4.aa defect), so U8
      (LMR51410YF [75], as the 70 A build) now makes 5 V and U9 (TPS7A2033P
      [76]) makes 3V3; `RS485_TXD` leaves the
      MCU on PA0, an open-drain pin, and had no pull-up ([44] p. 100), so R33
      was added. Output capacitors [83] and compensation set; U3/U4 decoupling
      added. **Area:** the parts covered 94 % of the one usable face (91 %
      before these fixes). Soldered wire pads for J1–J8, 0402 passives and the
      smaller 5 V buck bring it to 63 %. Still open: the harness-side plugs.
- [ ] 18.4 **(High) Country of origin** for DRV8874-Q1, TPS54560B, TPL7407L
      and AEAT-8800-Q24 — fab and assembly sites are not in any datasheet;
      obtain vendor COO statements or distributor COO documents
      (`docs/brushed-component-sourcing-verification.md` §5).
- [ ] 18.5 AEAT-8800-Q24 land pattern: verify the KiCad stock QFN-24 footprint
      against Broadcom's Figure 17 (raster; numbers not extractable by
      pdftotext — read the rendered page).
- [ ] 18.6 **PCB layout** inside the 42.9 × 36.5 mm host envelope: isolated
      rows on the long axis (`isolation_envelope.py` passes at 36.5 mm with
      a 7 mm widest part), 4 mm component height on one face and a bare
      back face, connectors on the aft/inboard edges only, thermal vias
      under the PWP pad (~2 W at stall), conductor sizing for 3 A
      (`conductor_sizing.py`; IPC-2152 [46] still unread), DRC clean at
      `--severity-error` with the `.kicad_dru` via rule and its negative
      control; then a human-arranged view of the label-wired schematic.
      **2026-12-28:** routed, all 90 parts on one face, DRC 0 errors, negative
      control reported (`kicad/README.md` "Layout"). Later the same
      day: U3/U4 pads now leave 7.60 mm against 7.5 mm, and the power copper
      passes `kicad/tools/copper_rating.py`. Still open: heat of U5, U6, L1 and
      D1, a layout review by a qualified person, a wire fit check, and the
      arranged schematic view.
- [ ] 18.7 Firmware per the build README's "Firmware requirements" (see 8.7
      and 12.3.a.i); the brake-release command class and the AES-CMAC path
      depend on 13.1.f and 13.1.j (13.1.i closed 2026-12-05).
- [ ] 18.8 Bench: the Serenity-side items BRK-4 (solenoid, hold-in voltage),
      BRK-5 (hold / release under load) and BRK-6 (engage into motion at
      max slew) are owned by Serenity-UAV `airframe/fuselage-mid/WBS.md`;
      this build's acceptance references them.

**Sequencing.** 18.3 → 18.4 (parallel) → 18.6 → gerbers; 18.7 independent
after 13.1.e; 18.5 any time.

## 19. Build — 6S / 70A / CAN-FD+RS-485 / Faraday / Faceted (Serenity 64 mm nacelle, issue 23)

**Goal.** ESC A and ESC B for the Serenity-UAV 64 mm nacelle bays. Plan:
`docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md` (U1–U19).
**2026-11-22: issue 23's G1 envelope is INVALID** (Serenity-UAV `3d23e68`,
skin-ray bug). Do not place or route before Gate E.
**2026-12-06:** Gate E opened on the issue 23 re-issue; placement now waits on Gate P (19.7.c).

- [x] 19.1 U1 Setup + baseline; NASA-STD-8739.4A cited [69] (2026-11-22).
- [ ] 19.1.a UNVERIFIED — needs primary source (see TODO.md): NASA-STD-8739.4A Chg 3 Table 7-1 copy ([69] is Chg 4).
- [x] 19.2 Owner ruling: `[67]` is assigned twice in `REFERENCES.md`.
  **Closed (doc audit 2026-11-30):** owner ruling 2026-11-30: CNAF M-3710.7 keeps [67]; the Würth WE-SHC 3670110 frame moves to [74] (REFERENCES.md, tag history note).
- [x] 19.3 U2 `docs/tools/bay_partition_fit.py` + 43 tests (2026-11-28).
- [ ] 19.3.a UNVERIFIED — needs primary source (see TODO.md): `bay_lists/esc70_needs.json` area needs (analytical).
- [ ] 19.3.b UNVERIFIED — needs primary source (see TODO.md): 1.43 mm barrier inset (50 A pin inset) for 70 A.
- [ ] 19.3.c UNVERIFIED — needs primary source (see TODO.md): lateral width floor uses 50 A widest part (12.90 mm).
- [x] 19.4 U3–U6 70 A power design, BOM, parts, modular schematic. (2026-11-29; open children are listed below.)
- [x] 19.4.a U3 power-stage delta, `docs/tools/esc70_power_stage.py` + tests (2026-11-28).
- [ ] 19.4.b UNVERIFIED — needs primary source (see TODO.md): 70 A phase-copper widths hold the 50 A density; IPC-2152 [46] unread.
- [ ] 19.4.i Saturn PCB Toolkit [70] (third-party, not IPC-2152): pour-only phase copper does not fit the bay. Conductor: C110 bar X5, with 16 AWG round wire X4 as the fallback (19.4.o, BW-1; supersedes KTD9); U4 area model: saves 645 mm² (UNVERIFIED); U4 source part, U11 temperature, Gate P adopt.
- [ ] 19.4.j UNVERIFIED — needs primary source (see TODO.md): WE-SHC 3671209 cover height is "1.7 ref." only; assembled height unproven.
- [ ] 19.4.k U4 open: bulk cap candidate KEMET C1210C335K5RACAUTO passes 1.90 mm [71] (count and capacitance: U6); Belden 8013 16 AWG is the X4 fallback conductor (19.4.o, BW-1), height nominal only [72] (UNVERIFIED, QQ-W-343G not read); stock captured (README §4.1a); country of origin not in the DigiKey API.
- [x] 19.4.n U5 symbols and footprints: INA240_PW, WSLP2512_0m5, KEMET 1210, Belden wire land (2026-11-29).
- [x] 19.4.o Owner decided 2026-11-29 (brief BW-1): X5 rectangular C110 bar, X4 round-wire fallback.
- [ ] 19.4.p Source a bare C110 bar about 1.3 × 1 mm (up to 2.0 mm wide) cut to 22 mm; MWS 14 AWG square [73] bare supply unconfirmed.
- [!] 19.4.m 50 A parent: WSLP2512 spec uses stock R_2512; [23] p.2 gives 3.05 x 3.68 mm pads, 1.27 mm gap for 0.0005–0.0049 ohm. Owner decision.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 19.4.l U4 result: one bay per ESC does not fit even with bars (−413 mm² with no copper runs, UNVERIFIED bay 19.6.a). Keep two bays.
  **Status (doc audit 2026-11-30):** a recorded result; re-check at Gate E (19.6).
  **Re-checked 2026-12-06 (U8):** the re-issue confirms ESC A power at 1,440 mm² per face, so the ESC A result stands. ESC B now has a 2,040 mm² power bay under its H1 housing; by hand, one board there leaves only +29 mm² per face and fails at a few % growth (`docs/design-70a-nacelle64-partition.md` §6). Two bays stay recommended; owner's call at Gate P.
- [ ] 19.4.c UNVERIFIED — needs primary source (see TODO.md): TPHR8504PL RDS(ON) at V_GSH 9 V min; 1.65 hot ratio is a Fig. 8.9 graph read.
- [ ] 19.4.d Bench-tune f_sw (24 kHz default), IDRIVE 450/900 mA, 100 ns dead time (U17).
- [ ] 19.4.e UNVERIFIED — needs primary source (see TODO.md): six-step commutation; add QF2822 datasheet (57.0 A max sustained, owner) to REFERENCES.md.
- [!] 19.4.f 50 A parent: the INA240A4 (200 V/V) linear range is too small for 50 A. The 7.25 A figure assumed the README's 1 mΩ; the schematic has 0.5 mΩ (12.5.d), which scales to about 14.5 A. Owner fix.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [ ] 19.4.g Switching loss uses typical Q_SW/Q_oss/Q_rr; dead-time term omits the DRV8353 handshake; refine in U11.
- [ ] 19.4.h U7: ADC VR+ = VDD (internal 2.5 V VREF cuts INA240A1 range to 85 A); DRV8353 VDS_OCP backstop level.
  **2026-11-30 (U7):** `firmware/isense/` scales for VR+ = VDD. Still open: the platform shall configure VR+ = VDD (MCU target build not set up yet); the ADC transfer function code = V_in × 4096 / VR+ is UNVERIFIED (read the ADC chapter of the TRM [39], held locally as `docs/datasheets/slau846e.pdf`; `firmware/README.md` §2.1); the DRV8353 VDS_OCP backstop level is not yet set. Also UNVERIFIED (carried from 19.4.w and U7 review): the TIMA_FAL2 (PA27) to TIMA0 PWM fault-shutdown routing and its polarity (read [39]); PA7's state through MCU reset (R9 pull-down assumes high-impedance or low); the 3V3 rail tolerance, which sets the counts-per-amp error; the shunt's worst-case temperature rise at 70 A (an 80 °C judgement call sets the 72.3 A trip ceiling, for U11 to confirm). See `firmware/README.md` §2–§3.
  **2026-12-05 (U8 sprint, TRM [39] read locally):** three items settled. (1) ADC transfer function: N_ADC = (2ⁿ − 1) × (V_in + 0.5 LSB) / VR+, LSB = VR+ / 2ⁿ ([39] §18.2.1 Eq. 22–23 p. 979). `firmware/isense/` now uses 4095 codes per VR+ (was 4096); the trip count stays 869 counts, now 70.029 A (was stated as 70.012 A); 270 host checks pass, and a planted 4096 mutant fails 5 of them. (2) TIMA fault routing: the three external fault pins connect to every TIMA module, so TIMA_FAL2 (PA27) can shut down TIMA0 PWM; enable FSCTL.FEX2EN and set FCTL.FSENEXT2 = 0 for active low, which matches the open-drain nFAULT ([39] §34.2.6.2 pp. 2106–2107, Table 34-65 p. 2172, Table 34-88 p. 2208; [44] p. 45 names the pin "Timer fault input 2"). (3) PA7 through reset: after POR, at application start, it is Hi-Z with no internal pull ([39] §2.4.1.2 p. 233, §8.2.1 p. 614, Table 8-5 pp. 619–620), and it carries no BSL function on RHB ([44] Table 6-4 p. 35), so the R9 pull-down holds DRV_ENABLE low. Still open on this line: the platform VR+ = VDD setting (no MCU target build); the DRV8353 VDS_OCP backstop level; the 3V3 tolerance (blocked on 19.4.u, owner); the shunt temperature rise (U11); and the I/O state while VDD is below the POR threshold, which [39] and [44] do not state (UNVERIFIED — needs primary source (see TODO.md)).
- [x] 19.4.t U6 hierarchical schematic for ESC A and ESC B: forked from the 50 A committed schematic by `builds/6s/70A/tools/fork_70a_schematic.py`; ERC 0 errors, 0 warnings; isolator-sheet move changes only interconnect pins 20–24 (2026-11-29).
- [ ] 19.4.q UNVERIFIED — needs primary source (see TODO.md): six KEMET C1210C335K5RACAUTO (19.8 µF nominal) on VM is a judgement call. [21] Table 21 p. 67 asks ≥ 10 µF VM-rated (CVM2); X7R capacitance at 25.2 V DC bias is not in [71]. U11/U13 shall confirm the effective bulk capacitance and count.
- [!] 19.4.r 50 A parent (owner): C5 (CPH–CPL) is 2.2 nF; [21] Table 21 p. 67 recommends 47 nF VDRAIN-rated. The 70 A builds use 47 nF. 50 A build not changed (owner direction, U6 kickoff).
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [!] 19.4.s 50 A parent (owner): DRV8353S VREF (pin 24) connects only to C7; [21] §7.3 p. 11 requires V_VREF 3–5.5 V. The 70 A builds tie VREF to 3V3. 50 A build not changed.
  **Frozen (doc audit 2026-11-30):** 50 A work, held by owner direction (U6 kickoff §3; 19.4.y).
- [x] 19.4.u No on-board 3V3 source in the 50 A logic side or the 70 A fork: 3V3 is a PWR_FLAG rail fed only through J1 (SWD) pin 3 and, on the power board, J7. A flight supply for 3V3 (regulator from VM) is not designed. Owner decision; it blocks bench power-up from the pack (U17).
  **Load audit 2026-12-05** (owner chose option B, a DRV8353R-family driver with its integrated buck, "as long as it meets the amperage requirements"; `docs/tools/logic_rail_budget.py`, 7 tests): the worst-case 3V3 load is **602 mA** against the buck's 350 mA rating ([21] p. 1; switch current limit 0.41 A min, §7.5 p. 17). **Option B cannot supply the whole rail.** The isoPower isolators take 490 mA of it (U3 ADM3055E VCC 260 mA max, [10] Table 1 p. 5; U4 ADM2582E 230 mA max at 54 Ω, [9] Table 1 p. 3). Everything else totals 112 mA (32 % of the rating): MCU 80 mA (absolute-maximum bound, [44] §7.1 p. 51; no run-mode maximum in §7.5), OPTIGA 15 mA (software-limited; no datasheet maximum, [45] Table 11 p. 20: UNVERIFIED — needs primary source (see TODO.md)), INA240 3 × 2.6 mA, VREF 2.5 mA, U3 VIO 5 mA, six pull-ups 2 mA. Owner decision reopened: how the isolators are powered (see 19.4.aa).
  **Owner decision 2026-12-06: option 1**, one buck VM → 5 V and an LDO 5 V → 3V3; the DRV8353S stays. Parts selected and verified from local PDFs: TI LMR51410YFDBVR buck (1 A, 1.1 MHz, SOT-23-6, [75]) and TPS7A2033PDQNR LDO (300 mA, ±1.5 %, X2SON 1 × 1 mm, [76]). `logic_rail_budget.py` `option1()` checks them: buck 604 mA of 1 A; peak inductor current 787 mA against the 1.25 A minimum limit; 5 V window 4.91–5.24 V; LDO 112 mA of 300 mA, junction 66 °F (37 °C) above ambient. Specification: `builds/6s/70A/CAN_485_faraday_faceted/README.md` §6.7. Still open: draw it in both 70 A schematics (fork generator, own hierarchical sheet, U3 and U4 VCC to 5 V); the inductor (19.4.ab).
  **Closed 2026-12-06:** drawn in both 70 A schematics on `/Power board/Logic supply/` (U9, L1, U10, R15, R16, C28–C33) by `fork_70a_schematic.py`; U3/U4 VCC on 5V; interconnect pin 19 carries 5V in partition L. Symbols and footprints generated from the OEM land drawings (`symbols/tools/gen_70a_supply_footprints.py`, 13 tests, 4 planted mutants caught). ERC 0 errors, 0 warnings at every severity, both builds, both partitions; fork tests 31 pass. Passive MPNs carried to 19.4.ad.
- [x] 19.4.aa 70 A fork and 50 A parent: U3 (ADM3055E/ADM3057E) pin 3 VCC is tied to 3V3, but it is an "isoPower Power Supply, 4.5V to 5.5V" ([10] Pin Function table p. 15; "requires a nominal 5V supply", p. 23); Table 1 p. 5 is specified only for 4.5 V ≤ VCC ≤ 5.5 V. The isolated CAN-FD side is out of specification as drawn. Found by the 19.4.u load audit, 2026-12-05. Owner decision: add a 5 V rail for U3 VCC, or choose a CAN isolation scheme that runs from 3.3 V. The 50 A parent is not changed (owner direction).
  **2026-12-06 (owner, option 1 of 19.4.u):** the 70 A fork gets a 5 V rail; U3 and U4 VCC move to it when the schematic is drawn. The 50 A parent stays frozen with this defect.
  **Closed for the 70 A fork 2026-12-06:** U3 and U4 VCC on 5V (19.4.u). Also found and fixed in the fork: no isolator supply pin had the local decoupling its pin table asks for ([10] p. 15; [9] p. 8); C34–C41 added. The 50 A parent keeps both defects (frozen, owner direction).
- [ ] 19.4.ae **(High)** 70 A builds, RS-485 logic levels; found 2026-12-28 on the 10 A build. (1) `RS485_TXD` is on U1 pin 1 (PA0), a 5 V tolerant open-drain pin that needs a pull-up to output high ([44] p. 100); the netlist has none, so the UART cannot transmit. (2) U4 VCC is on 5V, where DE, RE and TxD need 0.7 × VCC = 3.5 V ([9] Table 1 p. 3), above the 3.3 V that `RS485_DE_RE` (U1 pin 10) drives. `RS485_RXD` is on PA1, also 5 V tolerant, so its 5 V swing is allowed ([44] §7.1). Proposed: a pull-up on `RS485_TXD`, and U4 VCC back to 3V3 (specified 3.0–5.5 V), after checking the 300 mA LDO against U4's 230 mA maximum. The 50 A parent uses the same pin for `RS485_TXD`; it is frozen.
- [ ] 19.4.ad Select MPNs for the logic-supply passives and the isolator decoupling (C28–C41, R15, R16); values are cited ([75] pp. 15, 18; [76] p. 5; [9] p. 8; [10] p. 15). Confirm the effective capacitance of C28 (2.2 µF, rated ≥ 50.4 V) and C31 (10 µF / 16 V) under DC bias against their datasheets, and heights against the bay caps.
- [x] 19.4.ab UNVERIFIED — needs primary source (see TODO.md): the LMR51410 inductor, 10 µH ([75] Table 8-1 p. 15) with saturation current above 1.95 A ([75] pp. 6, 17) and height within the carrying board's bay cap. Coilcraft, TDK and Würth refused automated fetches on 2026-12-06; use the DigiKey API route (`docs/solutions/developer-experience/datasheets-via-distributor-api.md`) or an owner-supplied PDF.
  **Closed 2026-12-06:** DigiKey's API shortlisted 16 parts; the owner supplied the two Würth PDFs. Selected **Würth 74438336100** ([78]): 10 µH ±20 %, ISAT,30 % 3 A typ, 322 mΩ max, 3 × 3 × 2.0 mm max, AEC-Q200 Grade 1; about 6.8 µH worst case at the 1.95 A limit (curve read, judgement on the Isat definition). Alternate 74438335100HT ([77], 1.5 mm max) leaves only 6.16 µH. `logic_rail_budget.py` checks it (14 tests).
- [x] 19.4.ac Owner ruling: every Würth datasheet in the 70 A BOM (WE-SHC 3670209/3671209 [51], [52]; WE-MAPI 74438336100 [78]) states that the parts are "neither designed nor intended for use in areas such as military, aerospace, aviation" and that Würth "must be informed about the intent of such usage before the design-in stage". The board flies on a UAV. Options: inform Würth and get its agreement, or replace the Würth parts. Found 2026-12-06.
  **Closed 2026-12-06 (owner):** record the notice as a Note call-out; it does not disqualify the parts. Recorded in `builds/6s/70A/CAN_485_faraday_faceted/README.md` §6.7.
- [x] 19.4.w 50 A parent and 70 A fork (owner): DRV_ENABLE and DRV_nFAULT reach no MCU pin. ENABLE is held high by R9 whenever 3V3 is present; nFAULT is pulled up by R11 only. The MCU cannot disable the driver in hardware or take a fault interrupt; U7 can only poll SPI. Owner decision: assign U1 GPIOs.
  **2026-11-29 finding:** the cause is the U1 symbol, not the package, footprint or routing. `symbols/MSPM0G3518_Q1_RHB.kicad_sym` declares 28 pins and leaves out RHB pads 11 (PA7), 26 (PA22), 30 (PA26), 31 (PA27) and thermal pad 33, all present on the footprint ([44] Fig. 6-6 p. 14). Proposed: ENABLE → pin 11 PA7; nFAULT → pin 31 PA27 (TIMA_FAL2, PF5, [44] Table 6-2 p. 23), or pin 30 PA26 (TIMA_FAL0). Diagram: `docs/briefs/2026-11-29-drv-enable-nfault-routing.svg`. UNVERIFIED — needs primary source: that TIMA_FAL2 or TIMA_FAL0 drives the TIMA0 PWM fault shutdown, and its polarity (TRM [39], held locally as `docs/datasheets/slau846e.pdf`; carried on 19.4.h). Owner decisions open: the pin choice; whether R9 stays a pull-up; the thermal pad 33 net.
  **Closed 2026-11-29 (owner):** the U1 symbol now lists all 32 pads plus EP 33. The 70 A fork wires ENABLE to pin 11 (PA7) and nFAULT to pin 31 (PA27), makes R9 a 10 kΩ pull-down to GND, and ties EP 33 to GND. Pins 26 and 30 are no-connect. ERC passes at every severity, with no errors or warnings, on both 70 A builds. The 50 A parent is unchanged (owner direction). Still open, carried on this line: the TIMA_FAL2-to-TIMA0 fault routing and polarity (UNVERIFIED, TRM). **Settled 2026-12-05 from [39]; see 19.4.h.**
- [ ] 19.4.x U10/U13: each INA240 IN− and DRV8353S SNx shall be Kelvin-connected to its shunt's ground pad ([22] §9.3.2 p. 23, §11.1.1 p. 24). The U6 netlist puts them on plain GND, so DRC cannot catch a non-Kelvin route; add a net tie or a separate sense net before layout.
- [ ] 19.4.y Owner 2026-11-29: the four 50 A and the 10 A projects are renamed `*.kicad_pro.wip` so KiCad CI skips them; each board still has open DRC errors. Rename back to `.kicad_pro` when its DRC is clean to restore CI coverage. **2026-12-28:** the 10 A project is renamed back (DRC 0 errors); the four 50 A projects remain `.wip`.
- [x] 19.4.z 70 A fork, inherited from the 50 A parent (owner): each INA240's REF1 and REF2 sit on `VREF_MID`, a shared 10 kΩ / 10 kΩ divider (R4, R5), and the outputs are read single-ended. [22] §8.4.3.4 p. 15 does not recommend single-ended use in this configuration. ESC B README §1.1 describes the midsupply connection ([22] §8.4.3.2 p. 14), which does not match the netlist. Options: rewire to midsupply and remove R4 and R5, or route `VREF_MID` to spare ADC pin 26 (PA22) or 30 (PA26) and subtract it in firmware. The R4/R5 tolerance is not on the schematic. See `firmware/README.md` §4.
  **Closed 2026-11-30 (owner):** rewired to the midsupply connection, REF1 to GND and REF2 to 3V3 on U6–U8 ([22] §8.4.3.2 p. 14, §9.2.1.2 p. 20); R4 and R5 removed; interconnect pin 19 is now `SPARE_19` (no-connect). ERC passes at every severity, with no errors or warnings, on both 70 A builds and both partitions. The 50 A parent is unchanged (owner direction).
- [ ] 19.4.v Judgement call: each switch position's two FETs share one DRV8353S gate output with no per-FET gate resistor (as the U3 table and the parent). No primary source checked for parallel-FET gate damping; U13/U15 review.
- [x] 19.5 U7 Firmware 70 A limit and shunt scaling. Closed 2026-11-30: exit gate passed (handoff `docs/handoffs/2026-11-30-U7-firmware-70a-limit.md`); open follow-ups on 19.4.h.
- [x] 19.6 Gate E: corrected envelope on issue 23 (Serenity-UAV).
  **Status 2026-12-05:** not posted. The thread is Open-Secure-ESC issue 23 (Serenity-UAV's #23 is an unrelated closed PR); its only comment is the 2026-11-22 invalidation note.
  **Closed 2026-12-06 (owner):** Serenity-UAV posted the corrected envelope on Open-Secure-ESC issue 23 (comment 7461210877, commit `f3797cc`); the owner accepted it and opened Gate E. The envelope was reproduced exactly at `f3797cc` (covers rendered, `nacelle64_esc_outline.py` re-run). The re-issue omits the ESC B logic key-rib keep-out from Serenity's own WBS (S4.4); U8 includes it.
- [x] 19.6.a UNVERIFIED — needs primary source (see TODO.md): plan Gate E re-plan figures (commit msgs only).
- [~] 19.7 U8–U9 Partition trade (Gate P), hinge + interconnect.
  **2026-12-06 (U8 run):** `docs/design-70a-nacelle64-partition.md`. Recommended for Gate P: ESC A `axial_shared` (+191 / +68 mm² per face; ±10 % worst +27) and ESC B `isolators_on_power_shared` (+130 / +399; ±10 % worst +5), the latter conditional on 19.7.a. **CORRECTED 2026-12-06 (U8 doc review):** "±10 % worst +5" for ESC B is wrong; the sweep held the isolator group fixed. With it scaled, ESC B as drawn fails at the +10 % corner (−26 mm²); with the logic supply moved to the logic board it holds (+30 mm²). The audit now kills 37 of 37. Current figures: the design doc §3.2 and §7. CG shifts +0.005 in (+0.1 mm) A and −0.196 in (−5.0 mm) B. The U2 scorer under-charged `isolators_on_power` (it moved the barriers but not the isolators); corrected with an `isolator_group_mm2` need, and the audit kills 36 of 36 faults. Inputs: `bay_lists/issue23_reissue_f3797cc.json`, `bay_lists/esc70_needs_u8.json`.
  **2026-12-05 (U8 groundwork, Gate E still closed):** `docs/tools/partition_trade.py` ranks the options by worst-bay margin and sweeps both part-area needs ±10 % on an 11 × 11 grid. It refuses a bay list marked INVALID. 22 tests. `docs/tools/mutation_audit.py` planted 20 faults in `bay_partition_fit.py` and 11 in `partition_trade.py`; all 31 were killed, and the auditor's own tests show it reports a survivor. Not done: the U8 run itself, mass and CG per option (these need the Serenity-UAV harness at the corrected commit), and `docs/design-70a-nacelle64-partition.md`.
- [x] 19.7.a Isolator package heights, closed 2026-12-06: RW-20 (ADM2582E; ADM3057E) 2.35–2.65 mm seated [79] p. 1; RI-20-1 (ADM3055E) 2.36–2.64 mm [80] p. 1. Both are over the 0.079 in (2.0 mm) power-bay cap and within 2.65 mm. Earlier note: the ADM2582E half is closed: RW-20 is 2.35–2.65 mm seated [79] p. 1, over the 0.079 in (2.0 mm) power-bay cap, so ESC B's pick needs Serenity to raise the H1 power-bay housing over the isolator zone; under ESC A's 2.65 mm logic cap U4 fits with no margin.
- [x] 19.7.b Ruled by the owner 2026-12-06: the CAN and RS-485 isolated domains shall be kept isolated from each other. The shared-barrier options are out (`bay_partition_fit.SEPARATE_DOMAINS`; design doc §8). The spacing between the domains is 19.7.h.
- [ ] 19.7.d UNVERIFIED — needs primary source (see TODO.md): LMR51410 efficiency at about 3.0 W out from VM (6S) to 5 V, for the power-board loss bound (`docs/design-70a-nacelle64-partition.md` §5.1); owner U12.
- [ ] 19.7.e Outer-face and end-allocation check (U8 doc review, 2026-12-06): the scorer pools both faces and checks area only. Show that the outer face of ESC B power holds the isolator group and every part over 1.1 mm, and which end of the board holds the isolated zone clear of the pack pads (forward) and phase pads and interconnect (aft); re-score with the real barrier shape. Same outer-face check for ESC A logic.
**2026-12-06 (U8 sprint close):** doc review (adversarial, coherence, feasibility) applied; ESC B's pick now carries the logic-supply move and the 19.7.e check. Handoff: `docs/handoffs/2026-12-06-U8-partition-trade-gate-p.md`. U8 stays open on Gate P.

- [x] 19.7.f Closed 2026-12-06 (owner: the smallest package with the pins and ratings): U3 = ADM3057E, ADM3057EBRWZ, RW-20 ([10] Table 4 p. 10, p. 27; [79]); both 70 A schematics regenerated, ERC 0/0. Was: U3 variant decides the footprint (owner, with 12.5.bh): the 70 A builds carry `ADM3055E/ADM3057E` on the RW-20 footprint `SOIC-20W_7.5x12.8mm_P1.27mm`, and the U8 needs assume it. An ADM3055E is RI-20-1, 15.20–15.54 mm long [80] against 12.60–13.00 mm [79]; choosing it needs a new footprint, a larger `isolator_group_mm2`, and a re-score.
- [ ] 19.7.g Net check before any `split` (owner rule 2026-12-06: no new power or connection issue): list the non-isolator logic parts whose nets already cross the interconnect, and their area. ESC B `isolator_per_board` fits only if at least 108 mm² per face can move this way (design doc §8).
- [x] 19.7.h Ruled by the owner 2026-12-06: one shared barrier, with a 7.5 mm (0.295 in) gap, lead to lead, between the CAN and RS-485 domains on its far side. Scored as `*_shared_gap` (design doc §8.1). ESC A `axial_shared_gap` is +191 / +41 mm² per face; ESC B `isolators_on_power_shared_gap` is +102 / +399. Both fit at nominal. Neither meets ±10 % (worst corner −3 and −57). Width at the barrier: 33.73 mm needed against a 34 mm row, if the row is one board at the barrier (KTD6). **2026-12-07:** on the adopted `82176f3` envelope ESC A holds ±10 % (+190 mm² worst; design doc §8.3); placement uses the lengthwise form of this barrier (design doc §8.1, build README §7).
- [x] 19.7.j Closed 2026-12-06 (owner): accepted as-is, with no more area from Serenity. The ±10 % shortfall is a recorded deviation. Hinge rule: the hinge is not a board edge unless routing proves otherwise. Was: Owner: for the §8.2 picks, either accept the ±10 % shortfall as a recorded deviation, or ask Serenity for more area (ESC A logic about 3 mm² per face, ESC B power about 57 mm² per face, plus margin). Also settle KTD6: if the bay hinge is a board edge, an RW-20 needs 14.29 mm on the 14 mm panel.
- [!] 19.7.i **2026-12-07:** the owner adopted Serenity's issue 23 update (`82176f3`): ESC A H1 housings, both ESC A bays full rectangles, 0.104 in outer cap in all bays. The owner said to ask for what we need, so a 0.105 in (2.67 mm) outer cap was requested on issue 23 (comment 7470992385) to clear RW-20's 2.65 mm max [79]; waiting on Serenity. ESC A now holds ±10 % (+190 mm² worst; design doc §8.3). Earlier text: Owner: Serenity request on issue 23. Record the owner's 0.104 in (2.65 mm) outer cap in both bays of each ESC (ruled 2026-12-06; issue 23 does not show it yet). Ask for more ESC A area, at least 93 mm² per face nominal, because no partition fits with the domains kept apart. Optionally ask for more ESC B logic area (108 mm² per face). Also send the key rib, the CG shifts and the loss split. Draft only until the owner approves it.
- [ ] 19.7.l SAE fasteners (owner 2026-12-07; `AGENTS.md` §1.4): no 70 A board has a fastener hole. Serenity's ESC cover and bay fasteners are still M3 (`nacelle_esc_bay.scad` 132-146 at `ca75fe85`). Conversion to #4-40 requested on issue 23 (comment 7471222602); re-check board clearance when Serenity posts the new boss geometry.
- [ ] 19.7.m Interconnect harness (sprint-close review 2026-12-07): wire gauge; per-pin current (3V3; 5V isoPower on ESC A from [9]/[10], or UNVERIFIED); the single GND return beside ADC_IU/IV/IW and the PWM lines, and the resulting sense-error budget; whether a flat wire can reach the inner rows of the 4 x 6 grid; the J7 wire height on ESC A power's inner face (1.1 mm cap).
- [ ] 19.7.n Wire exits and U9 tests (review 2026-12-07): the phase and pack wires (J4, J5; 6 mm² at 7 mm OD) exceed the radial stack, so they need an axial exit at the board end; plan U9's bend-radius (R7, 3 x OD) and harness-reserve tests have not run. Add an outer-cap check to `build_70a_pcb.py` (2.64 mm power, 2.65 mm logic). The wire-pad 3.0 mm height is a flag value.
- [ ] 19.7.o Isolation verification (review 2026-12-07): CAN_H/CAN_L have no differential-pair class (plan U14 requires it); no DRC clearance rule of >= 7.6 mm between the isolated net groups and the rest, so U14's barrier negative control cannot run; the isolated copper sits 0.3 mm from the board edge, so state the board retention and housing material (insulator, with source) or pull the copper back; the height stack-up (solder, board bow, housing tolerance) for U3/U4 under the requested 0.105 in cap (19.7.i).
- [ ] 19.7.k ESC B power does not place: 7 tall parts (C19-C23, U8, U9) do not fit its outer face (brief OF-1, `docs/briefs/2026-12-07-esc-b-power-outer-face.md`). Owner 2026-12-07: size the bus capacitance (19.4.k), then re-pack with U8 under SH1 and low-profile bulk capacitors (each cited) for any gap; keep SH1. ESC A power, ESC A logic and ESC B logic are placed (DRC 0 errors) and are routed first.
**2026-12-07 (U9–U14 sprint close):** exit gate not passed: U12 thermal not run, U13 pours and U14 zero-unrouted open, ESC B power not placed (19.7.k). Code-review fixes to the fan-out (`65b243b`); boards re-routed: ESC A power 73/146, ESC A logic 64/96, ESC B logic 26/47, 0 DRC errors. Handoff: `docs/handoffs/2026-12-07-U9-U14-placement-routing.md`.
- [x] 19.7.c Gate P closed 2026-12-06 (owner): ESC A `axial_shared_gap`, ESC B `isolators_on_power_shared_gap` (design doc §8.2). Was: Gate P (owner): pick the partition per ESC (`docs/design-70a-nacelle64-partition.md` §7); record the pick and date there and here. Also for the owner: approve an issue 23 reply to Serenity with the omitted key rib, the ESC A loss split (§5.1) and the CG shifts (§5).

- [ ] 19.8 U10–U14 Placement, thermal, routing.
- [ ] 19.9 U15–U16 Independent review, fab release (Gate F).
- [ ] 19.10 U17–U19 Procedures, bench (Gate Q), qualification.
