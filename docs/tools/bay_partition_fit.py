#!/usr/bin/env python3
"""Score a nacelle bay list against ESC power/logic partition options.

Governed by AGENTS.md. Plan U2 in
docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md (KTD4).

WHY THIS EXISTS
---------------
Issue 23's bay envelope is being re-planned by Serenity-UAV. When the
corrected envelope lands, the partition trade (plan U8) has to be a script
run, not a re-derivation. This tool takes ANY bay list (one or two bays per
ESC, panels with tapers and keep-outs) and returns per-bay area margins for
each partition option.

THE MODEL
---------
All areas are mm2. "Both faces" means top + bottom; margins are reported per
face, as (available both faces - needed both faces) / 2, which is the
convention of Serenity-UAV tools/esc80_cooptimize.py and issue 23.

- Barrier strip width = creepage + 2 x pour inset = 7.5 + 2 x 1.43 =
  10.36 mm. Creepage is [9] Table 6 (ADM2582E/ADM2587E, input to output
  terminals) via isolation_envelope.py. The inset is the same 1.43 mm that
  isolation_envelope.py and esc80_cooptimize.py (CREEP_INSET) use.
- An AXIAL barrier runs across the whole bay width (all panels): it costs
  strip x bay width per face. axial_two = 2 barriers, axial_shared = 1.
- A LATERAL barrier runs along the bay: 2 strips x run per face, and the bay
  must be at least isolation_envelope.min_width() wide (31.86 mm on the
  50 A build defaults). JUDGEMENT CALL: esc80_cooptimize.py charges lateral
  isolation no area; this tool charges the two edge strips, which is the
  more conservative reading of isolation_envelope.py's geometry. No standard
  governs this choice.
- The inter-board loop (interconnect_loop_mm x bay width, per face) is
  charged to the logic bay when an ESC has two bays.
- isolators_on_power charges the axial_two barriers to the power bay.
- split keeps axial_two and moves logic parts to the power bay until the two
  margins are equal, never more than all of the logic parts.

Needed areas come from docs/tools/bay_lists/esc70_needs.json: analytical,
from 50 A courtyards rescaled to 70 A. UNVERIFIED -- needs primary source
(see TODO.md) until a placed 70 A board exists.

Usage:
    python3 docs/tools/bay_partition_fit.py docs/tools/bay_lists/<bays>.json
    python3 docs/tools/bay_partition_fit.py <bays>.json --option split
"""
# Authored by Claude (Anthropic) 2026-11-28. AI-generated; not human-authored.

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from isolation_envelope import (  # sibling tool, reused not copied
    CREEPAGE_MM,
    EDGE_MARGIN_MM,
    PIN_INSET_MM,
    WIDEST_MM,
    min_width,
)

CREEP_INSET_MM = PIN_INSET_MM  # 1.43 mm, esc80_cooptimize.py CREEP_INSET
STRIP_MM = CREEPAGE_MM + 2 * CREEP_INSET_MM  # 10.36 mm
STEP_MM = 0.05  # integration step along a panel
MM2_PER_IN2 = 645.16

OPTIONS = ("axial_two", "axial_shared", "lateral", "isolators_on_power", "split")
FACES = ("top", "bottom")
ROLES = ("power", "logic", "both")
DEFAULT_NEEDS = (
    pathlib.Path(__file__).resolve().parent / "bay_lists" / "esc70_needs.json"
)


class BayListError(ValueError):
    """A bay list or panel that cannot be scored, naming the bad field."""


# -- Panel geometry ---------------------------------------------------------


def _width_at(profile, z):
    """Panel width at distance z along a [[length, w_start, w_end], ...] profile."""
    start = 0.0
    for length, w0, w1 in profile:
        if z <= start + length:
            return w0 + (w1 - w0) * (z - start) / length
        start += length
    return profile[-1][2]


