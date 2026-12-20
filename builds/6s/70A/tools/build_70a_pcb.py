#!/usr/bin/env python3
"""Build the four 70 A Nacelle-64 boards: outlines, footprints, nets, placement.

Governed by AGENTS.md. Plan U10/U11 (placement), 2026-12-06. Gate P picks
(docs/design-70a-nacelle64-partition.md §8.2): ESC A `axial_shared_gap`
(isolators on the logic board), ESC B `isolators_on_power_shared_gap`
(isolators on the power board).

Run under KiCad 9's Python: `kicad-python3 builds/6s/70A/tools/build_70a_pcb.py`.

WHAT IT BUILDS
--------------
One .kicad_pcb per bay, under builds/6s/70A/<build>/pcb/ (beside, not in,
the generated schematic folder):

    ESC A (CAN_485_faraday_sameend_faceted): A power (46 mm), A logic (38 mm)
    ESC B (CAN_485_faraday_faceted):         B power (60 mm), B logic (22 mm)

- **Outline.** Each 1 mm station of the issue 23 re-issue (Serenity-UAV
  f3797cc, docs/tools/bay_lists/serenity_f3797cc_outline.json) gives a power
  panel width (x > 0) and a signal panel width (x < 0) from the hinge at
  x = 0. The two panels are one board: the hinge is not a board edge (owner
  rule, 2026-12-06), so the outline is the stepped union. y runs aft from the
  forward end of the bay.
- **Nets.** From the committed schematic's netlist, by (reference, pad).
  Each board gets the parts of its own sheet; nets that cross to the other
  board end at the interconnect pads (J6 logic, J7 power).
- **Isolation (owner ruling 19.7.h).** One shared barrier, the CAN and
  RS-485 domains on its far side with a 7.6 mm gap between them. The scored
  layout (barrier across the board) does not fit either bay's ends (design
  doc §9), so the barrier runs ALONG the board, beside the signal-panel edge:
  the isolated strip is the outer x < 0 edge, the two domains are one behind
  the other in y, and each isolator straddles the barrier with its field
  pins facing the edge. Rule areas keep all copper out of the barrier
  (7.6 mm, pad gap of the Creep7.6 land) and the domain gap (7.6 mm).
- **Placement.** Isolators and a few structural parts are anchored. The rest
  are packed: each part tries positions nearest the parts it shares a signal
  net with, inside its domain and region, on the faces its height allows.
  Faces: F (top) is the OUTER face (cap 2.65 mm, owner 2026-12-06), B
  (bottom) the INNER face (cap 1.1 mm). Heights come from HEIGHT_MAX_MM.

WHAT IT DOES NOT DO
-------------------
No copper is drawn here except the GND/isolated-ground reference planes. Routing is
route_70a_pcb.py. Stackup, copper weight and conductor sizing are open
(19.4.b): the boards are NOT for fabrication.

Usage:
    kicad-python3 builds/6s/70A/tools/build_70a_pcb.py [--board A-power ...]
"""
# Authored by Claude (Anthropic) 2026-12-06. AI-generated; not human-authored.

import argparse
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
ROOT70 = HERE.parent
REPO = HERE.parents[3]
# Envelope adopted by the owner 2026-12-07 (design doc §8.3): ESC A full rectangles.
OUTLINE = REPO / "docs/tools/bay_lists/serenity_82176f3_outline.json"
REPO_FP = REPO / "symbols/footprints/Open_Secure_ESC.pretty"
STOCK_FP = Path("/usr/share/kicad/footprints")
ORIGIN = (60.0, 40.0)  # board-local (0, 0) on the KiCad sheet, mm

EDGE_MM = 0.3  # courtyard to board edge (judgement call)
GRID_MM = 0.25  # packer search grid, JUDGEMENT CALL
BARRIER_HALF_MM = 3.8  # Creep7.6 land: inner pad edges at +/-3.80 mm
DOMAIN_GAP_MM = 7.6  # owner 7.5 mm (19.7.h) + 0.1 mm etch allowance
SOIC_PAD_HALF_Y = 5.715 + 0.3  # end pin centre + half pad width (stock land)
SOIC_TOE_MM = (
    5.675  # Creep7.6 outer pad edge (symbols/tools/gen_soic20w_creepage.py TOE_MM)
)

BUILDS = {
    "A": "CAN_485_faraday_sameend_faceted",
    "B": "CAN_485_faraday_faceted",
}

