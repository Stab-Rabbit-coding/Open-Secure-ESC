#!/usr/bin/env python3
"""Generate SMD solder-pad strip footprints for the signal connectors.

Governed by AGENTS.md. These replace the 2.54 mm through-hole pin headers on
J1 (SWD), J2 (CAN) and J3 (RS-485) for the 30 x 60 mm respin.

WHY
---
On a double-sided board this dense, a through-hole part costs its area TWICE:
it blocks the same footprint on both sides. Measured on this build, nine
through-hole parts occupied 482 mm^2 but consumed 964 mm^2 of the 3600 mm^2
two-sided budget -- 27% of the board for 9 parts. That, not total component
area, is what stopped a 30 x 60 layout converging.

Precedent, not invention: the Vimdrones ESC S50 [47] -- a shipping 6S/50A ESC
in 40 x 17 mm -- specifies "CAN Port Connector: Solder PAD" and a "120 Ohm
with Solder PAD switch". It carries no pin headers at all. Wires solder
directly to surface pads.

WHAT THIS IS AND IS NOT
------------------------
This is a bare solder-pad strip: N rectangular SMD pads on a pitch, with a
silkscreen outline and a pin-1 marker. There is no connector body, no
retention, no keying, and no mating part. A wire or a pogo-pin jig lands on
it directly.

That is a deliberate trade and an ENGINEERING DEFAULT per AGENTS.md Sec.4,
not a verified selection:

  * GAINED: no through-hole, so the opposite side of the board stays usable;
    much smaller area; no connector to source.
  * LOST: no mechanical retention. A soldered wire on a surface pad relies on
    the solder joint alone for strain relief. For J1 (SWD) this is fine -- it
    is a bring-up/debug interface, not a flight connection. For J2/J3, which
    carry CAN and RS-485 off-board in service, strain relief must come from
    somewhere else (a cable tie-down, potting, or a real connector chosen
    later). Flagged in TODO.md.

Pad geometry below is a drafting choice sized for hand-soldering 26-30 AWG
wire, NOT a value from any standard or datasheet. No IPC land-pattern rule
governs a bare wire pad.

THE 1.27 mm PROBE VARIANT (added 2026-08-17)
---------------------------------------------
`SolderPad_1x04_SMD_P1.27mm_Probe` exists for J1 (SWD) only, and it is a
different kind of pad: a PROBE target, not a wire pad. J1 is the one connector
on this board where that trade is safe, for the reason already given above --
"For J1 (SWD) this is fine -- it is a bring-up/debug interface, not a flight
connection." A debug probe lands on it during bring-up and nothing is soldered
to it in service.

1.27 mm is chosen because it is the pitch standard pogo-pin debug jigs use, so
an off-the-shelf 4-pin inline fixture fits. Staying single-row keeps that
fixture trivial; a 2x2 grid would be ~2.5 mm^2 smaller but needs a custom one.

    2.54 mm wire variant   9.22 x 3.20 mm copper, 36.0 mm^2 with courtyard
    1.27 mm probe variant  4.71 x 1.80 mm copper, 12.0 mm^2 with courtyard

Pad-to-pad gap is 1.27 - 0.90 = 0.37 mm, comfortable for any fab. The pads
remain hand-solderable with 30 AWG, just less forgiving. J2/J3 deliberately
KEEP the 2.54 mm wire variant: they leave the board in service and their
solder area is load-bearing in a way J1's is not (TODO.md 12.5.k).

Rejected for J1: Tag-Connect TC2030, which looks like the compact answer but
needs three through-board alignment holes. On a double-sided board those cost
their area twice, making it a net loss here.

Usage:
    python3 symbols/tools/gen_smd_solder_pad_footprints.py
"""
# Authored by Claude Opus 5 (Anthropic) 2026-08-16, TODO.md 12.5.
# AI-generated; the pad geometry is an engineering default, not a datasheet
# or standards value. Not human-authored.

import itertools
import uuid
from pathlib import Path

# Drafting choices, not sourced values.
SILK_W = 0.12
CRTYD_W = 0.05
CRTYD_CLR = 0.25

# name -> (pad count, pad width, pad height, pitch) in mm.
#   2.54 mm variants: wire pads, sized for hand-soldering 26-30 AWG.
#   1.27 mm variant:  probe target for J1 (SWD) -- see the docstring.
VARIANTS = {
    "SolderPad_1x02_SMD_P2.54mm": (2, 1.60, 3.20, 2.54),
    "SolderPad_1x04_SMD_P2.54mm": (4, 1.60, 3.20, 2.54),
    "SolderPad_1x06_SMD_P2.54mm": (6, 1.60, 3.20, 2.54),
    "SolderPad_1x04_SMD_P1.27mm_Probe": (4, 0.90, 1.80, 1.27),
}

