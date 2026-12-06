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

WHAT IT DOES NOT DO
-------------------
It scores AREA only. It does not check part heights against the bay height
caps, which it validates and echoes but never compares. It does not model
harness-loop end reserves or the power-bay cooling lane: the panel areas in
the bay list must already have those taken out, as issue 23's table does.

THE MODEL
---------
All areas are mm2. "Both faces" means top + bottom; margins are reported per
face, as (available both faces - needed both faces) / 2. That per-face area
form follows issue 23's table. Serenity-UAV tools/esc80_cooptimize.py reports
its margins as a length instead, (available - needed) / (2 x bay width), in mm;
its per-bay areas are per face.

- A scoring ROW is one area that must hold its own need. In a two-bay ESC the
  rows are the power bay and the logic bay. In a one-bay ESC ("both") the
  rows are the power panel (power need) and the signal panel (logic need),
  scored separately, as esc80_cooptimize.py does for one bay (pow_av = 2 a_p,
  log_av = 2 a_s); pooling them would hide a power shortfall.
- Barrier strip width = creepage + 2 x inset = 7.5 + 2 x 1.43 = 10.36 mm.
  Creepage is [9] Table 6 (ADM2582E/ADM2587E, input to output terminals) via
  isolation_envelope.py. JUDGEMENT CALL: the 1.43 mm inset is
  isolation_envelope.py's PIN_INSET_MM, measured on the 50 A CAN_485_faraday
  board as isolated pin centre to board edge; esc80_cooptimize.py reuses it
  as the pour inset each side of a barrier (CREEP_INSET), and so does this
  tool. Its transfer to the 70 A nacelle boards is UNVERIFIED — needs primary
  source (see TODO.md) (TODO 19.3.b).
- An AXIAL barrier runs across its row's width: strip x width per face.
  axial_two = 2 barriers, axial_shared = 1.
- A LATERAL barrier runs along the row: 2 edge strips x run per face, and the
  row must be at least isolation_envelope.min_width() wide. JUDGEMENT CALL:
  esc80_cooptimize.py charges lateral isolation no area; this tool charges
  the two edge strips to the logic row, the more conservative reading of
  isolation_envelope.py's opposite-edge geometry. No standard governs this.
  The width floor uses isolation_envelope.py's 50 A defaults (widest part
  12.90 mm, MSPM0G3507): UNVERIFIED — needs primary source (see TODO.md) for
  the 70 A logic board (TODO 19.3.c).
- The inter-board loop (interconnect_loop_mm x width, per face) is charged
  to the logic bay when an ESC has two bays.
- isolators_on_power charges the axial_two barriers to the power row;
  isolators_on_power_shared charges one shared barrier there. When the needs
  file gives isolator_group_mm2 (the isolators and their barrier parts, both
  faces; optional), that area also moves from the logic row to the power row.
  Without it, only the barriers move (the U2 model, 2026-11-28, which
  under-charges the power row: found in U8, 2026-12-06).
- isolator_per_board puts one isolator, its parts and its own barrier on
  each board (CAN on one, RS-485 on the other): one barrier per row, and
  half the isolator group moves to the power row. The two field domains then
  sit on different boards (owner ruling 2026-12-06, WBS 19.7.b). It uses
  interconnect pins that already exist (builds/6s/70A/interconnect.json: pin
  19 for 5V, and pins 20-21 or 22-24 for the moved isolator).
- *_shared_gap (owner, 2026-12-06): one shared barrier, with the CAN and
  RS-485 domains side by side on its far side and a 7.5 mm (0.295 in) gap
  between them. Both packages straddle the barrier end to end along it. The
  gap is charged as a strip of DOMAIN_GAP_MM plus the two pour insets, over
  the depth of the isolated zone (both faces). The depth is the field-side
  parts (needs isolated_side_mm2, both domains, both faces) spread over the
  two domain widths. width_ok is False when the row is narrower than both
  pin rows, the gap and two edge insets (DOMAIN_ROW_MIN_MM). JUDGEMENT CALL:
  the row is treated as one board at the barrier. The hinge between a bay's
  two panels (KTD6) is not checked.
- SEPARATE_DOMAINS lists the options that keep the CAN and RS-485 isolated
  domains apart (owner ruling 2026-12-06). The *_shared options put both
  domains on the far side of one barrier and are left out of it.
