#!/usr/bin/env python3
"""70 A power-stage design delta: FETs, shunts, current sense, gate drive, loss.

Governed by AGENTS.md. Plan: docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-
sprint-plan.md, unit U3 (requirements R1, R2, R3, R8, R9). AI-generated
(Claude Opus 5.5 (Anthropic; model named here as a one-time, owner-authorized exception, 2026-11-29)), 2026-11-28. Not human-reviewed.

WHAT THIS COMPUTES
------------------
For the accepted 70 A design (2 TPHR8504PL per switch position, one 0.5 mOhm
WSLP2512 shunt per phase, DRV8353S gate driver, one INA240 per phase), and for
each current case in CASES:

  * the INA240 output at the case current, against the linear output range;
  * the power-stage loss, term by term, in W;
  * the 2 oz phase-copper cross-section that holds the 50 A design's current
    density, from `conductor_sizing.py`'s copper constants.

It also reproduces the Serenity-UAV harness figure of 42.6 W at 70 A
(`tools/esc80_cooptimize.py` `thermal_tch`) and states why it differs.

SOURCES (every datasheet value below carries its tag and page)
--------------------------------------------------------------
[49] TPHR8504PL datasheet, Rev. 5.0.A: Sec. 6.1 p. 3 RDS(ON) 0.85 mOhm max
     at VGS 10 V, ID 50 A; Sec. 6.3 p. 3 Qg 103 nC, QSW 23 nC, Qoss 85.4 nC
     (all typ.); Sec. 6.4 p. 4 Qrr 93 nC typ., VDSF -1.2 V max at 150 A;
     Fig. 8.9 p. 6 RDS(ON) vs Ta.
[21] DRV8353 datasheet SLVSDY6A: p. 13 VGSH 9-12 V (VM 15 V, IVCP to 25 mA),
     tDEAD 50/100/200/400 ns, IDRIVEP table; p. 14 IDRIVEN table.
[22] INA240 datasheet SBOS662C: Table 5-1 p. 3 gains 20/50/100/200 V/V;
     Sec. 7.5 p. 5 gain error specified for GND + 50 mV <= VOUT <= VS - 200 mV.
[23] WSLP datasheet 30122: p. 1 WSLP2512 3.0 W at 70 C, 0.5 mOhm offered
     (+/-1.0 %); p. 2 TCR +/-400 ppm/C for 0.5-0.99 mOhm.
[44] MSPM0G351x-Q1 datasheet SLASFA6B: Sec. 7.12.1 p. 64 ADC input range
     0 V to VDD.
[14] Molicel INR-21700-P42A, p. 1 (single-page datasheet): 4.2 V charge
     voltage, so 6S max is 25.2 V.

JUDGEMENT CALLS (AGENTS.md Sec. 4; stated, not sourced)
------------------------------------------------------
  * RDS_HOT_RATIO = 1.65 is a graph read of [49] Fig. 8.9 (VGS 10 V curve,
    about 0.67 mOhm at 25 C to 1.1 mOhm at 125 C). It is applied to the MAX
    RDS(ON). It matches the Serenity harness value. Bench-verify (U17).
  * Gate drive: VGSH is 9 V min at the VM = 15 V row, the highest VM row
    [21] tabulates. RDS(ON) at 9 V is not tabulated (only 4.5 V and 10 V).
    The 10 V figure is used.
    UNVERIFIED — needs primary source (see TODO.md) (19.4.c).
  * F_SW = 24 kHz is an engineering default. No PWM frequency is set anywhere
    in this repo. The VCP ceiling below bounds it.
  * IDRIVE 450 mA source / 900 mA sink and 100 ns dead time are starting
    settings for bench tuning, not optimised values.
  * Commutation: six-step with synchronous rectification. At any instant one
    high-side and one low-side position carry the full motor current; only
    the PWM leg switches. FOC/SVPWM would change the switching terms.
  * The case currents are taken as the current in the conducting phases.
    The 57.0 A sustained case is the QF2822-2300KV maximum sustained
    current, per the owner from the motor datasheet (2026-11-29); that
    datasheet is not yet in REFERENCES.md. The six-step model:
    UNVERIFIED — needs primary source (see TODO.md) (19.4.e).
  * Phase-copper widths hold the 50 A current density, not an IPC-2152
    result: UNVERIFIED — needs primary source (see TODO.md) (19.4.b).
  * Switching, Qoss and Qrr terms use TYPICAL charges; no max is published.
    They are first-order estimates; the plan's ngspice check (U11) refines
    them.

Usage:
    python3 docs/tools/esc70_power_stage.py [--fsw-khz 24] [--json]
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from dataclasses import asdict, dataclass

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from conductor_sizing import (
    ALPHA,
    OZ_MM,
    RHO_20,
    pour_resistance,
)  # sibling tool, reused

# ── Design (Serenity-UAV tools/esc70_design.json, owner-accepted OD-3) ─────
FETS_PER_POSITION = 2
SHUNT_OHM = 0.5e-3  # R2; WSLP2512 0.5 mOhm offered [23] p. 1
COPPER_OZ = 2.0

# ── TPHR8504PL [49] ────────────────────────────────────────────────────────
RDS_MAX_25 = 0.85e-3  # ohm, Sec. 6.1 p. 3, VGS 10 V, ID 50 A
RDS_HOT_RATIO = 1.65  # Fig. 8.9 p. 6 graph read, 125 C / 25 C (judgement)
QG_C = 103e-9  # Sec. 6.3 p. 3, VGS 10 V, typ.
QSW_C = 23e-9  # Sec. 6.3 p. 3, typ.
QOSS_C = 85.4e-9  # Sec. 6.3 p. 3, VDS 20 V, typ.
QRR_C = 93e-9  # Sec. 6.4 p. 4, typ.
VSD_MAX_V = 1.2  # Sec. 6.4 p. 4, |VDSF| max at 150 A (a bound at lower I)

# ── DRV8353S [21] ──────────────────────────────────────────────────────────
IDRIVEP_A = 0.450  # p. 13, IDRIVEP_x = 0111b
IDRIVEN_A = 0.900  # p. 14, IDRIVEN_x = 0111b
T_DEAD_S = 100e-9  # p. 13, DEAD_TIME = 01b
I_VCP_MAX_A = 25e-3  # p. 13, VGSH test condition IVCP 0 to 25 mA

# ── INA240 [22], MCU ADC [44] ──────────────────────────────────────────────
INA240_GAINS = {"INA240A1": 20, "INA240A2": 50, "INA240A3": 100, "INA240A4": 200}
VS_V = 3.3  # INA240 supply = MCU VDD = ADC full scale (judgement; [44] p. 64)
OUT_LO_MARGIN_V = 0.050  # [22] p. 5, gain-error range lower edge
OUT_HI_MARGIN_V = 0.200  # [22] p. 5, gain-error range upper edge
ADC_BITS = 12  # [44] p. 1
SHUNT_P_RATED_W = 3.0  # [23] p. 1, at 70 C

# ── Bus ────────────────────────────────────────────────────────────────────
V_BUS_MAX = 6 * 4.2  # [14] p. 1; worst case for switching terms

# ── Copper (50 A baseline, builds/6s/50A/CAN_485_faraday) ──────────────────
POUR_W_50A_MM = 7.5
POUR_L_50A_MM = 22.0
I_50A = 50.0

# ── Current cases, A ───────────────────────────────────────────────────────
CASES = {
    "sustained 57.0 A (R3, motor max)": 57.0,
    "motor 60 A for 10 s (R3)": 60.0,
    "rating 70 A (R1)": 70.0,
}

# ── Serenity harness, tools/esc80_cooptimize.py + nacelle_esc_thermal.py ───
HARNESS_P_POUR_50A = 6.67  # W, three pours at 2 oz, 50 A
HARNESS_P_GAP_50A = 4.55  # W, pour-edge gap fill, 50 A


def _positive(name: str, value: float) -> float:
    """Refuse a non-numeric, boolean or non-positive input (see the U2 learning)."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a number > 0, got {value!r}")
    return float(value)


