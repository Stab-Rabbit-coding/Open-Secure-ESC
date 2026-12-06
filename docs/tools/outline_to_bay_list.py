#!/usr/bin/env python3
"""Convert a Serenity-UAV ESC outline (nacelle64_esc_outline.py --json) to a bay list.

Governed by AGENTS.md. Plan U8 (Gate E opened by the owner, 2026-12-06).

WHY THIS EXISTS
---------------
Serenity-UAV posts each bay's usable board outline as the panel width at 1 mm
Z stations, measured against the printed covers (Open-Secure-ESC issue 23,
comment 7461210877, Serenity commit f3797cc). bay_partition_fit.py scores a
bay list whose panels carry a width profile and keep-out bands. This tool
turns the first into the second without hand transcription.

MODEL
-----
- Each station becomes one 1 mm profile segment of constant width, so the
  scorer's integrated area equals the outline tool's area_per_face_mm2.
- A station of zero width (no board there) cannot be a profile segment (the
  scorer rejects non-positive geometry). It becomes a full-width keep-out on
  both faces over that station, with the panel's nominal width in the profile.
- Extra keep-outs (for example the ESC B logic key rib) are added from
  META["keepouts"].
- Metadata (azimuth, height caps, egress) is from the re-issue comment; the
  egress assignment per bay follows the G1 list (g1_issue23_INVALID.json).

Usage:
    python3 docs/tools/outline_to_bay_list.py OUTLINE.json OUT.json
"""
# Authored by Claude (Anthropic) 2026-12-06. AI-generated; not human-authored.

from __future__ import annotations

import argparse
import json
import pathlib

NOMINAL = {"power": 20.0, "signal": 14.0}  # issue 23 re-issue, "Per-bay envelope"
STATION_MM = 1.0  # nacelle64_esc_outline.py DZ

SOURCE = (
    "Converted by docs/tools/outline_to_bay_list.py from the JSON of Serenity-UAV "
    "tools/nacelle64_esc_outline.py at commit f3797cc (branch Theme-N-S2-S6), run on "
    "2026-12-06 against covers rendered from airframe/openscad/nacelles/"
    "nacelle_esc_cover_64mm.scad -D RENDER_BAY=0..3. It reproduces the per-face areas "
    "posted on Open-Secure-ESC issue 23, comment 7461210877 (1,440 / 1,035 / 2,040 / "
    "748 mm2). Azimuths, height caps and egress are from that comment; the key-rib "
    "keep-out is from Serenity-UAV airframe/wings-nacelles/WBS.md (S4.4, 'no "
    "bottom-side parts 7.3-11.3 mm from the hinge' on ESC B logic's power panel), "
    "which the comment omits. Analytical, unreviewed (Serenity: ENGINEERING REVIEW "
    "REQUIRED)."
)

# bay key in the outline JSON -> bay-list metadata
META = {
    "A power": {
        "id": "A-power",
        "esc": "A",
        "role": "power",
        "azimuth_deg": 210,
        "height_caps_mm": {"outer": 2.0, "inner": 1.1},
        "egress": {"pack": "fwd", "phases": "fwd", "signal": "fwd"},
    },
    "A logic": {
        "id": "A-logic",
        "esc": "A",
        "role": "logic",
        "azimuth_deg": 268,
        "height_caps_mm": {"outer": 2.65, "inner": 1.1},
        "egress": {"signal": "fwd"},
    },
    "B power": {
        "id": "B-power",
        "esc": "B",
        "role": "power",
        "azimuth_deg": 78,
        "height_caps_mm": {"outer": 2.0, "inner": 1.1},
        "egress": {"pack": "fwd", "phases": "aft", "signal": "fwd"},
    },
    "B logic": {
        "id": "B-logic",
        "esc": "B",
        "role": "logic",
        "azimuth_deg": 136,
        "height_caps_mm": {"outer": 2.65, "inner": 1.1},
        "egress": {"signal": "fwd"},
        "keepouts": {
            # cartridge anti-rotation key rib, whole run (Z 135.4-157.4)
            "power": [{"face": "bottom", "from_hinge_mm": [7.3, 11.3]}],
        },
    },
}


def panel(name: str, widths: list[float], extra: list[dict]) -> dict:
    nominal = NOMINAL[name]
    if any(w > nominal + 1e-9 for w in widths):
        raise ValueError(f"{name}: a station is wider than the nominal {nominal} mm")
    profile, keepouts = [], []
    for k, w in enumerate(widths):
        z0, z1 = k * STATION_MM, (k + 1) * STATION_MM
        if w <= 0:
            profile.append([STATION_MM, nominal, nominal])
            for face in ("top", "bottom"):
                keepouts.append(
                    {"face": face, "from_hinge_mm": [0.0, nominal], "z_mm": [z0, z1]}
                )
        else:
            profile.append([STATION_MM, round(w, 4), round(w, 4)])
    return {
        "name": name,
        "width_mm": nominal,
        "length_mm": round(len(widths) * STATION_MM, 4),
        "profile": profile,
        "keepouts": keepouts + list(extra),
    }


def convert(outline: dict) -> dict:
    bays = []
    for key, meta in META.items():
        o = outline[key]
        extra = meta.get("keepouts", {})
        b = {k: v for k, v in meta.items() if k != "keepouts"}
        b["run_mm"] = round(len(o["z"]) * STATION_MM, 4)
        b["z_start_mm"] = o["z"][0]
        b["outline_area_per_face_mm2"] = round(o["area_per_face_mm2"], 2)
        b["panels"] = [
            panel(name, o[name], extra.get(name, [])) for name in ("power", "signal")
        ]
        bays.append(b)
    return {"_source": SOURCE, "bays": bays}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument("outline")
    ap.add_argument("out")
    a = ap.parse_args(argv)
    data = convert(json.loads(pathlib.Path(a.outline).read_text()))
    pathlib.Path(a.out).write_text(json.dumps(data, indent=1) + "\n")
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