- split keeps axial_two and moves logic parts to the power row until the two
  margins are equal, never more than all of the logic parts.
- Egress rule (plan R6, from issue 23 section 3): ESC A's leads all leave
  forward; ESC B's pack and signal leave forward and its phases leave aft.
  Only ESC ids "A" and "B" are accepted.

Needed areas come from docs/tools/bay_lists/esc70_needs.json: analytical,
from 50 A courtyards rescaled to 70 A, UNVERIFIED — needs primary source (see
TODO.md) (TODO 19.3.a).

Usage:
    python3 docs/tools/bay_partition_fit.py docs/tools/bay_lists/<bays>.json
    python3 docs/tools/bay_partition_fit.py <bays>.json --option split --json
"""
# Authored by Claude (Anthropic) 2026-11-28. AI-generated; not human-authored.
# Verified: the arithmetic reproduces issue 23's G1 margins within rounding,
# and the one-bay rows follow esc80_cooptimize.py. The constants carry the
# UNVERIFIED markers above.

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

CREEP_INSET_MM = PIN_INSET_MM  # 1.43 mm; see the inset JUDGEMENT CALL above
STRIP_MM = CREEPAGE_MM + 2 * CREEP_INSET_MM  # 10.36 mm
LATERAL_FLOOR_MM = min_width(WIDEST_MM, CREEPAGE_MM, PIN_INSET_MM, EDGE_MARGIN_MM)
FACES_N = 2  # top and bottom
EDGE_STRIPS = 2  # a lateral barrier needs one strip along each edge
BARRIERS = {
    "axial_two": 2,
    "axial_shared": 1,
    "split": 2,
    "isolators_on_power": 2,
    "isolators_on_power_shared": 1,
    "isolator_per_board": 1,  # per row
    "axial_shared_gap": 1,
    "isolators_on_power_shared_gap": 1,
}
# Domain gap (owner 2026-12-06, WBS 19.7.h): lead to lead between the two field
# domains. RW-20 [79] p. 1: pitch 1.27 mm BSC, lead width 0.51 mm max.
DOMAIN_GAP_MM = 7.5
DOMAIN_STRIP_MM = DOMAIN_GAP_MM + 2 * CREEP_INSET_MM  # 10.36 mm, pour to pour
PIN_ROW_MM = 9 * 1.27  # 11.43 mm, end pin centres of one 20-lead side
LEAD_W_MM = 0.51
DOMAIN_ROW_MIN_MM = 2 * PIN_ROW_MM + DOMAIN_GAP_MM + LEAD_W_MM + 2 * PIN_INSET_MM
# Midpoint integration step. Exact for linear tapers; at a keep-out edge the
# error is at most one step x the band width (0.05 x 4 = 0.2 mm2 for the key rib).
STEP_MM = 0.05
MM2_PER_IN2 = 645.16

OPTIONS = (
    "axial_two",
    "axial_shared",
    "lateral",
    "isolators_on_power",
    "isolators_on_power_shared",
    "isolator_per_board",
    "axial_shared_gap",
    "isolators_on_power_shared_gap",
    "split",
)
SEPARATE_DOMAINS = tuple(o for o in OPTIONS if not o.endswith("_shared"))
FACES = ("top", "bottom")
ROLES = ("power", "logic", "both")
ESC_IDS = ("A", "B")
LEADS = ("pack", "phases", "signal")
DIRECTIONS = ("fwd", "aft")
NEEDS_KEYS = ("power_need_mm2", "logic_parts_mm2", "interconnect_loop_mm")
DEFAULT_NEEDS = (
    pathlib.Path(__file__).resolve().parent / "bay_lists" / "esc70_needs.json"
)


class BayListError(ValueError):
    """A bay list, panel or needs file that cannot be scored, naming the field."""


def _positive(value, where):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        raise BayListError(f"{where} must be a number > 0, got {value!r}")
    return float(value)


# -- Panel geometry ---------------------------------------------------------


def _check_panel(p: dict, where: str) -> None:
    width = _positive(p.get("width_mm"), f"{where}.width_mm")
    has_area = "area_per_face_mm2" in p
    has_len = "length_mm" in p
    if has_area == has_len:
        raise BayListError(
            f"{where} needs exactly one of area_per_face_mm2 or length_mm"
        )
    if has_area:
        _positive(p["area_per_face_mm2"], f"{where}.area_per_face_mm2")
        for key in ("profile", "keepouts"):
            if p.get(key):
                raise BayListError(f"{where}.{key} needs a length_mm panel")
        return
    length = _positive(p["length_mm"], f"{where}.length_mm")
    profile = p.get("profile")
    if profile:
        for k, seg in enumerate(profile):
            if not isinstance(seg, (list, tuple)) or len(seg) != 3:
                raise BayListError(f"{where}.profile[{k}] must be [length, w0, w1]")
            for v, name in zip(seg, ("length", "w0", "w1")):
                _positive(v, f"{where}.profile[{k}].{name}")
            if max(seg[1], seg[2]) > width + 1e-9:
                raise BayListError(
                    f"{where}.profile[{k}] is wider than width_mm {width}"
                )
        total = sum(seg[0] for seg in profile)
        if abs(total - length) > 0.01:
            raise BayListError(
                f"{where}.profile lengths sum to {total} mm, not length_mm {length}"
            )
    for k, ko in enumerate(p.get("keepouts", [])):
        w = f"{where}.keepouts[{k}]"
        if ko.get("face") not in FACES:
            raise BayListError(f"{w}.face must be one of {FACES}")
        band = ko.get("from_hinge_mm")
        if (
            not isinstance(band, (list, tuple))
            or len(band) != 2
            or not 0 <= band[0] < band[1]
        ):
            raise BayListError(f"{w}.from_hinge_mm must be [a, b] with 0 <= a < b")
        z = ko.get("z_mm", [0.0, length])
        if (
            not isinstance(z, (list, tuple))
            or len(z) != 2
            or not 0 <= z[0] < z[1] <= length
        ):
            raise BayListError(
                f"{w}.z_mm must be [z0, z1] with 0 <= z0 < z1 <= length_mm"
            )


def _width_at(profile, z):
    """Panel width at distance z along a [[length, w_start, w_end], ...] profile."""
    start = 0.0
    for length, w0, w1 in profile:
        if z <= start + length:
            return w0 + (w1 - w0) * (z - start) / length
        start += length
    return profile[-1][2]


def panel_area(panel: dict, face: str) -> float:
    """Usable area of one face of one panel, mm2. Raises BayListError."""
    if face not in FACES:
        raise BayListError(f"face must be one of {FACES}, got {face!r}")
    _check_panel(panel, "panel")
    if "area_per_face_mm2" in panel:
        return float(panel["area_per_face_mm2"])
    width, length = float(panel["width_mm"]), float(panel["length_mm"])
    profile = panel.get("profile") or [[length, width, width]]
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
        try:
            data = json.loads(pathlib.Path(data).read_text())
        except (OSError, json.JSONDecodeError) as exc:
            raise BayListError(f"cannot read bay list: {exc}") from exc
    bays = data.get("bays")
    if not isinstance(bays, list) or not bays:
        raise BayListError("bays: a non-empty list is required")
    per_esc: dict[str, list[str]] = {}
    seen: set[str] = set()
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
        if b["id"] in seen:
            raise BayListError(f"bays[{i}].id {b['id']!r} is used twice")
        seen.add(b["id"])
        if b["esc"] not in ESC_IDS:
            raise BayListError(f"bays[{i}].esc must be one of {ESC_IDS} (egress rules)")
        if b["role"] not in ROLES:
            raise BayListError(f"bays[{i}].role must be one of {ROLES}")
        _positive(b["run_mm"], f"bays[{i}].run_mm")
        for cap in ("outer", "inner"):
            if cap not in b["height_caps_mm"]:
                raise BayListError(f"bays[{i}].height_caps_mm.{cap} is required")
            _positive(b["height_caps_mm"][cap], f"bays[{i}].height_caps_mm.{cap}")
        eg = b["egress"]
        if not isinstance(eg, dict):
            raise BayListError(f"bays[{i}].egress must be an object of lead: direction")
        for lead, way in eg.items():
            if lead not in LEADS or way not in DIRECTIONS:
                raise BayListError(
                    f"bays[{i}].egress.{lead}={way!r}: leads {LEADS}, directions {DIRECTIONS}"
                )
        if not b["panels"]:
            raise BayListError(f"bays[{i}].panels must not be empty")
        for j, p in enumerate(b["panels"]):
            _check_panel(p, f"bays[{i}].panels[{j}]")
        if b["role"] == "both":
            names = [p.get("name") for p in b["panels"]]
            if "power" not in names or "signal" not in names:
                raise BayListError(
                    f"bays[{i}]: a 'both' bay needs panels named 'power' and 'signal'"
                )
        per_esc.setdefault(b["esc"], []).append(b["role"])
    for esc, roles in per_esc.items():
        if sorted(roles) not in (["both"], ["logic", "power"]):
            raise BayListError(
                f"ESC {esc}: roles {roles} not supported; use one 'both' bay "
                "or one 'power' and one 'logic' bay"
            )
    return bays


def load_needs(data: dict | str | pathlib.Path) -> dict:
    """Validate the area-needs file. Raises BayListError."""
    if not isinstance(data, dict):
        try:
            data = json.loads(pathlib.Path(data).read_text())
        except (OSError, json.JSONDecodeError) as exc:
            raise BayListError(f"cannot read needs file: {exc}") from exc
    for key in NEEDS_KEYS:
        _positive(data.get(key), f"needs.{key}")
    if "isolated_side_mm2" in data:
        _positive(data["isolated_side_mm2"], "needs.isolated_side_mm2")
    if "isolator_group_mm2" in data:
        iso = _positive(data["isolator_group_mm2"], "needs.isolator_group_mm2")
        if iso > data["logic_parts_mm2"]:
            raise BayListError("needs.isolator_group_mm2 exceeds logic_parts_mm2")
    return data


def _egress_ok(esc: str, bays: list[dict]) -> bool:
    """Plan R6 / issue 23 section 3. Every lead present must leave the right way."""
    want = {"pack": "fwd", "signal": "fwd", "phases": "fwd" if esc == "A" else "aft"}
    leads = [(lead, way) for b in bays for lead, way in b["egress"].items()]
    if not any(lead == "phases" for lead, _ in leads):
        return False  # the rule cannot be confirmed without the phase leads
    return all(way == want[lead] for lead, way in leads)


# -- Scoring ----------------------------------------------------------------


def _barrier(n_barriers: int, width_mm: float) -> float:
    """Both-face area of n axial barriers across a row of width_mm."""
    return FACES_N * n_barriers * STRIP_MM * width_mm


def available_options(needs: dict, options=OPTIONS) -> tuple:
    """The options these needs can score: *_shared_gap needs isolated_side_mm2."""
    return tuple(
        o
        for o in options
        if not o.endswith("_shared_gap") or "isolated_side_mm2" in needs
    )


def score(bays: list[dict], needs: dict, option: str) -> dict:
    """Per-ESC, per-row margins for one partition option."""
    if option not in OPTIONS:
        raise BayListError(f"option must be one of {OPTIONS}")
    needs = load_needs(needs)
    out = {}
    for esc in sorted({b["esc"] for b in bays}):
        group = [b for b in bays if b["esc"] == esc]
        out[esc] = _score_esc(esc, group, needs, option)
    return out


def _rows(group):
    """(power_row, logic_row) as dicts with id, avail (both faces), width, run, caps."""

    def row(rid, panels, bay):
        return {
            "id": rid,
            "avail": sum(panel_area(p, f) for p in panels for f in FACES),
            "width": sum(float(p["width_mm"]) for p in panels),
            "run": float(bay["run_mm"]),
            "caps": bay["height_caps_mm"],
            "need": 0.0,
        }

    by_role = {b["role"]: b for b in group}
    if "both" in by_role:
        b = by_role["both"]
        pw = [p for p in b["panels"] if p.get("name") != "signal"]
        sg = [p for p in b["panels"] if p.get("name") == "signal"]
        return row(f"{b['id']}/power", pw, b), row(f"{b['id']}/signal", sg, b), False
    return (
        row(by_role["power"]["id"], by_role["power"]["panels"], by_role["power"]),
        row(by_role["logic"]["id"], by_role["logic"]["panels"], by_role["logic"]),
        True,
    )


def _score_esc(esc, group, needs, option):
    power, logic, two = _rows(group)
    power["need"] += needs["power_need_mm2"]
    logic["need"] += needs["logic_parts_mm2"]
    if two:
        logic["need"] += FACES_N * logic["width"] * needs["interconnect_loop_mm"]

    width_ok = True
    iso = float(needs.get("isolator_group_mm2", 0.0))
    if option.endswith("_shared_gap"):
        if "isolated_side_mm2" not in needs:
            raise BayListError(f"{option} needs needs.isolated_side_mm2")
        row = power if option.startswith("isolators_on_power") else logic
        if row is power:
            power["need"], logic["need"] = power["need"] + iso, logic["need"] - iso
        row["need"] += _barrier(1, row["width"])
        domain_w = (row["width"] - DOMAIN_STRIP_MM) / 2
        width_ok = row["width"] >= DOMAIN_ROW_MIN_MM and domain_w > 0
        if domain_w > 0:
            depth = needs["isolated_side_mm2"] / (2 * FACES_N * domain_w)
            row["need"] += FACES_N * DOMAIN_STRIP_MM * depth
    elif option in ("isolators_on_power", "isolators_on_power_shared"):
        power["need"] += _barrier(BARRIERS[option], power["width"])
        power["need"] += iso
        logic["need"] -= iso
    elif option == "isolator_per_board":
        power["need"] += _barrier(1, power["width"]) + iso / 2
        logic["need"] += _barrier(1, logic["width"]) - iso / 2
    elif option == "lateral":
        logic["need"] += FACES_N * EDGE_STRIPS * STRIP_MM * logic["run"]
        width_ok = logic["width"] >= LATERAL_FLOOR_MM
    else:
        logic["need"] += _barrier(BARRIERS[option], logic["width"])

    moved = 0.0
    if option == "split":
        mp = (power["avail"] - power["need"]) / FACES_N
        ml = (logic["avail"] - logic["need"]) / FACES_N
        movable = needs["logic_parts_mm2"] - iso  # isolators stay behind their barriers
        moved = min(max(0.0, (mp - ml) / 2), movable / FACES_N)
        power["need"] += FACES_N * moved
        logic["need"] -= FACES_N * moved

    rows = [power, logic]
    margins = [(r["avail"] - r["need"]) / FACES_N for r in rows]
    egress_ok = _egress_ok(esc, group)
    return {
        "option": option,
        "bays": [
            {
                "id": r["id"],
                "available_per_face_mm2": round(r["avail"] / FACES_N, 1),
                "need_per_face_mm2": round(r["need"] / FACES_N, 1),
                "margin_per_face_mm2": round(m, 1),
                "height_caps_mm": r["caps"],
            }
            for r, m in zip(rows, margins)
        ],
        "total_margin_per_face_mm2": round(sum(margins), 1),
        "moved_logic_per_face_mm2": round(moved, 1),
        "width_ok": width_ok,
        "egress_ok": egress_ok,
        "fits": all(m >= 0 for m in margins) and width_ok and egress_ok,
        "checks": "area only; part heights are not checked",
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
        raw = json.loads(pathlib.Path(args.bays).read_text())
        bays = load_bays(raw)
        needs = load_needs(args.needs)
    except (OSError, json.JSONDecodeError, BayListError) as exc:
        print(f"bay list refused: {exc}", file=sys.stderr)
        return 2
    status = str(raw.get("_status", ""))
    if status.upper().startswith("INVALID"):
        print(f"WARNING: INPUT MARKED INVALID -- {status}", file=sys.stderr)
    options = available_options(needs) if args.option == "all" else (args.option,)
    results = {o: score(bays, needs, o) for o in options}
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    if status.upper().startswith("INVALID"):
        print("** INPUT MARKED INVALID: arithmetic only, not a design result **")
    print("Area only; part heights are not checked.")
    for o, res in results.items():
        print(f"== {o}")
        for esc, r in res.items():
            flags = "FITS" if r["fits"] else "no fit"
            if not r["width_ok"]:
                flags += ", row too narrow for a lateral barrier"
            if not r["egress_ok"]:
                flags += ", egress rule broken"
            total = _in2(r["total_margin_per_face_mm2"])
            print(f"  ESC {esc}: total {total} per face -> {flags}")
            for b in r["bays"]:
                print(f"    {b['id']:<16} {_in2(b['margin_per_face_mm2'])} per face")
            if r["moved_logic_per_face_mm2"]:
                moved = _in2(r["moved_logic_per_face_mm2"])
                print(f"    moved logic: {moved} per face")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
