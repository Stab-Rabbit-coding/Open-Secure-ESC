#!/usr/bin/env python3
"""Rank ESC partition options on a bay list, with a part-area sensitivity sweep.

Governed by AGENTS.md. Plan U8 groundwork in
docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md (KTD2, KTD4).

WHY THIS EXISTS
---------------
U8 shall score every partition option against the corrected per-bay envelope
(Gate E), rank them, and show that the ranking holds when every part-area
entry varies by +/-10 %. bay_partition_fit.py (U2) scores one option at a
time. This harness runs all of them, ranks them, and sweeps the part areas,
so that U8 is a script run once the envelope lands.

WHAT IT DOES NOT DO
-------------------
- It does not compute mass or CG. Plan U8 asks for both per option; they
  need the Serenity-UAV harness at the corrected commit, which does not
  exist until Gate E closes.
- It checks area only, as bay_partition_fit.py does; part heights against
  the bay height caps are not compared.
- It adds no geometry of its own. Every margin comes from
  bay_partition_fit.score(); this file only ranks and sweeps.

RANKING (JUDGEMENT CALL; no standard governs it)
------------------------------------------------
An option FITS when bay_partition_fit marks every ESC as fitting (margins,
lateral width floor and egress rule). Options are ranked by:

1. fits before does-not-fit;
2. the WORST per-face margin over every bay of every ESC, largest first.
   The binding bay sets whether a board can be laid out at all, so the
   worst bay, not the total, ranks the options;
3. the total per-face margin over both ESCs, largest first (tie-break);
4. the option name (a stable final tie-break).

SENSITIVITY
-----------
The two part-area entries of the needs file, power_need_mm2 and
logic_parts_mm2, are each scaled over [1 - span, 1 + span] on a grid of
`steps` points per axis (default 11 points, 2 % apart, corners included).
interconnect_loop_mm is a length, not a part area, and is held fixed.
A grid is a sample, not a proof: a rank change between grid points is not
seen. Margins are linear in the needs for every option except split, whose
balancing is piecewise linear, so a fine grid is a close check.

A RECOMMENDATION is made only when one option ranks first, and fits, at
every grid point. Otherwise the harness reports "no recommendation" and
names the points where the top option changes or stops fitting.

INPUT GUARD
-----------
A bay list whose _status starts with "INVALID" (the G1 list) is refused with
exit code 3 unless --allow-invalid is given; plan Gate E says U8 shall use
the issue 23 re-issue, not the invalid G1 figures. With --allow-invalid the
output is labelled an arithmetic check.

Usage:
    python3 docs/tools/partition_trade.py <bays>.json
    python3 docs/tools/partition_trade.py <bays>.json --span 0.10 --steps 11 --json
"""
# Authored by Claude (Anthropic) 2026-12-05. AI-generated; not human-authored.

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import bay_partition_fit as bpf

AREA_KEYS = ("power_need_mm2", "logic_parts_mm2")
EXIT_INVALID_INPUT = 3


def summarize(option: str, result: dict) -> dict:
    """One ranking row from bay_partition_fit.score() output for one option."""
    bays = [
        (b["id"], b["margin_per_face_mm2"]) for r in result.values() for b in r["bays"]
    ]
    if not bays:
        raise bpf.BayListError("score returned no bays")
    worst_id, worst = min(bays, key=lambda t: t[1])
    return {
        "option": option,
        "fits": all(r["fits"] for r in result.values()),
        "worst_margin_per_face_mm2": worst,
        "binding_bay": worst_id,
        "total_margin_per_face_mm2": round(
            sum(r["total_margin_per_face_mm2"] for r in result.values()), 1
        ),
    }


def rank_key(row: dict):
    return (
        not row["fits"],
        -row["worst_margin_per_face_mm2"],
        -row["total_margin_per_face_mm2"],
        row["option"],
    )


def rank(
    bays: list[dict], needs: dict, scorer=bpf.score, options=bpf.OPTIONS
) -> list[dict]:
    """The given options (default: all), best first (see RANKING)."""
    options = bpf.available_options(needs, options)
    rows = [summarize(o, scorer(bays, needs, o)) for o in options]
    return sorted(rows, key=rank_key)


def scaled_needs(needs: dict, f_power: float, f_logic: float) -> dict:
    """A copy of needs with the part-area entries scaled; the input is untouched.

    isolator_group_mm2 and isolated_side_mm2, when present, are parts of
    logic_parts_mm2 and scale with it; the loop length is a length and stays fixed.
    """
    out = copy.deepcopy(needs)
    out["power_need_mm2"] = needs["power_need_mm2"] * f_power
    out["logic_parts_mm2"] = needs["logic_parts_mm2"] * f_logic
    if "isolator_group_mm2" in needs:
        # a subset of the logic parts: it scales with them (U8 review finding)
        out["isolator_group_mm2"] = needs["isolator_group_mm2"] * f_logic
    if "isolated_side_mm2" in needs:
        out["isolated_side_mm2"] = needs["isolated_side_mm2"] * f_logic
    return out


def grid(span: float, steps: int) -> list[float]:
    """steps factors evenly spaced over [1 - span, 1 + span], both ends included."""
    if not 0 <= span < 1:
        raise bpf.BayListError(f"span must be in [0, 1), got {span!r}")
    if steps < 3 or steps % 2 == 0:
        raise bpf.BayListError(
            f"steps must be odd and >= 3 so 1.0 is a point, got {steps!r}"
        )
    return [1 - span + 2 * span * i / (steps - 1) for i in range(steps)]