DESCR_TMPL = (
    "Bare SMD solder-pad strip, {n} pads, {pitch} mm pitch, {pw} x {ph} mm "
    "pads. Replaces a through-hole pin header so the opposite board side stays "
    "usable -- see symbols/tools/gen_smd_solder_pad_footprints.py. No "
    "connector body, no retention, no mating part: a wire solders directly to "
    "the pad. Pad geometry is an ENGINEERING DEFAULT (AGENTS.md Sec.4), not a "
    "datasheet or IPC value. Precedent: Vimdrones ESC S50 [47] 'CAN Port "
    "Connector: Solder PAD'."
)

PROBE_DESCR_TMPL = (
    "SMD PROBE-TARGET pad strip, {n} pads, {pitch} mm pitch, {pw} x {ph} mm "
    "pads -- a debug-probe landing pattern, NOT a wire-solder pad. For J1 "
    "(SWD) only: a bring-up/debug interface, not a flight connection, so it "
    "trades solder area for board area. {pitch} mm is the pitch standard "
    "pogo-pin debug jigs use, and the strip stays single-row so an "
    "off-the-shelf inline fixture fits. Pad geometry is an ENGINEERING "
    "DEFAULT (AGENTS.md Sec.4), not a datasheet or IPC value. Do NOT use for "
    "J2/J3, which leave the board in service -- see "
    "symbols/tools/gen_smd_solder_pad_footprints.py."
)


def u() -> str:
    """Fresh UUID for a footprint element."""
    return str(uuid.uuid4())


def build(name: str, n: int, pad_w: float, pad_h: float, pitch: float) -> str:
    """Emit one .kicad_mod for an n-pad strip of the given geometry."""
    L: list[str] = []
    add = L.append
    span = (n - 1) * pitch
    half_w = span / 2 + pad_w / 2
    half_h = pad_h / 2

    add(f'(footprint "{name}"')
    add("\t(version 20241229)")
    add('\t(generator "gen_smd_solder_pad_footprints.py")')
    add('\t(generator_version "9.0")')
    add('\t(layer "F.Cu")')
    tmpl = PROBE_DESCR_TMPL if "Probe" in name else DESCR_TMPL
    add(f'\t(descr "{tmpl.format(n=n, pitch=pitch, pw=pad_w, ph=pad_h)}")')
    add(f'\t(tags "solder pad SMD wire connector 1x{n:02d} {pitch}mm")')
    add("\t(attr smd)")

    add('\t(property "Reference" "J**"')
    add(f"\t\t(at 0 {-(half_h + 1.0):.3f} 0)")
    add('\t\t(layer "F.SilkS")')
    add(f'\t\t(uuid "{u()}")')
    add("\t\t(effects (font (size 1 1) (thickness 0.15)))")
    add("\t)")
    add(f'\t(property "Value" "{name}"')
    add(f"\t\t(at 0 {half_h + 1.0:.3f} 0)")
    add('\t\t(layer "F.Fab")')
    add(f'\t\t(uuid "{u()}")')
    add("\t\t(effects (font (size 1 1) (thickness 0.15)))")
    add("\t)")
    add('\t(fp_text user "${REFERENCE}"')
    add("\t\t(at 0 0 0)")
    add('\t\t(layer "F.Fab")')
    add(f'\t\t(uuid "{u()}")')
    add("\t\t(effects (font (size 0.8 0.8) (thickness 0.12)))")
    add("\t)")

    # Courtyard and a silk outline that does not sit on copper.
    cx, cy = half_w + CRTYD_CLR, half_h + CRTYD_CLR
    for layer, width in (("F.CrtYd", CRTYD_W), ("F.SilkS", SILK_W)):
        pts = [(-cx, -cy), (cx, -cy), (cx, cy), (-cx, cy), (-cx, -cy)]
        for (x1, y1), (x2, y2) in itertools.pairwise(pts):
            add(
                f"\t(fp_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) "
                f'(stroke (width {width}) (type solid)) (layer "{layer}") '
                f'(uuid "{u()}"))'
            )
    # Pin-1 marker outside the courtyard.
    add(
        f"\t(fp_circle (center {-(cx + 0.4):.4f} {-half_h + pad_h / 2:.4f}) "
        f"(end {-(cx + 0.4) + 0.15:.4f} {-half_h + pad_h / 2:.4f}) "
        f"(stroke (width {SILK_W}) (type solid)) (fill solid) "
        f'(layer "F.SilkS") (uuid "{u()}"))'
    )

    for i in range(n):
        x = -span / 2 + i * pitch
        add(f'\t(pad "{i + 1}" smd roundrect')
        add(f"\t\t(at {x:.4f} 0)")
        add(f"\t\t(size {pad_w:.4f} {pad_h:.4f})")
        add('\t\t(layers "F.Cu" "F.Paste" "F.Mask")')
        add("\t\t(roundrect_rratio 0.125)")
        add(f'\t\t(uuid "{u()}")')
        add("\t)")

    add("\t(embedded_fonts no)")
    add(")")
    return "\n".join(L) + "\n"