# Max seated height, mm. Parts over INNER_CAP go on F (outer) only.
INNER_CAP = 1.1
HEIGHT_MAX_MM = {
    "Toshiba_2-5W1A": 1.10,  # [49] p. 9
    "Vishay_WSLP2512": 0.889,  # [23] p. 2
    "TI_PW0008A": 1.2,  # [22] p. 33
    "TI_RTA0040B": 0.8,  # [21] p. 98
    "Wurth_WE-SHC": 1.9,  # [51] p. 1
    "KEMET_C1210": 1.9,  # [71]
    # W1-W5: the X5 C110 bar (BW-1), 1.3 x 1.0 mm laid flat, on the shared
    # land. ASSUMED 1.0 mm + <= 0.05 mm solder (part unsourced, 19.4.p), so
    # it may go on the inner face. The X4 fallback (16 AWG, about 1.4 mm with
    # solder, 19.4.k) would NOT fit the inner face.
    "Belden8013": 1.05,
    "TI_DBV0006A": 1.45,  # [75]
    "TI_DQN0004A": 0.4,  # [76]
    "Wurth_WE-MAPI": 2.0,  # [78]
    "SOIC-20W": 2.65,  # [79], [80]
    "Texas_RHB0032E": 1.0,  # [44] RHB package, JEDEC max; judgement
    "Infineon_PG-USON": 0.6,  # [45], judgement
    # Wire pads: the wire itself is over every cap. 3.0 is a FLAG value that
    # forces the outer face; the axial wire exit at the board end is open
    # (WBS 19.7.n). It is not a height.
    "SolderWirePad": 3.0,
    "SolderWire-6sqmm": 3.0,
    # 0402/0805 passives: MPNs open (19.4.ad). ASSUMED <= 1.1 mm; an inner-
    # face part's MPN shall be chosen to that height.
    "C_0402": 0.6,
    "R_0402": 0.6,
    "L_0402": 0.6,
    "C_0805": 1.1,
    "R_0805": 0.6,
    # Harness pads (J1/J2/J3/J6/J7): the pad alone; the soldered wire's height
    # on the face is open (WBS 19.7.m). UNVERIFIED — needs primary source (see TODO.md).
    "SolderPad": 0.5,
}


def height(fp_name: str) -> float:
    for k, v in HEIGHT_MAX_MM.items():
        if k in fp_name:
            return v
    raise SystemExit(f"no height for footprint {fp_name}: add it to HEIGHT_MAX_MM")


# --------------------------------------------------------------------- geometry


class Rect:
    __slots__ = ("x0", "x1", "y0", "y1")

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = (
            min(x0, x1),
            min(y0, y1),
            max(x0, x1),
            max(y0, y1),
        )

    def hits(self, o: "Rect") -> bool:
        return (
            self.x0 < o.x1 - 1e-6
            and o.x0 < self.x1 - 1e-6
            and self.y0 < o.y1 - 1e-6
            and o.y0 < self.y1 - 1e-6
        )

    def inside(self, o: "Rect") -> bool:
        return (
            self.x0 >= o.x0 - 1e-6
            and self.x1 <= o.x1 + 1e-6
            and self.y0 >= o.y0 - 1e-6
            and self.y1 <= o.y1 + 1e-6
        )

    def __repr__(self):
        return f"Rect({self.x0:.2f},{self.y0:.2f},{self.x1:.2f},{self.y1:.2f})"


class Bay:
    """Stations of one bay: power (x>0) and signal (x<0) widths per 1 mm of y."""

    def __init__(self, name: str):
        d = json.loads(OUTLINE.read_text())[name]
        self.name = name
        self.P = [float(v) for v in d["power"]]
        self.S = [float(v) for v in d["signal"]]
        self.z0 = d["z"][0]
        self.n = len(self.P)

    def fits(self, r: Rect, edge: float = EDGE_MM) -> bool:
        """True if r, grown by edge, lies on the board (stepped outline)."""
        ya, yb = r.y0 - edge, r.y1 + edge
        if ya < -1e-6 or yb > self.n + 1e-6:
            return False
        for i in range(
            max(0, math.floor(ya + 1e-6)), min(self.n, math.ceil(yb - 1e-6))
        ):
            if r.x0 < -self.S[i] + edge - 1e-6 or r.x1 > self.P[i] - edge + 1e-6:
                return False
        return True

    def outline(self) -> list[tuple[float, float]]:
        """Stepped polygon, clockwise in KiCad coordinates (y down)."""
        rows = [i for i in range(self.n) if self.P[i] > 0 or self.S[i] > 0]
        right, left = [], []
        for i in rows:
            right += [(self.P[i], i), (self.P[i], i + 1)]
            left += [(-self.S[i], i), (-self.S[i], i + 1)]
        pts = right + left[::-1]
        out = []
        for p in pts:  # drop repeats and collinear points
            if out and abs(out[-1][0] - p[0]) < 1e-9 and abs(out[-1][1] - p[1]) < 1e-9:
                continue
            out.append(p)
        clean = []
        for k, p in enumerate(out):
            a, c = out[k - 1], out[(k + 1) % len(out)]
            if (abs(a[0] - p[0]) < 1e-9 and abs(c[0] - p[0]) < 1e-9) or (
                abs(a[1] - p[1]) < 1e-9 and abs(c[1] - p[1]) < 1e-9
            ):
                continue
            clean.append(p)
        return clean