def rds_hot() -> float:
    """Per-FET RDS(ON) at the 125 C design channel temperature, ohm."""
    return RDS_MAX_25 * RDS_HOT_RATIO


def position_r() -> float:
    """Resistance of one switch position (FETs in parallel), ohm."""
    return rds_hot() / FETS_PER_POSITION


# ── Current sense ──────────────────────────────────────────────────────────
@dataclass
class Sense:
    part: str
    gain: int
    v_out_swing: float  # |VOUT - REF| at the test current, V
    v_out_limit: float  # usable |VOUT - REF| before the gain-error range ends
    linear_full_scale_a: float
    headroom: float  # linear_full_scale_a / test current
    fits: bool
    amps_per_lsb: float


def sense(gain: int, current_a: float) -> Sense:
    """INA240 bidirectional output (REF = VS/2) against its linear range."""
    current_a = _positive("current_a", current_a)
    _positive("gain", gain)
    ref = VS_V / 2
    limit = min((VS_V - OUT_HI_MARGIN_V) - ref, ref - OUT_LO_MARGIN_V)
    swing = current_a * SHUNT_OHM * gain
    full = limit / (SHUNT_OHM * gain)
    lsb = (VS_V / 2**ADC_BITS) / (SHUNT_OHM * gain)
    parts = [k for k, g in INA240_GAINS.items() if g == gain]
    if not parts:
        raise ValueError(f"gain must be one of {sorted(INA240_GAINS.values())}")
    part = parts[0]
    return Sense(part, gain, swing, limit, full, full / current_a, swing <= limit, lsb)