# Wire-pad grids (added 2026-12-06, 70 A plan U9/U10): the 24-way
# power-to-logic interconnect J6/J7 (builds/6s/70A/interconnect.json). A
# single 2.54 mm row of 24 is 60 mm long and a 2 x 12 is 30 mm; neither fits
# the ESC A logic bay, and a 3 x 8 (20 mm) does not fit beside its
# isolators, so the pads go in a 4 x 6 grid (about 14.8 x 13.1 mm). Pads are
# 1.6 x 2.4 mm on a 3.4 mm row pitch: drafting choices for 28 AWG wire.
# Pins are numbered column by column: pin 4k+1..4k+4 in column k+1.
# name -> (columns, rows, pad width, pad height, pitch, row pitch) in mm.
VARIANTS_GRID = {
    "SolderPad_4x6_SMD_P2.54mm": (6, 4, 1.60, 2.40, 2.54, 3.40),
}


def build_grid(name, cols, rows, pad_w, pad_h, pitch, row_pitch) -> str:
    """Emit a rows x cols wire-pad array, numbered column by column."""
    one = build(name, cols, pad_w, pad_h, pitch)
    head, _, _ = one.partition('\t(pad "1" smd roundrect')
    span = (cols - 1) * pitch
    yspan = (rows - 1) * row_pitch
    half_w, half_h = span / 2 + pad_w / 2, yspan / 2 + pad_h / 2
    cx, cy = half_w + CRTYD_CLR, half_h + CRTYD_CLR
    keep = [
        ln.replace(f"1x{cols:02d}", f"{rows}x{cols}").replace(
            f"{cols} pads,", f"{rows} x {cols} pads, {row_pitch} mm row pitch,"
        )
        for ln in head.splitlines()
        if "fp_line" not in ln and "fp_circle" not in ln
    ]
    # Reference and Value go outside the pad grid, not on its pads (the 1-row
    # header puts them at +/-(pad height / 2 + 1.0) mm; code review 2026-12-07).
    for i, ln in enumerate(keep):
        if ln.strip().startswith("(at 0 -"):
            keep[i] = f"\t\t(at 0 {-(cy + 1.0):.3f} 0)"
        elif ln.strip().startswith("(at 0 ") and not ln.strip().startswith("(at 0 0"):
            keep[i] = f"\t\t(at 0 {cy + 1.0:.3f} 0)"
    out = keep[:]
    for layer, width in (("F.CrtYd", CRTYD_W), ("F.SilkS", SILK_W)):
        pts = [(-cx, -cy), (cx, -cy), (cx, cy), (-cx, cy), (-cx, -cy)]
        for (x1, y1), (x2, y2) in itertools.pairwise(pts):
            out.append(
                f"\t(fp_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) "
                f'(stroke (width {width}) (type solid)) (layer "{layer}") '
                f'(uuid "{u()}"))'
            )
    out.append(
        f"\t(fp_circle (center {-(cx + 0.4):.4f} {-yspan / 2:.4f}) "
        f"(end {-(cx + 0.4) + 0.15:.4f} {-yspan / 2:.4f}) "
        f"(stroke (width {SILK_W}) (type solid)) (fill solid) "
        f'(layer "F.SilkS") (uuid "{u()}"))'
    )
    for c in range(cols):
        x = -span / 2 + c * pitch
        for r in range(rows):
            y = -yspan / 2 + r * row_pitch
            out += [
                f'\t(pad "{c * rows + r + 1}" smd roundrect',
                f"\t\t(at {x:.4f} {y:.4f})",
                f"\t\t(size {pad_w:.4f} {pad_h:.4f})",
                '\t\t(layers "F.Cu" "F.Paste" "F.Mask")',
                "\t\t(roundrect_rratio 0.125)",
                f'\t\t(uuid "{u()}")',
                "\t)",
            ]
    out += ["\t(embedded_fonts no)", ")"]
    return "\n".join(out) + "\n"


def main() -> None:
    """Write every variant into this repo's own .pretty library.

    --only NAME writes one footprint, so the others keep their UUIDs.
    """
    import sys

    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    repo = Path(__file__).resolve().parents[2]
    out = repo / "symbols" / "footprints" / "Open_Secure_ESC.pretty"
    out.mkdir(parents=True, exist_ok=True)
    for name, args in VARIANTS_GRID.items():
        if only in (None, name):
            (out / f"{name}.kicad_mod").write_text(build_grid(name, *args), "utf-8")
            print(f"wrote {name}.kicad_mod")
    for name, (n, pw, ph, pitch) in VARIANTS.items():
        if only not in (None, name):
            continue
        (out / f"{name}.kicad_mod").write_text(
            build(name, n, pw, ph, pitch), encoding="utf-8"
        )
        span = (n - 1) * pitch + pw
        print(
            f"wrote {name}.kicad_mod  ({n} pads, {pitch} mm pitch, "
            f"{span:.2f} x {ph:.2f} mm copper)"
        )


if __name__ == "__main__":
    main()