# --------------------------------------------------------------------- netlist


def netlist(build: str):
    sch = next((ROOT70 / build / "kicad").glob("open_secure_esc_*.kicad_sch"))
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "n.net"
        subprocess.run(
            ["kicad-cli", "sch", "export", "netlist", "-o", str(out), str(sch)],
            check=True,
            capture_output=True,
        )
        text = out.read_text()
    comps = {}
    for block in text.split("(comp (ref ")[1:]:
        ref = re.match(r'"([^"]+)"', block).group(1)
        head = block.split("(libsource")[0]
        fp = re.search(r'\(footprint "([^"]*)"\)', head)
        sheet = re.search(r'\(sheetpath \(names "([^"]*)"\)', block).group(1)
        comps[ref] = {"fp": fp.group(1) if fp else "", "sheet": sheet}
    pads = {}
    for chunk in text[text.index("(nets") :].split("(net (code")[1:]:
        name = re.search(r'\(name "([^"]*)"\)', chunk).group(1)
        for ref, pin in re.findall(
            r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', chunk
        ):
            pads[(ref, pin)] = name
    return comps, pads


def load_fp(spec: str):
    lib, name = spec.split(":", 1)
    path = REPO_FP if lib == "Open_Secure_ESC" else STOCK_FP / f"{lib}.pretty"
    fp = pcbnew.FootprintLoad(str(path), name)
    if fp is None:
        raise SystemExit(f"footprint not found: {spec}")
    return fp


def courtyard_wh(fp) -> tuple[float, float]:
    poly = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = poly.BBox() if poly.OutlineCount() else fp.GetBoundingBox(False)
    return pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())


def is_tht(fp) -> bool:
    return any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())


# --------------------------------------------------------------------- isolation


def isolation_plan(
    bay: Bay, xb_u3: float, xb_u4: float, y_u3_pads: float, closed_aft: bool
):
    """Anchors and rule areas for the lengthwise shared barrier.

    U3 (CAN) forward, U4 (RS-485) aft, both rotated 180 deg so field pins
    (11-20) face the signal-panel edge (x < 0). Returns (anchors, rules,
    domains), all in board-local mm.
    """
    h = BARRIER_HALF_MM
    yc3 = y_u3_pads + SOIC_PAD_HALF_Y
    y3_end = yc3 + SOIC_PAD_HALF_Y
    y4_start = y3_end + DOMAIN_GAP_MM
    yc4 = y4_start + SOIC_PAD_HALF_Y
    y4_end = yc4 + SOIC_PAD_HALF_Y
    edge = -max(bay.S)
    anchors = {
        "U3": (xb_u3, yc3, 180.0, "F"),
        "U4": (xb_u4, yc4, 180.0, "F"),
    }
    y_top = 0.0
    if closed_aft:
        y_iso_end = y4_end + 0.5
        rules = [
            ("barrier-U3", Rect(xb_u3 - h, y_top, xb_u3 + h, y3_end)),
            ("domain-gap", Rect(edge, y3_end, max(xb_u3, xb_u4) + h, y4_start)),
            ("barrier-U4", Rect(xb_u4 - h, y4_start, xb_u4 + h, y_iso_end)),
            (
                "barrier-aft",
                Rect(edge, y_iso_end, xb_u4 + h, y_iso_end + 2 * h),
            ),
        ]
        iso_rs = Rect(edge, y4_start, xb_u4 - h, y_iso_end)
    else:
        rules = [
            ("barrier-U3", Rect(xb_u3 - h, y_top, xb_u3 + h, y3_end)),
            ("domain-gap", Rect(edge, y3_end, max(xb_u3, xb_u4) + h, y4_start)),
            ("barrier-U4", Rect(xb_u4 - h, y4_start, xb_u4 + h, bay.n)),
        ]
        iso_rs = Rect(edge, y4_start, xb_u4 - h, bay.n)
    domains = {
        "iso_can": [Rect(edge, y_top, xb_u3 - h, y3_end)],
        "iso_rs485": [iso_rs],
    }
    return anchors, rules, domains


