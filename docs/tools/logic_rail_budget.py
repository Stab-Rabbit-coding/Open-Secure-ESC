#!/usr/bin/env python3
"""Worst-case load audit of the 70 A ESC logic supply (WBS 19.4.u).

Governed by AGENTS.md. Asked by the owner 2026-12-05: before adopting option B
(a DRV8353R-family gate driver, whose integrated LM5008A buck would make the
logic supply), check that the buck can carry the load.

WHAT IT CHECKS
--------------
Every part on the 3V3 net of the 70 A fork (netlist exported from
builds/6s/70A/CAN_485_faraday_faceted, 2026-12-05) is listed with its
worst-case supply current from its own datasheet. The sum is compared with
the DRV8353R buck: "2.5 to 75-V, 350-mA output capability" ([21] p. 1) and a
switch current-limit threshold of 0.41 A min ([21] §7.5 p. 17).

RULES
-----
- A datasheet MAXIMUM is used where one exists. Where the datasheet gives
  none, the bound used and why is stated in `basis`, and the load is flagged
  `unverified=True`; a typical value is never used as a worst case.
- Every regulator feeds all loads through one buck, so the input to any
  downstream linear regulator is counted at the full load current
  (a linear regulator passes its load current through; quiescent current of
  any such regulator is not included, because none is selected).
- The isolators' isoPower converters are counted at their own supply
  maxima; nothing on the isolated side is counted again.

FINDING THAT IS NOT A CURRENT
-----------------------------
U3 (ADM3055E/ADM3057E) pin 3 VCC is an "isoPower Power Supply, 4.5V to 5.5V"
([10] Pin Function table p. 15; "requires a nominal 5V supply", p. 23). The
netlist ties it to 3V3, in the 70 A fork and in the 50 A parent. See
WBS 19.4.aa.

OPTION 1 (owner, 2026-12-06)
----------------------------
One LMR51410YF buck from VM to 5 V [75], feeding both isoPower isolators and
a TPS7A2033P LDO to 3V3 [76]; the DRV8353S stays. option1() checks:
- buck output current against its 1 A rating ([75] p. 1, Table 4 p. 3);
- peak inductor current (load + half the Eq. 8 ripple at VIN max, nominal
  fSW) against the 1.25 A minimum high-side current limit ([75] p. 6);
- the on-time at VIN max against tON_MIN, 80 ns TYPICAL ([75] p. 5; no
  maximum is given, so this margin is reported, not proven);
- the 5 V window from VFB 0.788-0.812 V ([75] p. 5) and 1 % divider
  resistors (a design choice) against the ADM3055E VCC range 4.5-5.5 V
  ([10] p. 15) and the LDO input limit 6.0 V ([76] p. 6);
- the LDO load against 300 mA, with its ground current bounded by the 2 mA
  figure at 300 mA ([76] §5.5 p. 6), and its junction rise at RθJA
  166.1 °C/W for the DQN package ([76] p. 6).
VIN max is the 6S pack maximum, 25.2 V ([14]).

Usage:
    python3 docs/tools/logic_rail_budget.py [--json]
"""
# Authored by Claude (Anthropic) 2026-12-05. AI-generated; not human-authored.

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass

BUCK_RATED_MA = 350.0  # [21] p. 1, "350-mA output capability"
BUCK_ILIMIT_MIN_MA = 410.0  # [21] §7.5 p. 17, ILIMIT min 0.41 A (switch peak)
V_RAIL = 3.3
PULLUP_OHM = 10_000.0
PULLUPS = ("R6", "R7", "R11", "R12", "R13", "R14")  # 10 kΩ to 3V3 in the netlist


@dataclass(frozen=True)
class Load:
    ref: str
    part: str
    pin: str
    max_ma: float
    basis: str
    source: str
    needs_5v: bool = False
    unverified: bool = False