def choose_gain(current_a: float, min_headroom: float = 1.25) -> Sense:
    """Highest INA240 gain whose linear range covers current_a x min_headroom."""
    if _positive("min_headroom", min_headroom) < 1:
        raise ValueError(f"min_headroom must be >= 1, got {min_headroom!r}")
    all_gains = [sense(g, current_a) for g in sorted(INA240_GAINS.values())]
    ok = [s for s in all_gains if s.fits and s.headroom >= min_headroom]
    if not ok:
        raise ValueError(f"no INA240 gain covers {current_a} A x {min_headroom}")
    return ok[-1]


# ── Gate drive ─────────────────────────────────────────────────────────────
def switching_times() -> tuple[float, float]:
    """(rise, fall) of one position's VDS edge: n x QSW / IDRIVE, seconds."""
    q = FETS_PER_POSITION * QSW_C
    return q / IDRIVEP_A, q / IDRIVEN_A


def vcp_fsw_ceiling(positions_switching: int = 3) -> float:
    """Highest PWM frequency the charge pump sustains, Hz.

    Each high-side turn-on draws n x Qg from VCP. Three positions switching
    per period (SVPWM) is the bound; six-step switches one.
    """
    return I_VCP_MAX_A / (positions_switching * FETS_PER_POSITION * QG_C)


# ── Loss ───────────────────────────────────────────────────────────────────
@dataclass
class Loss:
    case: str
    current_a: float
    conduction_w: float
    switching_w: float
    qoss_w: float
    qrr_w: float
    dead_time_w: float
    shunt_w: float
    shunt_each_max_w: float
    pour_w: float
    total_w: float
    harness_w: float


def loss(case: str, current_a: float, fsw_hz: float) -> Loss:
    """Six-step, synchronous rectification, at V_BUS_MAX and the given f_sw."""
    i = _positive("current_a", current_a)
    f = _positive("fsw_hz", fsw_hz)
    n = FETS_PER_POSITION
    t_r, t_f = switching_times()
    cond = 2 * i**2 * position_r()  # one HS + one LS position conduct
    sw = 0.5 * V_BUS_MAX * i * (t_r + t_f) * f  # the PWM leg only
    qoss = n * QOSS_C * V_BUS_MAX * f
    qrr = n * QRR_C * V_BUS_MAX * f
    dead = 2 * VSD_MAX_V * i * T_DEAD_S * f
    # Two low-side shunts can carry I at once (LS phase + freewheel); bound.
    shunt = 2 * i**2 * SHUNT_OHM
    pour = 2 * i**2 * pour_resistance(COPPER_OZ, POUR_W_50A_MM, POUR_L_50A_MM)
    total = cond + sw + qoss + qrr + dead + shunt + pour
    return Loss(
        case=case,
        current_a=i,
        conduction_w=cond,
        switching_w=sw,
        qoss_w=qoss,
        qrr_w=qrr,
        dead_time_w=dead,
        shunt_w=shunt,
        shunt_each_max_w=i**2 * SHUNT_OHM,
        pour_w=pour,
        total_w=total,
        harness_w=harness_total(i),
    )