ISO_DOMAIN = {
    "iso_can": {"C11", "C12", "C13", "C14", "FB1", "FB2", "J2"},
    "iso_rs485": {"C15", "C16", "C17", "C18", "FB3", "FB4", "J3"},
}


# --------------------------------------------------------------------- boards

# Board specs. Anchors: ref -> (x, y, rot, side). Regions: ref -> Rect the
# part's courtyard must stay inside. "SH1" encloses SHIELDED refs.
SHIELDED = ("U5", "C5", "C6", "C7", "C8", "C9")
# Copper-free opening inside the frame's solder pads (footprint pads at
# x +/-10.35 mm, 1.5 mm wide; y +/-7.55 mm, 1.5 mm wide), x by y at rot 0.
SHIELD_INNER = (19.2, 13.6)
# May also sit under the shield (plan U10, 2026-12-06, JUDGEMENT CALL): the
# current-sense amplifiers and short passives. The frame is 1.9 mm max [51]
# and the cover height is a reference value only (19.4.j), so nothing over
# 1.2 mm goes under it.
SHIELD_OK = {"U6", "U7", "U8", "C24", "C25", "C26", "C27", "R8", "R15", "R16", "U10"}


def spec_A_logic(bay):
    # Full rectangle since the 82176f3 envelope: both isolators cross the
    # hinge line (x > 0) on the same barrier line. Barrier at x -3.9 (was -4.0,
    # 2026-12-20): the outer-face bus pads need 3.78 mm between the 0.3 mm edge
    # margin and the isolator courtyards.
    anchors, rules, domains = isolation_plan(bay, -3.9, -3.9, 0.6, closed_aft=False)
    anchors["J6"] = (10.0, 30.7, 0.0, "F")  # 4 x 6, aft end, toward A power
    # Bus pigtail pads on the OUTER face at the signal-panel edge (owner 2026-12-20,
    # Serenity-UAV ESC A logic bay fit): the inner face leaves 0.022 in for a wire to
    # leave the pad; the outer face, taken straight off the board, leaves 0.177 in.
    # The pigtails carry the connectors off the board (an on-board GH header is 4.25 mm
    # tall, over the 2.65 mm outer-face cap). Each pad pair stays in its own iso domain.
    anchors["J2"] = (-11.79, 6.6, 90.0, "F")
    anchors["J3"] = (-11.79, 26.4, 90.0, "F")
    return {
        "route_margin": LOGIC_ROUTE_MARGIN,
        "both_faces": ("J6",),
        "default_target": (8.0, 12.0),
        "anchors": anchors,
        "rules": rules,
        "domains": domains,
        "regions": {},
    }


def spec_B_logic(bay):
    anchors = {"J6": (-6.2, 6.95, 0.0, "F")}  # forward end, toward B power
    extra = {
        "route_margin": LOGIC_ROUTE_MARGIN,
        "both_faces": ("J6",),
        "default_target": (8.0, 11.0),
    }
    rules = [("keyrib", Rect(7.3, 0, 11.3, bay.n), "B")]  # bottom only (§1.1)
    return {
        **extra,
        "anchors": anchors,
        "rules": [],
        "domains": {},
        "regions": {},
        "footprint_keepouts": rules,
    }


def spec_power(bay, esc):
    """Power-stage anchors. ESC A: every lead forward. ESC B: pack forward,
    phases and J7 aft. HS FETs on F, LS FETs under them on B (vertical
    switching loop), shunts on B aft of the LS pair (judgement call)."""
    n = bay.n
    a = {}
    if esc == "A":
        a.update(
            {
                "J5A": (6.6, 4.6, 0, "F"),
                "J5B": (15.4, 4.6, 0, "F"),
                "J4A": (-8.4, 3.1, 90, "F"),
                "J4B": (-8.4, 8.9, 90, "F"),
                "J4C": (-8.4, 14.7, 90, "F"),
                "J7": (-6.2, 6.95, 0, "B"),
            }
        )
        x0, y0 = 1.5, 9.2  # FETs aft of J5, clear of J7 (B face, x < 1.25)
    else:
        a.update(
            {
                "J5A": (6.6, 4.6, 0, "F"),
                "J5B": (15.4, 4.6, 0, "F"),
                "J4A": (5.3, n - 5.6, 0, "F"),
                "J4B": (10.9, n - 5.6, 0, "F"),
                "J4C": (16.5, n - 5.6, 0, "F"),
                "J7": (-6.2, n - 6.95, 0, "F"),
            }
        )
        x0, y0 = 2.3, 9.2  # clear of the isolators' logic-side courtyard
    fet_w, fet_h = 5.74, 7.54
    cols = (
        (("Q1", "Q7"), ("Q2", "Q8"), "R1"),
        (("Q3", "Q9"), ("Q4", "Q10"), "R2"),
        (("Q5", "Q11"), ("Q6", "Q12"), "R3"),
    )
    for c, (hs, ls, shunt) in enumerate(cols):
        x = x0 + fet_w / 2 + c * fet_w
        for k, (h, l) in enumerate(zip(hs, ls)):
            y = y0 + fet_h / 2 + k * fet_h
            a[h] = (x, y, 0, "F")
            a[l] = (x, y, 0, "B")
        a[shunt] = (x, y0 + 2 * fet_h + 4.2, 90, "B")
    return a, y0