def panel_area(panel: dict, face: str) -> float:
    """Usable area of one face of one panel, mm2."""
    if face not in FACES:
        raise BayListError(f"face must be one of {FACES}, got {face!r}")
    if "area_per_face_mm2" in panel:
        if panel.get("keepouts"):
            raise BayListError("keepouts need a length_mm panel, not area_per_face_mm2")
        return float(panel["area_per_face_mm2"])
    width, length = float(panel["width_mm"]), float(panel["length_mm"])
    profile = panel.get("profile") or [[length, width, width]]
    if abs(sum(seg[0] for seg in profile) - length) > 0.01:
        raise BayListError(
            f"profile lengths sum to {sum(seg[0] for seg in profile)} mm, not length_mm {length}"
        )
    bands = [k for k in panel.get("keepouts", []) if k["face"] == face]
    n = max(1, round(length / STEP_MM))
    dz = length / n
    area = 0.0
    for i in range(n):
        z = (i + 0.5) * dz
        w = _width_at(profile, z)
        lost = 0.0
        for k in bands:
            z0, z1 = k.get("z_mm", (0.0, length))
            if z0 <= z <= z1:
                a, b = k["from_hinge_mm"]
                lost += max(0.0, min(w, b) - a)  # band clipped to local width
        area += max(0.0, w - lost) * dz
    return area


# -- Bay list ---------------------------------------------------------------


def load_bays(data: dict | str | pathlib.Path) -> list[dict]:
    """Validate a bay list and return its bays. Raises BayListError."""
    if not isinstance(data, dict):
        data = json.loads(pathlib.Path(data).read_text())
    bays = data.get("bays")
    if not isinstance(bays, list) or not bays:
        raise BayListError("bays: a non-empty list is required")
    per_esc: dict[str, list[str]] = {}
    for i, b in enumerate(bays):
        for field in (
            "id",
            "esc",
            "role",
            "run_mm",
            "height_caps_mm",
            "egress",
            "panels",
        ):
            if field not in b:
                raise BayListError(f"bays[{i}].{field} is required")
        for cap in ("outer", "inner"):
            if cap not in b["height_caps_mm"]:
                raise BayListError(f"bays[{i}].height_caps_mm.{cap} is required")
        if b["role"] not in ROLES:
            raise BayListError(f"bays[{i}].role must be one of {ROLES}")
        if not b["panels"]:
            raise BayListError(f"bays[{i}].panels must not be empty")
        for j, p in enumerate(b["panels"]):
            if "width_mm" not in p:
                raise BayListError(f"bays[{i}].panels[{j}].width_mm is required")
            if "area_per_face_mm2" not in p and "length_mm" not in p:
                raise BayListError(
                    f"bays[{i}].panels[{j}] needs area_per_face_mm2 or length_mm"
                )
        per_esc.setdefault(b["esc"], []).append(b["role"])
    for esc, roles in per_esc.items():
        if sorted(roles) not in (["both"], ["logic", "power"]):
            raise BayListError(
                f"ESC {esc}: roles {roles} not supported; use one 'both' bay "
                "or one 'power' and one 'logic' bay"
            )
    return bays


def _egress_ok(esc: str, bays: list[dict]) -> bool:
    """Issue 23 section 3: ESC A leads all leave forward; ESC B phases leave aft."""
    if esc == "A":
        return all(v == "fwd" for b in bays for v in b["egress"].values())
    if esc == "B":
        return all(b["egress"].get("phases", "aft") == "aft" for b in bays)
    return True


# -- Scoring ----------------------------------------------------------------


def score(bays: list[dict], needs: dict, option: str) -> dict:
    """Per-ESC, per-bay margins for one partition option."""
    if option not in OPTIONS:
        raise BayListError(f"option must be one of {OPTIONS}")
    out = {}
    for esc in sorted({b["esc"] for b in bays}):
        group = [b for b in bays if b["esc"] == esc]
        out[esc] = _score_esc(esc, group, needs, option)
    return out