def harness_total(current_a: float) -> float:
    """The Serenity harness loss: 12 FETs each at I/2, 3 pours, gap; no switching."""
    i = _positive("current_a", current_a)
    k = (i / I_50A) ** 2
    fets = 6 * FETS_PER_POSITION * (i / FETS_PER_POSITION) ** 2 * rds_hot()
    return fets + (HARNESS_P_POUR_50A + HARNESS_P_GAP_50A) * k


# ── Copper ─────────────────────────────────────────────────────────────────
def j_50a() -> float:
    """Current density of the 50 A phase pour, A/mm^2 (unvalidated, see [46])."""
    return I_50A / (POUR_W_50A_MM * COPPER_OZ * OZ_MM)


def copper(current_a: float) -> dict[str, float]:
    """2 oz phase cross-section and width that hold the 50 A current density."""
    i = _positive("current_a", current_a)
    area = i / j_50a()
    w = area / (COPPER_OZ * OZ_MM)
    return {
        "current_a": i,
        "area_mm2": area,
        "width_2oz_mm": w,
        "pour_w_at_width": i**2 * pour_resistance(COPPER_OZ, w, POUR_L_50A_MM),
    }


# ── Soldered copper bar on the phase pour (owner option, 2026-11-29) ───────
# Resistance and loss only. No temperature: neither IPC-2152 [46] nor the
# third-party tool [70] models a solid bar, so temperature is U11's.
COPPER_TEMP_C = 85.0  # same assumed copper temperature as conductor_sizing.py
BAR_OPTIONS_MM = ((1.0, 1.0), (2.0, 1.0))  # (width, height); 1 mm fits the 2.0 mm cap
BAR_LAND_OVERHANG_MM = 0.3  # judgement call; same as esc70_bar_area.LAND_OVERHANG_MM


def bar_resistance(width_mm: float, height_mm: float, length_mm: float) -> float:
    """DC resistance of a solid copper bar at COPPER_TEMP_C, ohm."""
    w = _positive("width_mm", width_mm)
    h = _positive("height_mm", height_mm)
    length = _positive("length_mm", length_mm)
    rho = RHO_20 * (1 + ALPHA * (COPPER_TEMP_C - 20.0))
    return rho * (length * 1e-3) / (w * h * 1e-6)


def phase_path(
    pour_w_mm: float, bar_w_mm: float | None, bar_h_mm: float | None
) -> float:
    """Phase conductor resistance: 2 oz pour, with an optional bar in parallel."""
    r_pour = pour_resistance(
        COPPER_OZ, _positive("pour_w_mm", pour_w_mm), POUR_L_50A_MM
    )
    if bar_w_mm is None and bar_h_mm is None:
        return r_pour
    if bar_w_mm is None or bar_h_mm is None:
        raise ValueError("give both bar_w_mm and bar_h_mm, or neither")
    r_bar = bar_resistance(bar_w_mm, bar_h_mm, POUR_L_50A_MM)
    return 1 / (1 / r_pour + 1 / r_bar)


# Belden 8013 16 AWG solid tinned bus wire, owner choice 2026-11-29 ([72] p. 1).
WIRE_D_MM = 1.3  # nominal; no tolerance given (UNVERIFIED, 19.4.k)
WIRE_DCR_OHM_PER_M = 13.5e-3  # nominal conductor DCR, 13.5 ohm/km


def wire_resistance(length_mm: float) -> float:
    """Belden 8013 resistance at COPPER_TEMP_C, ohm.

    [72] does not state the DCR reference temperature; 20 C is assumed
    (judgement call) and scaled with copper's ALPHA.
    """
    length = _positive("length_mm", length_mm)
    return WIRE_DCR_OHM_PER_M * (length * 1e-3) * (1 + ALPHA * (COPPER_TEMP_C - 20.0))


def wire_on_land() -> float:
    """Belden 8013 in parallel with its own 2 oz land, per phase run, ohm."""
    land = WIRE_D_MM + 2 * BAR_LAND_OVERHANG_MM
    r_pour = pour_resistance(COPPER_OZ, land, POUR_L_50A_MM)
    r_wire = wire_resistance(POUR_L_50A_MM)
    return 1 / (1 / r_pour + 1 / r_wire)


