# Build: 6S / 70A / CAN-FD + RS-485 / Faraday / Opposite-end egress / Faceted (ESC B)

Governed by [`AGENTS.md`](../../../../AGENTS.md). Plan:
[`docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md`](../../../../docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md)
(U3). Index: `TODO.md` §19.4. Tier notes: [`../README.md`](../README.md).

**Parent build (plan KTD5):**
[`../../50A/CAN_485_faraday_faceted/`](../../50A/CAN_485_faraday_faceted/).
This build changes the power stage only. Protocol, EMI hardening, logic panel
and egress pattern stay as the parent's.

**ESC B, the aft motor.** Pack and signal leads exit forward; phase leads exit
aft.

**Sibling:** [`../CAN_485_faraday_sameend_faceted/`](../CAN_485_faraday_sameend_faceted/)
(ESC A). Both boards use the same power stage. The parent pair's placement
runs showed that wire egress moves only the terminals, not the parts or the
partition (50 A parent README §1).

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
| Wire Egress | Opposite-end (pack and signal forward, phases aft) | yes |
| Form Factor | Faceted, two bays (Serenity-UAV `esc70_design.json`) | yes |

## 1. Power-stage design delta from 50 A

Every value below comes from
[`docs/tools/esc70_power_stage.py`](../../../../docs/tools/esc70_power_stage.py).
Its module docstring lists each source by tag and page. Tests:
`docs/tools/test_esc70_power_stage.py`.

| Item | 50 A parent | 70 A (this build) | Source |
| --- | --- | --- | --- |
| FETs | TPHR8504PL, 1 per position (6) | TPHR8504PL, **2 per position (12)** | [49] §6.1 p. 3; Serenity-UAV `esc70_design.json` |
| RDS(ON), per FET | 0.85 mΩ max at V_GS 10 V | same; 1.40 mΩ at 257 °F (125 °C) | [49] §6.1 p. 3; ×1.65 from Fig. 8.9 p. 6 (graph read) |
| Shunt, per phase | WSLP2512, 1 mΩ | **WSLP2512, 0.5 mΩ (±1.0 %)** | [23] p. 1 |
| Current-sense amp | INA240A4 (200 V/V); see TODO 19.4.f | **INA240A1 (20 V/V)** | [22] Table 5-1 p. 3 |
| Gate driver | DRV8353S | DRV8353S, settings below | [21] pp. 13–14 |

### 1.1 Current sense (R1, R2)

The INA240 runs from the 3.3 V MCU rail, with REF1 and REF2 setting the
output midpoint to VS/2 = 1.65 V for bidirectional sensing ([22] §8.4.3 p. 13). The
MCU ADC input range is 0 V to VDD ([44] §7.12.1 p. 64). Gain error is
specified only for GND + 50 mV ≤ V_OUT ≤ VS − 200 mV ([22] §7.5 p. 5). So the
usable swing is ±1.45 V, limited by the upper rail.

The ADC reference shall be VR+ = VDD, the same 3.3 V rail as the INA240 VS,
which makes the measurement ratiometric ([44] §7.12.1 p. 64). With the
internal 2.5 V VREF instead, the output clips at 2.5 V: the linear range falls
to 85 A (1.21× headroom) and the count size changes. U7 shall set the ADC
reference to match.

| Part | Gain | Swing at 70 A | Linear to | Fits 70 A? |
| --- | --- | --- | --- | --- |
| **INA240A1** | 20 V/V | **0.700 V** | **145.0 A** | **yes, 2.07× headroom** |
| INA240A2 | 50 V/V | 1.750 V | 58.0 A | no |
| INA240A3 | 100 V/V | 3.500 V | 29.0 A | no |
| INA240A4 | 200 V/V | 7.000 V | 14.5 A | no |

INA240A1 resolves 80.6 mA per 12-bit ADC count ([44] p. 1). Its linear range
reaches 145 A, so firmware (U7) can see an overcurrent well past the 70 A
limit.

> **WARNING** — Do not fit INA240A2, A3 or A4 with the 0.5 mΩ shunt. Their
> output saturates below 70 A (A2 at 58 A), so a firmware overcurrent
> threshold at or near 70 A never trips and the current loop loses control.
> The FETs may then be destroyed in flight, with loss of thrust.