def spec_A_power(bay):
    anchors, _ = spec_power(bay, "A")
    return {"anchors": anchors, "rules": [], "domains": {}, "regions": {}}


def spec_B_power(bay):
    anchors, rules, domains = isolation_plan(bay, -4.0, -4.0, 0.6, closed_aft=True)
    pa, _ = spec_power(bay, "B")
    anchors.update(pa)
    return {"anchors": anchors, "rules": rules, "domains": domains, "regions": {}}


# Routing room on the logic boards (plan U14, 2026-12-07, judgement call):
# each packed courtyard grows by this much per side, for escapes and vias;
# fine-pitch ICs get more. Anchored parts and isolated-domain parts get none.
# On the logic boards J6 blocks both faces (vias cannot sit under its pads).
# The power boards pack with no routing margin: they do not fit with it
# (brief OF-1); U5's escapes are an open U13 item.
LOGIC_ROUTE_MARGIN = {"*": 0.35, "U1": 1.2, "U2": 0.9}

BOARDS = {
    "A-power": ("A", "A power", "/Power board/", spec_A_power),
    "A-logic": ("A", "A logic", "/Logic board/", spec_A_logic),
    "B-power": ("B", "B power", "/Power board/", spec_B_power),
    "B-logic": ("B", "B logic", "/Logic board/", spec_B_logic),
}


# --------------------------------------------------------------------- packer


def fp_rect(x, y, w, h, rot):
    if round(rot) % 180 == 90:
        w, h = h, w
    return Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


_INFO = {}


def part_info(comps):
    """Courtyard size, 'too tall for the inner face' and through-hole, cached."""
    wh, tall, tht = {}, {}, {}
    for r, c in comps.items():
        if c["fp"] not in _INFO:
            fp = load_fp(c["fp"])
            _INFO[c["fp"]] = (courtyard_wh(fp), height(c["fp"]) > INNER_CAP, is_tht(fp))
        wh[r], tall[r], tht[r] = _INFO[c["fp"]]
    return wh, tall, tht