def loads() -> list[Load]:
    """Worst-case current of every load on the 3V3 net (70 A fork)."""
    out = [
        Load(
            "U1",
            "MSPM0G3518-Q1",
            "VDD",
            80.0,
            "absolute-maximum current into VDD, Tj -40 to 130 °C; §7.5 gives no "
            "run-mode maximum (CoreMark at 80 MHz is 11.2 mA typ at 125 °C, "
            "peripherals off)",
            "[44] §7.1 p. 51; §7.5.1 p. 54",
        ),
        Load(
            "U2",
            "OPTIGA Trust M",
            "VCC",
            15.0,
            "no maximum given (14.0 mA typ); footnote: supply current 'can be "
            "limited from 6mA to 15mA by software commands' -- 15 mA assumes "
            "firmware sets that limit",
            "[45] Table 11 p. 20",
            unverified=True,
        ),
        Load(
            "U3",
            "ADM3055E/ADM3057E",
            "VIO",
            5.0,
            "iCoupler current, normal mode, max",
            "[10] Table 1 p. 5",
        ),
        Load(
            "U3",
            "ADM3055E/ADM3057E",
            "VCC",
            260.0,
            "isoPower current, dominant state (fault), RL = 60 Ω, max; 220 mA max "
            "at 70 % dominant, 12 Mbps. Specified only for 4.5 V <= VCC <= 5.5 V",
            "[10] Table 1 p. 5; pin table p. 15",
            needs_5v=True,
        ),
        Load(
            "U4",
            "ADM2582E (worse of ADM2582E/ADM2587E)",
            "VCC",
            230.0,
            "ADM2582E supply current, 16 Mbps, 54 Ω between Y and Z, max "
            "(ADM2587E: 120 mA max at 120 Ω; no maximum at 54 Ω)",
            "[9] Table 1 p. 3",
        ),
        Load(
            "U5",
            "DRV8353S",
            "VREF",
            2.5,
            "VREF input current max, specified at VVREF = 5 V (not 3.3 V)",
            "[21] §7.5 p. 15",
        ),
    ]
    for ref in ("U6", "U7", "U8"):
        out.append(
            Load(
                ref,
                "INA240A1",
                "VS",
                2.6,
                "quiescent current max, TA = -40 to 125 °C",
                "[22] §7.5 p. 5",
            )
        )
    for ref in PULLUPS:
        out.append(
            Load(
                ref,
                "10 kΩ pull-up",
                "-",
                round(1000 * V_RAIL / PULLUP_OHM, 2),
                "line held low (worst case): 3.3 V / 10 kΩ",
                "Ohm's law",
            )
        )
    return out


def budget(items: list[Load] | None = None) -> dict:
    items = loads() if items is None else items
    total = sum(x.max_ma for x in items)
    iso = sum(x.max_ma for x in items if x.pin == "VCC" and x.ref in ("U3", "U4"))
    logic = total - iso
    return {
        "loads": [asdict(x) for x in items],
        "total_ma": round(total, 1),
        "logic_only_ma": round(logic, 1),
        "isolator_isopower_ma": round(iso, 1),
        "buck_rated_ma": BUCK_RATED_MA,
        "buck_ilimit_min_ma": BUCK_ILIMIT_MIN_MA,
        "total_fits": total <= BUCK_RATED_MA,
        "logic_only_fits": logic <= BUCK_RATED_MA,
        "logic_only_use_pct": round(100 * logic / BUCK_RATED_MA, 1),
        "needs_5v": sorted({f"{x.ref} {x.pin}" for x in items if x.needs_5v}),
        "unverified": sorted({f"{x.ref} {x.pin}" for x in items if x.unverified}),
    }


# -- Option 1: LMR51410YF buck to 5 V, TPS7A2033P LDO to 3V3 ---------------

VIN_MAX = 25.2  # 6S pack maximum, [14]
V5_NOM = 5.0
BUCK1_RATED_MA = 1000.0  # [75] p. 1 and Device Comparison Table p. 3
BUCK1_IPK_MIN_MA = 1250.0  # [75] §6.5 p. 6, IHS_PK(OC) min, LMR51410
BUCK1_TON_MIN_TYP_NS = 80.0  # [75] §6.5 p. 5, typical only
BUCK1_FSW_HZ = 1.1e6  # [75] Table 4 p. 3, "Y" variants (nominal)
BUCK1_L_H = 10e-6  # [75] Table 8-1 p. 15, 1100 kHz, 5 V, 1 A
VFB_MIN, VFB_MAX = 0.788, 0.812  # [75] §6.5 p. 5
RFBT, RFBB, R_TOL = 118e3, 22.1e3, 0.01  # [75] Table 8-1 p. 15; 1 % parts
ISO_VCC_MIN, ISO_VCC_MAX = 4.5, 5.5  # [10] pin table p. 15
LDO_VIN_MAX = 6.0  # [76] §5.5 p. 6 (tolerance test range to 6.0 V)
LDO_RATED_MA = 300.0  # [76] p. 1
LDO_IGND_BOUND_MA = 2.0  # [76] §5.5 p. 6, IGND at IOUT = 300 mA
LDO_DROPOUT_MAX_V = 0.140  # [76] p. 1, at 300 mA, VOUT = 3.3 V, DQN
LDO_RTHJA = 166.1  # [76] p. 6, DQN package
LDO_VOUT = 3.3
LDO_TOL = 0.015  # [76] §5.5 p. 6, DQN, VOUT >= 1.85 V

# Inductor, Würth 74438336100 [78] p. 1 (table) and p. 2 (typical curves,
# read from the page image; graph reads, not tabulated values). Alternate:
# 74438335100HT [77], 1.5 mm max, but only 6.16 µH worst case at the limit.
IND_L_TOL = 0.20  # ±20 %
IND_ISAT30_A = 3.0  # typ, 30 % inductance drop
IND_DCR_MAX_OHM = 0.322  # max at 20 °C
IND_L_AT_LIMIT_TYP_UH = 8.5  # typ at 1.95 A, p. 2 curve
IND_RISE_AT_RMS_K = 6.0  # typ at about 0.61 A, p. 2 curve
IND_L_FLOOR_UH = 6.1  # Eq. 9 floor with ripple ratio 0.6 at VIN max ([75] p. 17)