def bar_table() -> list[dict[str, float]]:
    """Per-phase resistance and loss for pour-only and pour-plus-bar options."""
    rows = []
    # Pour widths: the 50 A pour, the 70 A density-matched pour, and the bar's
    # own land (bar width + 2 x 0.3 mm, as esc70_bar_area.py charges for area).
    combos = [
        (pw, bar)
        for pw in (POUR_W_50A_MM, copper(70.0)["width_2oz_mm"])
        for bar in (None, *BAR_OPTIONS_MM)
    ] + [(bw + 2 * BAR_LAND_OVERHANG_MM, (bw, bh)) for bw, bh in BAR_OPTIONS_MM]
    for pour_w, bar in combos:
        r = phase_path(pour_w, *(bar or (None, None)))
        rows.append(
            {
                "pour_w_mm": pour_w,
                "bar_w_mm": bar[0] if bar else 0.0,
                "bar_h_mm": bar[1] if bar else 0.0,
                "r_ohm": r,
                **{f"w_at_{int(i)}a": i**2 * r for i in CASES.values()},
            }
        )
    return rows


def report(fsw_hz: float) -> dict:
    """Everything the README tables quote."""
    t_r, t_f = switching_times()
    pick = choose_gain(CASES["rating 70 A (R1)"])
    return {
        "fsw_hz": fsw_hz,
        "rds_hot_ohm": rds_hot(),
        "t_rise_s": t_r,
        "t_fall_s": t_f,
        "vcp_fsw_ceiling_hz": vcp_fsw_ceiling(),
        "sense_all_gains_70a": [asdict(sense(g, 70.0)) for g in INA240_GAINS.values()],
        "sense_choice": asdict(pick),
        "loss": [asdict(loss(k, v, fsw_hz)) for k, v in CASES.items()],
        "copper": [copper(v) for v in CASES.values()],
        "bars": bar_table(),
        "wire_on_land_ohm": wire_on_land(),
        "j_50a_a_per_mm2": j_50a(),
    }


def main(argv: list[str] | None = None) -> int:
    """Print the U3 tables."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fsw-khz", type=float, default=24.0)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        fsw = _positive("fsw_khz", a.fsw_khz) * 1e3
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    r = report(fsw)
    if fsw > r["vcp_fsw_ceiling_hz"]:
        print(
            f"warning: f_sw {fsw / 1e3:.1f} kHz exceeds the 3-position gate-supply"
            f" ceiling {r['vcp_fsw_ceiling_hz'] / 1e3:.1f} kHz",
            file=sys.stderr,
        )
    if a.json:
        print(json.dumps(r, indent=2))
        return 0
    print(f"70 A power stage, f_sw {fsw / 1e3:.0f} kHz, V_bus {V_BUS_MAX:.1f} V")
    print(f"RDS(ON) hot {r['rds_hot_ohm'] * 1e3:.3f} mOhm per FET")
    print(
        f"edges: rise {r['t_rise_s'] * 1e9:.0f} ns, fall {r['t_fall_s'] * 1e9:.0f} ns;"
        f" VCP ceiling {r['vcp_fsw_ceiling_hz'] / 1e3:.1f} kHz (3 positions)"
    )
    print("\nINA240 at 70 A (REF = VS/2):")
    for s in r["sense_all_gains_70a"]:
        print(
            f"  {s['part']}: swing {s['v_out_swing']:.3f} V of {s['v_out_limit']:.3f} V,"
            f" linear to {s['linear_full_scale_a']:.1f} A, fits {s['fits']}"
        )
    print(f"  chosen: {r['sense_choice']['part']}")
    print("\nLoss, W (six-step):")
    for x in r["loss"]:
        print(
            f"  {x['case']:<28} total {x['total_w']:6.2f}  harness {x['harness_w']:6.2f}"
            f"  (cond {x['conduction_w']:.2f}, sw {x['switching_w']:.2f},"
            f" shunt {x['shunt_w']:.2f}, pour {x['pour_w']:.2f})"
        )
    print(
        f"\nPhase copper, 2 oz, at the 50 A density {r['j_50a_a_per_mm2']:.1f} A/mm2:"
    )
    for c in r["copper"]:
        print(
            f"  {c['current_a']:5.1f} A: {c['area_mm2']:.3f} mm2,"
            f" {c['width_2oz_mm']:.2f} mm wide"
        )
    print("\nNOT an IPC-2152 result (see [46]); watts only, no temperatures.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