def pack(board_key, bay, comps, pads, spec, seed=0):
    """Return placement {ref: (x, y, rot, side)} and a list of failures.

    seed 0 is the plain greedy order; other seeds jitter each part's target
    and shuffle parts of similar area, for restarts.
    """
    import random

    rng = random.Random(seed)
    refs = sorted(comps)
    wh, tall, tht = part_info(comps)
    margin = spec.get("route_margin", {})
    no_margin = set(spec["anchors"]) | {m for d in ISO_DOMAIN.values() for m in d}

    def grow(r):
        return 0.0 if r in no_margin else margin.get(r, margin.get("*", 0.0))

    wh = {r: (w + 2 * grow(r), h + 2 * grow(r)) for r, (w, h) in wh.items()}
    tht = {r: v or r in spec.get("both_faces", ()) for r, v in tht.items()}
    anchors = dict(spec["anchors"])
    rules = spec["rules"]
    domains = spec["domains"]
    fkeep = spec.get("footprint_keepouts", [])
    occ = {"F": [], "B": []}
    placed = {}
    fails = []

    def domain_of(r):
        for d, members in ISO_DOMAIN.items():
            if r in members and d in domains:
                return d
        return None

    def ok(r, rect, side):
        if not bay.fits(rect):
            return False
        sides = ("F", "B") if tht[r] else (side,)
        for s in sides:
            if any(rect.hits(o) for _, o in occ[s]):
                return False
        if r not in ("U3", "U4"):
            if any(rect.hits(rr) for _n, rr in rules):
                return False
            d = domain_of(r)
            if d:
                if not any(rect.inside(z) for z in domains[d]):
                    return False
            else:
                for zs in domains.values():
                    if any(rect.hits(z) for z in zs):
                        return False
        for _n, rr, s in fkeep:
            if s in sides and rect.hits(rr):
                return False
        if r not in SHIELDED and r not in SHIELD_OK and "SH1" in placed:
            sx, sy, srot, sside = placed["SH1"]
            iw, ih = SHIELD_INNER if int(srot) % 180 == 0 else SHIELD_INNER[::-1]
            inner = Rect(sx - iw / 2, sy - ih / 2, sx + iw / 2, sy + ih / 2)
            if sside in sides and rect.hits(inner):
                return False  # the shield's inside is U5's
        if r in SHIELD_OK and "SH1" in placed:
            sx, sy, srot, sside = placed["SH1"]
            iw, ih = SHIELD_INNER if int(srot) % 180 == 0 else SHIELD_INNER[::-1]
            inner = Rect(
                sx - iw / 2 + 0.3,
                sy - ih / 2 + 0.3,
                sx + iw / 2 - 0.3,
                sy + ih / 2 - 0.3,
            )
            # 0.3 mm inside the frame-pad opening and 1.0 mm outside the
            # frame: courtyard-to-frame-pad spacing, JUDGEMENT CALL.
            outer = Rect(
                sx - iw / 2 - 1.0,
                sy - ih / 2 - 1.0,
                sx + iw / 2 + 1.0,
                sy + ih / 2 + 1.0,
            )
            if sside in sides and rect.hits(outer) and not rect.inside(inner):
                return False  # either fully inside the opening or clear of the frame
        if r in SHIELDED and "SH1" in placed:
            sx, sy, srot, _ = placed["SH1"]
            iw, ih = SHIELD_INNER if int(srot) % 180 == 0 else SHIELD_INNER[::-1]
            inner = Rect(
                sx - iw / 2 + 0.3,
                sy - ih / 2 + 0.3,
                sx + iw / 2 - 0.3,
                sy + ih / 2 - 0.3,
            )
            if side != placed["SH1"][3] or not rect.inside(inner):
                return False
        return True

    def put(r, x, y, rot, side):
        rect = fp_rect(x, y, *wh[r], rot)
        placed[r] = (x, y, rot, side)
        for s in ("F", "B") if tht[r] else (side,):
            if r == "SH1":
                # the frame wall only: four 1.0 mm strips. The frame pads are
                # 1.5 mm wide; the inner-opening test above (SHIELD_INNER is
                # inside the pads) covers the rest. JUDGEMENT CALL.
                for strip in (
                    Rect(rect.x0, rect.y0, rect.x1, rect.y0 + 1.0),
                    Rect(rect.x0, rect.y1 - 1.0, rect.x1, rect.y1),
                    Rect(rect.x0, rect.y0, rect.x0 + 1.0, rect.y1),
                    Rect(rect.x1 - 1.0, rect.y0, rect.x1, rect.y1),
                ):
                    occ[s].append((r, strip))
            else:
                occ[s].append((r, rect))

    for r, (x, y, rot, side) in anchors.items():
        if r not in comps:
            continue
        rect = fp_rect(x, y, *wh[r], rot)
        # isolators: the copper (pads) must be on the board; the courtyard
        # corner may overhang an absent station (A logic, y < 2, x > 0)
        fit = (
            fp_rect(x, y, 2 * SOIC_TOE_MM, 2 * SOIC_PAD_HALF_Y, rot)
            if r in ("U3", "U4")
            else rect
        )
        if not bay.fits(fit):
            fails.append(f"anchor {r} outside the board at {rect}")
        sides = ("F", "B") if tht[r] else (side,)
        for s in sides:
            for o_ref, o in occ[s]:
                if rect.hits(o):
                    fails.append(f"anchor {r} overlaps {o_ref}")
        # anchors other than the isolators keep out of the barrier, the
        # domain gap, the isolated domains and footprint keep-outs too
        if r not in ("U3", "U4"):
            for name, rr in rules:
                if rect.hits(rr):
                    fails.append(f"anchor {r} is in rule area {name}")
            for dname, zs in domains.items():
                if r in ISO_DOMAIN.get(dname, ()):
                    continue  # its own domain (the bus pads, 2026-12-20)
                if any(rect.hits(z) for z in zs):
                    fails.append(f"anchor {r} is in an isolated domain")
            for name, rr, s in fkeep:
                if s in sides and rect.hits(rr):
                    fails.append(f"anchor {r} is in footprint keep-out {name}")
        put(r, x, y, rot, side)

    # signal-net neighbours (power nets excluded: they are everywhere)
    big = {"GND", "VM", "3V3", "5V", "PH_A", "PH_B", "PH_C"}
    nets_of = {}
    for (ref, _pin), net in pads.items():
        if ref in comps and net not in big and not net.startswith("unconnected"):
            nets_of.setdefault(ref, set()).add(net)

    def target(r):
        pts = [
            placed[o][:2]
            for o in placed
            if nets_of.get(r, set()) & nets_of.get(o, set())
        ]
        if not pts:
            return None
        return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    xmin = -max(bay.S)
    xmax = max(bay.P)
    xs = [xmin + i * GRID_MM for i in range(int((xmax - xmin) / GRID_MM) + 1)]
    ys = [i * GRID_MM for i in range(int(bay.n / GRID_MM) + 1)]
    cand = [(x, y) for x in xs for y in ys]

    jit = {r: (rng.uniform(-1, 1) if seed else 0.0) for r in refs}
    order = sorted(
        (r for r in refs if r not in placed),
        key=lambda r: (
            r != "SH1",
            r not in SHIELDED,
            not tall[r],
            -wh[r][0] * wh[r][1] * (1 + 0.3 * jit[r]),
        ),
    )
    # U5 group goes in after SH1; parts with neighbours placed last
    for r in order:
        t = None
        split_shield = seed % 2 == 1  # odd seeds: driver and amps at opposite ends
        if r in SHIELDED and "SH1" in placed and not split_shield:
            t = placed["SH1"][:2]
        elif (r in SHIELDED or r in ("U6", "U7", "U8")) and "SH1" in placed:
            # U5 and its parts at one end of the opening, the sense amps at
            # the other, so neither fragments the space (judgement call)
            sx, sy, srot, _ = placed["SH1"]
            iw, ih = SHIELD_INNER if int(srot) % 180 == 0 else SHIELD_INNER[::-1]
            sgn = -1 if r in SHIELDED else 1
            if iw >= ih:
                t = (sx + sgn * (iw / 2 - 4.5), sy)
            else:
                t = (sx, sy + sgn * (ih / 2 - 4.5))
            if r in SHIELDED and r != "U5" and "U5" in placed:
                t = placed["U5"][:2]
        if t is None:
            t = target(r) or spec.get("default_target", (0.0, bay.n / 2))
        if seed and r not in SHIELDED:
            t = (t[0] + rng.uniform(-4, 4), t[1] + rng.uniform(-4, 4))
        sides = ["F"] if tall[r] else (["F", "B"] if tht[r] else ["B", "F"])
        if r in SHIELDED:
            sides = [placed["SH1"][3]] if "SH1" in placed else ["F"]
        best = None
        for x, y in sorted(cand, key=lambda p: (p[0] - t[0]) ** 2 + (p[1] - t[1]) ** 2):
            for side in sides:
                for rot in (0.0, 90.0):
                    rect = fp_rect(x, y, *wh[r], rot)
                    if ok(r, rect, side):
                        best = (x, y, rot, side)
                        break
                if best:
                    break
            if best:
                break
        if best is None:
            fails.append(f"no room for {r} ({wh[r][0]:.2f} x {wh[r][1]:.2f} mm)")
            continue
        put(r, *best)
    return placed, fails