def v5_window() -> tuple[float, float]:
    """5 V rail min/max from VFB limits and 1 % divider resistors."""
    lo = VFB_MIN * (1 + RFBT * (1 - R_TOL) / (RFBB * (1 + R_TOL)))
    hi = VFB_MAX * (1 + RFBT * (1 + R_TOL) / (RFBB * (1 - R_TOL)))
    return lo, hi


def option1(items: list[Load] | None = None) -> dict:
    b = budget(items)
    ldo_out = b["logic_only_ma"]
    ldo_in = ldo_out + LDO_IGND_BOUND_MA
    buck_out = b["isolator_isopower_ma"] + ldo_in
    ripple_ma = (
        1000 * V5_NOM * (VIN_MAX - V5_NOM) / (VIN_MAX * BUCK1_L_H * BUCK1_FSW_HZ)
    )
    ipk = buck_out + ripple_ma / 2
    ton_ns = 1e9 * (V5_NOM / VIN_MAX) / BUCK1_FSW_HZ
    lo, hi = v5_window()
    pd_w = (hi - LDO_VOUT) * ldo_in / 1000
    rise = LDO_RTHJA * pd_w
    irms = (buck_out**2 + ripple_ma**2 / 12) ** 0.5
    l_lim = IND_L_AT_LIMIT_TYP_UH * (
        1 - IND_L_TOL
    )  # tolerance applied to the curve: judgement
    return {
        "buck_out_ma": round(buck_out, 1),
        "buck_use_pct": round(100 * buck_out / BUCK1_RATED_MA, 1),
        "buck_ok": buck_out <= BUCK1_RATED_MA,
        "ripple_pp_ma": round(ripple_ma, 1),
        "peak_inductor_ma": round(ipk, 1),
        "peak_ok": ipk < BUCK1_IPK_MIN_MA,
        "inductor_isat_must_exceed_ma": 1950.0,  # [75] p. 17; IHS_PK(OC) max p. 6
        "ton_at_vin_max_ns": round(ton_ns, 1),
        "ton_vs_typ_min": round(ton_ns / BUCK1_TON_MIN_TYP_NS, 2),
        "v5_min": round(lo, 3),
        "v5_max": round(hi, 3),
        "v5_ok_for_adm3055e": ISO_VCC_MIN <= lo and hi <= ISO_VCC_MAX,
        "v5_ok_for_ldo": hi <= LDO_VIN_MAX and lo - LDO_DROPOUT_MAX_V >= LDO_VOUT,
        "ldo_out_ma": round(ldo_out, 1),
        "ldo_ok": ldo_out <= LDO_RATED_MA,
        "ldo_pd_w": round(pd_w, 3),
        "ldo_rise_c": round(rise, 1),
        "ldo_max_ambient_c": round(125 - rise, 1),
        "v3v3_tolerance_pct": 100 * LDO_TOL,
        "inductor_rms_ma": round(irms, 1),
        "inductor_dcr_loss_w": round(irms**2 * IND_DCR_MAX_OHM / 1e6, 3),
        "inductor_l_at_limit_worst_uh": round(l_lim, 2),
        "inductor_l_at_limit_ok": l_lim >= IND_L_FLOOR_UH,
        "inductor_isat30_ok": IND_ISAT30_A * 1000 > 1950.0,
        "inductor_rise_k_typ": IND_RISE_AT_RMS_K,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    b = budget()
    if args.json:
        print(json.dumps({**b, "option1": option1()}, indent=2, ensure_ascii=False))
        return 0
    for x in b["loads"]:
        flag = " (UNVERIFIED max)" if x["unverified"] else ""
        flag += " (needs 4.5-5.5 V)" if x["needs_5v"] else ""
        print(
            f"{x['ref']:<4} {x['pin']:<5} {x['max_ma']:>6.1f} mA  {x['part']}{flag}  {x['source']}"
        )
    print(
        f"Total worst case:        {b['total_ma']:.1f} mA  (buck {b['buck_rated_ma']:.0f} mA rated)"
    )
    print(f"  isoPower isolators:    {b['isolator_isopower_ma']:.1f} mA")
    print(
        f"  logic only:            {b['logic_only_ma']:.1f} mA  ({b['logic_only_use_pct']}% of rating)"
    )
    print(f"Option B carries all:    {'yes' if b['total_fits'] else 'NO'}")
    print(f"Option B carries logic:  {'yes' if b['logic_only_fits'] else 'NO'}")
    print(f"Needs a 4.5-5.5 V rail:  {', '.join(b['needs_5v'])}")
    o = option1()
    print("Option 1 (LMR51410YF to 5 V, TPS7A2033P to 3V3):")
    for k, v in o.items():
        print(f"  {k:<30} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