def sensitivity(
    bays: list[dict],
    needs: dict,
    span: float = 0.10,
    steps: int = 11,
    scorer=bpf.score,
    options=bpf.OPTIONS,
) -> dict:
    """Rank at every grid point; report whether the nominal top option holds."""
    needs = bpf.load_needs(needs)
    nominal = rank(bays, needs, scorer, options)
    top = nominal[0]["option"]
    points = []
    for fp in grid(span, steps):
        for fl in grid(span, steps):
            ranked = rank(bays, scaled_needs(needs, fp, fl), scorer, options)
            mine = next(r for r in ranked if r["option"] == top)
            points.append(
                {
                    "f_power": round(fp, 4),
                    "f_logic": round(fl, 4),
                    "top": ranked[0]["option"],
                    "nominal_top_fits": mine["fits"],
                    "nominal_top_worst_mm2": mine["worst_margin_per_face_mm2"],
                }
            )
    changed = [p for p in points if p["top"] != top]
    unfit = [p for p in points if not p["nominal_top_fits"]]
    holds = not changed and not unfit and nominal[0]["fits"]
    return {
        "span": span,
        "steps": steps,
        "nominal_ranking": nominal,
        "nominal_top": top,
        "top_holds_everywhere": not changed,
        "top_fits_everywhere": not unfit and nominal[0]["fits"],
        "worst_margin_over_grid_mm2": min(p["nominal_top_worst_mm2"] for p in points),
        "points_where_top_changes": changed,
        "points_where_top_does_not_fit": unfit,
        "recommendation": top if holds else None,
        "checks": "area only; part heights, mass and CG are not checked",
    }


# -- CLI --------------------------------------------------------------------


def _in2(mm2):
    return f"{mm2 / bpf.MM2_PER_IN2:+.3f} in2 ({mm2:+.0f} mm2)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument("bays", help="bay-list JSON (see docs/tools/bay_lists/)")
    ap.add_argument("--needs", default=str(bpf.DEFAULT_NEEDS), help="area-needs JSON")
    ap.add_argument(
        "--span", type=float, default=0.10, help="part-area span (0.10 = +/-10 %%)"
    )
    ap.add_argument("--steps", type=int, default=11, help="odd grid points per axis")
    ap.add_argument("--json", action="store_true", help="print raw JSON")
    ap.add_argument(
        "--esc",
        choices=bpf.ESC_IDS,
        help="score one ESC's bays only (each ESC may take its own option)",
    )
    ap.add_argument(
        "--separate-domains",
        action="store_true",
        help="rank only options that keep the CAN and RS-485 domains apart",
    )
    ap.add_argument(
        "--allow-invalid",
        action="store_true",
        help="score a list marked INVALID, as an arithmetic check only",
    )
    args = ap.parse_args(argv)
    try:
        raw = json.loads(pathlib.Path(args.bays).read_text())
        if not isinstance(raw, dict):
            raise bpf.BayListError("bay list: a JSON object is required")
        status = str(raw.get("_status", ""))
        invalid = status.upper().startswith("INVALID")
        if invalid and not args.allow_invalid:
            print(
                f"bay list refused: marked INVALID ({status}). Plan Gate E: U8 shall "
                "use the issue 23 re-issue. Pass --allow-invalid for an arithmetic check.",
                file=sys.stderr,
            )
            return EXIT_INVALID_INPUT
        bays = bpf.load_bays(raw)
        if args.esc:
            bays = [b for b in bays if b["esc"] == args.esc]
            if not bays:
                raise bpf.BayListError(f"no bays for ESC {args.esc}")
        opts = bpf.SEPARATE_DOMAINS if args.separate_domains else bpf.OPTIONS
        res = sensitivity(
            bays, bpf.load_needs(args.needs), args.span, args.steps, options=opts
        )
    except (OSError, json.JSONDecodeError, bpf.BayListError) as exc:
        print(f"bay list refused: {exc}", file=sys.stderr)
        return 2
    res["input_invalid"] = invalid
    res["esc"] = args.esc or "all"
    res["options"] = list(bpf.available_options(bpf.load_needs(args.needs), opts))
    if args.json:
        print(json.dumps(res, indent=2))
        return 0
    if invalid:
        print("** INPUT MARKED INVALID: arithmetic check only, not a design result **")
    print("Area only; part heights, mass and CG are not checked.")
    print(
        "Rank  Option              Fits  Worst bay (per face)            Total (per face)"
    )
    for i, r in enumerate(res["nominal_ranking"], 1):
        print(
            f"{i:>4}  {r['option']:<18}  {'yes' if r['fits'] else 'no ':<4}  "
            f"{_in2(r['worst_margin_per_face_mm2']):<24} {r['binding_bay']:<8} "
            f"{_in2(r['total_margin_per_face_mm2'])}"
        )
    pct = round(100 * res["span"])
    print(
        f"Sensitivity: part areas +/-{pct} % on a {res['steps']} x {res['steps']} grid; "
        f"top '{res['nominal_top']}' holds everywhere: {res['top_holds_everywhere']}; "
        f"fits everywhere: {res['top_fits_everywhere']}; "
        f"worst margin {_in2(res['worst_margin_over_grid_mm2'])} per face."
    )
    rec = res["recommendation"]
    print(
        f"Recommendation: {rec}"
        if rec
        else "Recommendation: none (see the JSON for the points)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