The shunt's component TCR is ±400 ppm/°C for 0.5–0.99 mΩ ([23] p. 2). Over a
144 °F (80 °C) rise, that is up to ±3.2 % gain error. U7 should decide whether
firmware compensates for it.

### 1.2 Gate drive (DRV8353S, SPI settings)

| Setting | Value | Source | Basis |
| --- | --- | --- | --- |
| IDRIVEP_HS/LS | 0111b, 450 mA | [21] p. 13 | Judgement call: bench-tune start (TODO 19.4.d) |
| IDRIVEN_HS/LS | 0111b, 900 mA | [21] p. 14 | Judgement call: bench-tune start (TODO 19.4.d) |
| DEAD_TIME | 01b, 100 ns | [21] p. 13 | Digital delay added after the V_GS handshake ([21] §8.3.1.4.2 pp. 36–37); bench-tune start (TODO 19.4.d) |
| TDRIVE | 11b, 4000 ns (reset default); shall be ≥ 01b (1000 ns) | [21] p. 13; §8.3.6.5 p. 52 | 2 × Q_G / IDRIVEP = 458 ns to full V_GS; a gate not at level by t_DRIVE latches a gate-drive fault |
| PWM frequency | 24 kHz | — | Engineering default; no repo value exists (TODO 19.4.d) |

Each position has two FETs on one gate output, so each edge moves
2 × Q_SW = 46 nC ([49] §6.3 p. 3, typ.). That gives a 102 ns rise and a
51 ns fall.

The gate supplies set a ceiling on the PWM frequency, by the method of [21]
§9.2.1.2.1 p. 68 (Eq. 11–12). [21] p. 13 specifies V_GSH at I_VCP up to
25 mA. With three high-side positions switching each period (the SVPWM bound)
at 2 × Q_G = 206 nC each, the ceiling is **40.5 kHz**. The low-side gates
draw the same charge from VGLS (I_VGLS to 25 mA, [21] p. 13), so the same
ceiling applies to both supplies. Six-step switches one position, which
triples the ceiling.

V_GSH is 9 V min at the V_M = 15 V row, the highest row [21] tabulates. [49]
tabulates RDS(ON) at 4.5 V and 10 V only, and this design uses the 10 V
figure. UNVERIFIED — needs primary source (see TODO.md) (19.4.c).

### 1.3 Loss (R3, R8, R9)

The model is six-step with synchronous rectification, at the 25.2 V pack
maximum ([14]) and 24 kHz. At any instant one high-side position and one
low-side position carry the full current, and only the PWM leg switches. The
switching, Q_oss and Q_rr terms use typical charges, because [49] publishes
no maximum. They are first-order estimates (TODO 19.4.g). The dead-time term
counts t_DEAD only. It leaves out the V_GS handshake interval and the
100–200 ns the DRV8353 adds on a high-side-to-low-side transition ([21]
§8.3.1.4.2 p. 37), so it is a lower bound.

| Term, W | 44 A sustained (OD-3) | 57.0 A at 24 V (R3) | 60 A for 10 s (R3) | 70 A rating (R1) |
| --- | --- | --- | --- | --- |
| FET conduction | 2.72 | 4.56 | 5.05 | 6.87 |
| Switching (V·I·t) | 2.04 | 2.64 | 2.78 | 3.25 |
| Q_oss | 0.10 | 0.10 | 0.10 | 0.10 |
| Q_rr | 0.11 | 0.11 | 0.11 | 0.11 |
| Dead-time diode | 0.25 | 0.33 | 0.35 | 0.40 |
| Shunts (two conducting) | 1.94 | 3.25 | 3.60 | 4.90 |
| Phase pours (two conducting) | 3.44 | 5.78 | 6.40 | 8.71 |
| **Total** | **10.60** | **16.77** | **18.39** | **24.35** |
| Serenity harness | 16.83 | 28.25 | 31.30 | 42.61 |

The 44 A sustained case is the owner's OD-3 record in Serenity-UAV
`tools/esc70_design.json` (`_notes`, 2026-11-12). It is not a datasheet value. The 44 A case and the six-step model are
UNVERIFIED — needs primary source (see TODO.md) (19.4.e). Gate energy (about 0.10 W per switched position pair) is outside this total.
The DRV8353's own dissipation, including its VGLS regulator and charge-pump
losses from V_M, is higher and is not computed here (U11).

