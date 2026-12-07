#!/usr/bin/env python3
"""SOIC-20W land with a 7.6 mm pad gap across the isolation barrier.

Governed by AGENTS.md. Plan U10 (70 A placement), 2026-12-06.

WHY
---
U3 (ADM3057E) and U4 (ADM2582E) straddle the isolation barrier. R4 requires
7.5 mm (0.295 in) creepage and clearance, input to output ([9] Table 6), and
[9] footnote 2 to Table 6 warns that the pad layout has to keep it. KiCad 9's
stock Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm puts its pads at x = +/-4.65 mm
with a 2.05 mm length, so the inner pad edges are 7.25 mm apart. That is under
R4.

This land keeps the stock toe (outer pad edge at +/-5.675 mm), and moves the
inner pad edge out to +/-3.80 mm, for a 7.60 mm pad gap. The 0.1 mm above R4
is a JUDGEMENT CALL for etch tolerance; no standard was cited for it.

What the land does and does not guarantee (corrected 2026-12-07, sprint-close
review). The 7.60 mm pad gap bounds the COPPER spacing across the barrier.
It does not bound the spacing between the LEADS. RW-20 [79] p. 1 gives a lead
span of 10.00-10.65 mm and a foot of 0.40-1.27 mm, so the innermost heel is at
10.00 / 2 - 1.27 = 3.73 mm. At that tolerance corner the foot overhangs the
pad's inner edge by 0.07 mm, and the leads are 7.46 mm apart. The isolator's
own external creepage and clearance rating governs lead spacing: ADM3057E
7.8 mm ([10] Table 4 p. 10), ADM2582E per [9] Table 6. The 0.07 mm heel
overhang at the corner is accepted as a JUDGEMENT CALL; the nominal heel is
covered.

Everything else (courtyard, silk, fab outline, pin numbering) is copied from
the stock footprint, which this script reads at run time.

Usage:
    python3 symbols/tools/gen_soic20w_creepage.py
"""
# Authored by Claude (Anthropic) 2026-12-06. AI-generated; not human-authored.

import pathlib
import re
import sys

STOCK = pathlib.Path(
    "/opt/kicad-9.0.2/usr/share/kicad/footprints/Package_SO.pretty/"
    "SOIC-20W_7.5x12.8mm_P1.27mm.kicad_mod"
)
NAME = "SOIC-20W_7.5x12.8mm_P1.27mm_Creep7.6"
OUT = (
    pathlib.Path(__file__).resolve().parents[1]
    / "footprints"
    / "Open_Secure_ESC.pretty"
    / f"{NAME}.kicad_mod"
)
TOE_MM = 5.675  # stock outer pad edge (4.65 + 2.05 / 2)
INNER_MM = 3.80  # pad gap 7.60 mm
PAD_LEN = TOE_MM - INNER_MM
PAD_X = (TOE_MM + INNER_MM) / 2


def convert(text: str) -> str:
    text = text.replace(
        '(footprint "SOIC-20W_7.5x12.8mm_P1.27mm"', f'(footprint "{NAME}"', 1
    )
    text = re.sub(
        r'\(property "Value" "SOIC-20W_7.5x12.8mm_P1.27mm"',
        f'(property "Value" "{NAME}"',
        text,
        count=1,
    )
    text = re.sub(
        r'\(descr "[^"]*"\)',
        '(descr "SOIC-20W (RW-20) land with a 7.60 mm pad gap across the '
        "isolation barrier (R4 7.5 mm, [9] Table 6). Stock KiCad 9 land with "
        'inner pad edges moved from 3.625 to 3.80 mm; see symbols/tools/gen_soic20w_creepage.py")',
        text,
        count=1,
    )

    def pad(m: re.Match) -> str:
        body = m.group(0)
        x = float(re.search(r"\(at (-?[\d.]+) (-?[\d.]+)", body).group(1))
        sign = 1 if x > 0 else -1
        body = re.sub(
            r"\(at -?[\d.]+ (-?[\d.]+)\)",
            lambda a: f"(at {sign * PAD_X:.4f} {a.group(1)})",
            body,
            count=1,
        )
        return re.sub(
            r"\(size [\d.]+ ([\d.]+)\)",
            lambda a: f"(size {PAD_LEN:.4f} {a.group(1)})",
            body,
            count=1,
        )

    out, n = re.subn(
        r'\(pad "\d+" smd roundrect\s*\(at [^)]*\)\s*\(size [^)]*\)', pad, text
    )
    if n != 20:
        raise SystemExit(f"expected 20 pads in the stock footprint, found {n}")
    return out


def main() -> int:
    if not STOCK.is_file():
        print(f"stock footprint not found: {STOCK}", file=sys.stderr)
        return 1
    OUT.write_text(convert(STOCK.read_text()), encoding="utf-8")
    print(f"wrote {OUT.name}: pads {PAD_LEN:.3f} mm long at x = +/-{PAD_X:.4f} mm")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
