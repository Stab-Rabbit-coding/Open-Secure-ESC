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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    b = budget()
    if args.json:
        print(json.dumps(b, indent=2, ensure_ascii=False))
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