**Why the total is 18.26 W below the harness's 42.6 W at 70 A.** The test
`test_difference_from_harness_is_fully_explained` checks this decomposition
exactly:

| Term | Harness | This model | Change, W |
| --- | --- | --- | --- |
| FET conduction | 12 FETs, each at I/2 (all six positions) | 2 positions conduct | −13.74 |
| Phase pours | 3 pours at full I | 2 pours at full I | −4.36 |
| Pour-to-terminal gap fill | 8.92 W, scaled from 50 A | 0: terminals on the pour layer | −8.92 |
| Switching, Q_oss, Q_rr, dead time | not modelled | 3.86 | +3.86 |
| Shunts | not modelled | 4.90 | +4.90 |
| **Net** | 42.61 | 24.35 | **−18.26** |

The harness charges every position as if it conducted continuously. That is a
deliberate upper bound for its thermal check, and U11 should keep using it
there. The gap-fill row is a layout requirement on U10/U12: each phase
terminal shall sit on the same layer as its pour (`conductor_sizing.py`,
"Cheapest fix"). If a layer change stays, the 8.92 W returns.

### 1.4 Shunt rating

The worst-case shunt carries the full current: 2.45 W at 70 A, 1.80 W at
60 A, 0.97 W at 44 A. WSLP2512 is rated 3.0 W at 158 °F (70 °C) ([23] p. 1).
The derating curve on [23] p. 2 falls to zero at 338 °F (170 °C). Read as a
straight line, 2.45 W is allowed only up to about 191 °F (88 °C). This line
reading is a judgement call.

> **CAUTION** — At 70 A, the 0.5 mΩ shunt exceeds its derated rating if the
> ambient around it runs above about 191 °F (88 °C); [23] p. 2 derates
> against ambient. U11 shall report the board temperature next to the shunt
> at 70 A and at 60 A for 10 s, and the terminal temperature against the
> 338 °F (170 °C) operating limit ([23] p. 2).

### 1.5 Phase copper

Each width below holds the 50 A design's current density of 61,800 A/in²
(95.8 A/mm²), at 2 oz (0.00274 in, 0.0696 mm), using `conductor_sizing.py`'s
copper constants.

| Current | Cross-section | 2 oz width | Pour loss, 0.866 in (22 mm) long |
| --- | --- | --- | --- |
| 44 A | 0.000711 in² (0.459 mm²) | 0.260 in (6.60 mm) | 1.96 W |
| 57.0 A | 0.000922 in² (0.595 mm²) | 0.337 in (8.55 mm) | 2.53 W |
| 60 A | 0.000970 in² (0.626 mm²) | 0.354 in (9.00 mm) | 2.67 W |
| 70 A | 0.001133 in² (0.731 mm²) | 0.413 in (10.50 mm) | 3.11 W |

The loss column is per pour. The loss table in §1.3 keeps the 50 A pour
(0.295 in, 7.50 mm, wide), as the Serenity harness does
(`pour_squares_rel` 1.0). The board carries one pour per phase, sized for the
70 A row (0.413 in, 10.50 mm). The narrower 50 A pour overstates that pour's
loss at every current, so the §1.3 pour row is an upper bound. The per-case
widths above hold the current density at each current; they are not separate
pours.

The 50 A current density is itself unvalidated: IPC-2152 [46] has not been
read. Every width here is UNVERIFIED — needs primary source (see TODO.md)
(19.4.b). These are not IPC-2152 results.

## 2. Budgets (R9)

| Budget | Value |
| --- | --- |
| Loss | 24.35 W at 70 A; 18.39 W at 60 A; 10.60 W at 44 A. Assumes phase terminals on the pour layer; +8.92 W at 70 A otherwise (§1.3). |
| Mass | Shunts: 3 × 0.000140 lbm (0.0636 g) = 0.000421 lbm (0.191 g) ([23] p. 1). FET mass is not in [49]; U4 sources it. |
| Clearance | None yet: no layout |

## 3. Not done in U3

- **ngspice was not run.** The repo holds no TPHR8504PL SPICE model. The
  switching terms stay first-order until U11 (TODO 19.4.g).
- **No temperatures.** The script stops at watts. R8 is U11's.
- **DC-bus copper** (pack terminals to the FETs) is not sized here.
- **Firmware** current limit and shunt scaling are U7's (TODO 19.5).
