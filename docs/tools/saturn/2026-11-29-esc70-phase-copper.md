# 70 A phase copper: Saturn PCB Toolkit results

> **THIRD-PARTY TOOL RESULTS — NOT IPC-2152.** Every value on this page comes
> from Saturn PCB Toolkit V8.48 [70], a third-party calculator that
> implements its own "IPC-2152 with modifiers" method. It is not the
> standard: IPC-2152 [46] has not been read. Any value derived from this
> page shall say that it derives from [70]. All of it is
> UNVERIFIED — needs primary source (see TODO.md) (19.4.b).

Run 2026-11-29 by Claude Opus 5.5 (Anthropic; model named here as a one-time,
owner-authorized exception), at the owner's direction, for plan U3. The tool
was driven by script under Wine 11.0. Each result was read off the "Conductor
Current" field by OCR, and a screenshot check confirmed the inputs. Not
human-reviewed.

## Inputs (Conductor Properties tab, IPC-2152 with modifiers mode)

| Input | Value | Basis |
| --- | --- | --- |
| Conductor layer | External | Phase pours are on an outer layer (50 A parent) |
| Base copper / plating | 2 oz / bare (2.80 mil total, per the tool) | 2 oz in Serenity `esc70_design.json` |
| Conductor length | 866 mil (0.866 in, 22 mm) | 50 A pour length |
| PCB thickness | 62 mil (0.062 in, 1.6 mm) | `pcb_t` in `esc70_design.json` |
| Plane present | Yes: 0.5/1 oz plane, 8 mil (0.008 in, 0.20 mm) away | Judgement call: stackup not defined (TODO 15.2) |
| Ambient | 77 °F (25 °C) | Same design ambient as the Serenity harness |
| Substrate | FR-4 STD (Tg 266 °F (130 °C), tool default) | Tool default |
| Solve | Width bisected until the solved current is within 0.5 mil of the target | — |

## Results: width of one 2 oz external conductor

Widths are the solver's mil values; the metric figures are converted from
the unrounded mil value, so they can differ from the rounded inch value by
0.01 mm.

| Current | 36 °F (20 °C) rise | 54 °F (30 °C) rise | 81 °F (45 °C) rise |
| --- | --- | --- | --- |
| 57.0 A sustained | 1.824 in (46.33 mm) | 1.152 in (29.27 mm) | 0.855 in (21.71 mm) |
| 60 A | 1.992 in (50.60 mm) | 1.256 in (31.90 mm) | 0.931 in (23.66 mm) |
| 70 A | 2.598 in (66.00 mm) | 1.626 in (41.30 mm) | 1.206 in (30.63 mm) |

## Sensitivity

| Case | Width |
| --- | --- |
| U3's 70 A pour, 0.413 in (10.50 mm), at 36 °F (20 °C) rise | carries 24.05 A |
| No plane, 54 °F (30 °C) rise, 57.0 A | 2.507 in (63.68 mm) |
| No plane, 54 °F (30 °C) rise, 70 A | 3.538 in (89.87 mm) |
| Half the current per conductor, 54 °F (30 °C) rise: 28.5 / 30 / 35 A | 0.362 / 0.394 / 0.510 in (9.18 / 10.00 / 12.94 mm) |
| Half the current per conductor, 81 °F (45 °C) rise: 28.5 / 30 / 35 A | 0.268 / 0.292 / 0.378 in (6.82 / 7.42 / 9.60 mm) |

The half-current rows model splitting each phase across both outer faces.
The tool treats each conductor as isolated, so it does not count the heat
the two faces add to one board. Read those rows as a lower bound on the
width of each face.

## What this means (stated as judgement)

- **By this tool, U3's density-based widths are far too narrow.** The 0.413 in
  (10.50 mm) pour carries about 24 A at a 36 °F (20 °C) rise, not 70 A.
- **No tabulated case fits one conductor inside the 0.787 in (20 mm) power
  bay** (`w_power`): even 57.0 A at an 81 °F (45 °C) rise needs 0.855 in. A
  phase split across both faces at 81 °F (45 °C) needs 0.268–0.378 in per
  face.
- **The tool models still air and steady state.** The ESC runs in EDF
  airflow, which this method does not credit. 60 A for 10 s is a transient,
  so a steady-state width overstates it. Both effects make these widths
  conservative, by an amount this page cannot estimate.
- U10 (placement) and U11 (thermal) shall use these as the third-party
  bound. Gate P shall reconsider the per-face phase split and the copper
  weight.