def _score_esc(esc, group, needs, option):
    avail = {
        b["id"]: sum(panel_area(p, f) for p in b["panels"] for f in FACES)
        for b in group
    }
    width = {b["id"]: sum(float(p["width_mm"]) for p in b["panels"]) for b in group}
    need = {b["id"]: 0.0 for b in group}
    two = len(group) == 2
    by_role = {b["role"]: b for b in group}
    power = by_role.get("power") or by_role["both"]
    logic = by_role.get("logic") or by_role["both"]

    need[power["id"]] += needs["power_need_mm2"]
    need[logic["id"]] += needs["logic_parts_mm2"]
    if two:
        need[logic["id"]] += 2 * width[logic["id"]] * needs["interconnect_loop_mm"]

    width_ok = True
    if option in ("axial_two", "split"):
        need[logic["id"]] += 2 * 2 * STRIP_MM * width[logic["id"]]
    elif option == "axial_shared":
        need[logic["id"]] += 2 * 1 * STRIP_MM * width[logic["id"]]
    elif option == "isolators_on_power":
        need[power["id"]] += 2 * 2 * STRIP_MM * width[power["id"]]
    elif option == "lateral":
        need[logic["id"]] += 2 * 2 * STRIP_MM * float(logic["run_mm"])
        floor = min_width(WIDEST_MM, CREEPAGE_MM, PIN_INSET_MM, EDGE_MARGIN_MM)
        width_ok = width[logic["id"]] >= floor

    margin = {k: (avail[k] - need[k]) / 2 for k in avail}
    moved = 0.0
    if option == "split" and two:
        mp, ml = margin[power["id"]], margin[logic["id"]]
        moved = min(max(0.0, (mp - ml) / 2), needs["logic_parts_mm2"] / 2)
        margin[power["id"]] -= moved
        margin[logic["id"]] += moved

    rows = [
        {
            "id": b["id"],
            "role": b["role"],
            "available_per_face_mm2": round(avail[b["id"]] / 2, 1),
            "need_per_face_mm2": round(need[b["id"]] / 2, 1),
            "margin_per_face_mm2": round(margin[b["id"]], 1),
            "height_caps_mm": b["height_caps_mm"],
        }
        for b in group
    ]
    egress_ok = _egress_ok(esc, group)
    return {
        "option": option,
        "bays": rows,
        "total_margin_per_face_mm2": round(sum(margin.values()), 1),
        "moved_logic_per_face_mm2": round(moved, 1),
        "width_ok": width_ok,
        "egress_ok": egress_ok,
        "fits": all(r["margin_per_face_mm2"] >= 0 for r in rows)
        and width_ok
        and egress_ok,
    }


# -- CLI --------------------------------------------------------------------


def _in2(mm2):
    return f"{mm2 / MM2_PER_IN2:+.3f} in2 ({mm2:+.0f} mm2)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument("bays", help="bay-list JSON (see docs/tools/bay_lists/)")
    ap.add_argument("--needs", default=str(DEFAULT_NEEDS), help="area-needs JSON")
    ap.add_argument("--option", choices=OPTIONS + ("all",), default="all")
    ap.add_argument("--json", action="store_true", help="print raw JSON")
    args = ap.parse_args(argv)
    try:
        bays = load_bays(args.bays)
    except BayListError as exc:
        print(f"bay list refused: {exc}", file=sys.stderr)
        return 2
    needs = json.loads(pathlib.Path(args.needs).read_text())
    options = OPTIONS if args.option == "all" else (args.option,)
    results = {o: score(bays, needs, o) for o in options}
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    for o, res in results.items():
        print(f"== {o}")
        for esc, r in res.items():
            flags = "FITS" if r["fits"] else "no fit"
            if not r["width_ok"]:
                flags += ", bay too narrow for lateral barrier"
            if not r["egress_ok"]:
                flags += ", egress rule broken"
            print(
                f"  ESC {esc}: total {_in2(r['total_margin_per_face_mm2'])} per face -> {flags}"
            )
            for b in r["bays"]:
                print(f"    {b['id']:<12} {_in2(b['margin_per_face_mm2'])} per face")
            if r["moved_logic_per_face_mm2"]:
                print(
                    f"    moved logic: {_in2(r['moved_logic_per_face_mm2'])} per face"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