# --------------------------------------------------------------------- board out


def mm(x, y):
    return pcbnew.VECTOR2I_MM(ORIGIN[0] + x, ORIGIN[1] + y)


def add_outline(board, pts):
    for k in range(len(pts)):
        a, b = pts[k], pts[(k + 1) % len(pts)]
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.05))
        board.Add(s)


def rect_zone(board, rect, layers, net=None, rule=False, name=""):
    z = pcbnew.ZONE(board)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for p in (
        (rect.x0, rect.y0),
        (rect.x1, rect.y0),
        (rect.x1, rect.y1),
        (rect.x0, rect.y1),
    ):
        ch.Append(mm(*p))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    ls = pcbnew.LSET()
    for lay in layers:
        ls.addLayer(lay)
    z.SetLayerSet(ls)
    if rule:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetZoneName(name)
    else:
        z.SetNet(net)
        z.SetLocalClearance(pcbnew.FromMM(0.3))  # JUDGEMENT CALL  # JUDGEMENT CALL
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetZoneName(name)
    board.Add(z)
    return z


def outline_zone(board, pts, layers, net, name, priority=0):
    z = pcbnew.ZONE(board)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for p in pts:
        ch.Append(mm(*p))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    ls = pcbnew.LSET()
    for lay in layers:
        ls.addLayer(lay)
    z.SetLayerSet(ls)
    z.SetNet(net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(pcbnew.FromMM(0.3))  # JUDGEMENT CALL
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetZoneName(name)
    board.Add(z)
    return z


CU4 = None


def build(board_key: str, write: bool = True, seeds: int = 40):
    esc, bay_name, sheet, specf = BOARDS[board_key]
    build_dir = ROOT70 / BUILDS[esc] / "kicad"
    comps_all, pads = netlist(BUILDS[esc])
    comps = {
        r: c for r, c in comps_all.items() if c["sheet"].startswith(sheet) and c["fp"]
    }
    # SH2 (shield cover) is not soldered and has no footprint; skipped above.
    bay = Bay(bay_name)
    spec = specf(bay)
    best = None
    for seed in range(seeds):
        placed, fails = pack(board_key, bay, comps, pads, spec, seed)
        if best is None or len(fails) < len(best[1]):
            best = (placed, fails, seed)
        if not fails:
            break
    placed, fails, used_seed = best

    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(1.6))
    # Engineering defaults (no fab chosen): 0.2 mm drill for U5's thermal
    # vias ([21] land pattern), 0.3 mm copper to edge (EDGE_MM).
    ds.m_MinThroughDrill = pcbnew.FromMM(0.2)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.3)
    cu = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)

    names = sorted({n for (r, _p), n in pads.items() if r in comps})
    ni = {}
    for n in names:
        item = pcbnew.NETINFO_ITEM(board, n)
        board.Add(item)
        ni[n] = item

    add_outline(board, bay.outline())
    unmatched = []
    for r, c in sorted(comps.items()):
        if r not in placed:
            continue
        x, y, rot, side = placed[r]
        fp = load_fp(c["fp"])
        fp.SetReference(r)
        if r == "U10":
            # X2SON-4 (DQN0004A [76]): its own pads sit closer than the
            # 0.2 mm default; the TI land pattern governs (judgement call).
            fp.SetLocalClearance(pcbnew.FromMM(0.08))
        board.Add(fp)
        fp.SetPosition(mm(x, y))
        if rot:
            fp.SetOrientationDegrees(rot)
        if side == "B":
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if not num:
                continue
            net = pads.get((r, num))
            if net is None:
                unmatched.append(f"{r}.{num}")
                continue
            pad.SetNet(ni[net])

    for item in spec["rules"]:
        name, rect = item[0], item[1]
        rect_zone(board, rect, cu, rule=True, name=name)
    for name, rect, s in spec.get("footprint_keepouts", []):
        z = rect_zone(board, rect, (pcbnew.B_Cu,), rule=True, name=name)
        z.SetDoNotAllowFootprints(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowCopperPour(False)

    # reference planes: GND on In1 over the whole board; each isolated
    # domain gets its own ground on In1 (rule areas keep the barrier clear)
    pts = bay.outline()
    if "GND" in ni:
        outline_zone(board, pts, (pcbnew.In1_Cu,), ni["GND"], "GND-In1", 0)
    for dom, gnd in (("iso_can", "CAN_ISO_GND"), ("iso_rs485", "RS485_ISO_GND")):
        if dom in spec["domains"] and gnd in ni:
            for r in spec["domains"][dom]:
                z = rect_zone(
                    board, r, (pcbnew.In1_Cu,), net=ni[gnd], name=f"{gnd}-In1"
                )
                z.SetAssignedPriority(5)

    out_dir = build_dir.parent / "pcb"
    stem = f"esc70_{board_key.replace('-', '_').lower()}"
    path = out_dir / f"{stem}.kicad_pcb"
    report = {
        "board": board_key,
        "bay": bay_name,
        "parts": len(comps),
        "placed": len(placed),
        "fails": fails,
        "seed": used_seed,
        "unmatched_pads": unmatched,
        "placement": {r: list(v) for r, v in sorted(placed.items())},
    }
    if write:
        out_dir.mkdir(exist_ok=True)
        # Zones are left unfilled: ZONE_FILLER.Fill segfaults in this
        # standalone pcbnew (KiCad 9.0.2); `kicad-cli pcb drc --refill-zones`
        # and the routing step fill them.
        pcbnew.SaveBoard(str(path), board)
        (out_dir / f"{stem}.placement.json").write_text(
            json.dumps(report, indent=1) + "\n"
        )
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", action="append", choices=sorted(BOARDS))
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    bad = 0
    for key in a.board or sorted(BOARDS):
        rep = build(key, write=not a.check_only)
        print(f"{key}: {rep['placed']}/{rep['parts']} placed")
        for f in rep["fails"]:
            print("   FAIL", f)
        for u in rep["unmatched_pads"]:
            print("   unmatched pad", u)
        bad += len(rep["fails"])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
