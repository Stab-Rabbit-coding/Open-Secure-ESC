#!/usr/bin/env python3
"""Build, route and pour the 6S / 10 A brushed controller board.

Run with the system python3 from anywhere:

    python3 build_layout.py [--passes 120] [--seed 5]

1. Netlist from the committed schematic (kicad-cli).
2. Placement from layout_table.json: x, y, rotation in mm; x runs from the aft
   (wire) edge forward, y across the board.
3. Vias from the large power pads to the two inner planes, then router.cpp for the rest.
   It uses the two outer layers and drops the small plane pads through their own vias.
   (FreeRouting 2.1.0 left 69 links open on this board, 2026-12-28.)
4. Tracks in, outer pours, save.

Track widths are not a current rating (IPC-2152 is not in REFERENCES.md); the power nets
rely on the pours. NOT for fabrication until DRC is clean and the copper is reviewed.
"""

# Authored by Claude (Anthropic) 2026-12-28. AI-generated; not human-authored.

import argparse
import itertools
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import pcbnew
except ImportError:  # driver mode, outside KiCad's Python
    pcbnew = None

HERE = Path(__file__).resolve().parent
KICAD = HERE.parent
REPO = HERE.parents[5]
NAME = "open_secure_esc_6s_10a_brushed_can485_iso"
BOARD_L, BOARD_W = 42.9, 36.5  # host envelope, ../README.md "Host constraints"
OX, OY = 100.0, 80.0
# Copper-free band between the logic and bus sides: the pad edges of U3/U4 (x 32.9 +/- 3.80).
BAND = (29.10, 36.70)
VIA_LIMIT_X = 28.75  # via edge 0.1 mm inside the band's edge
EDGE = 0.5  # min_copper_edge_clearance in the project
VIA_D, VIA_DRILL = 0.5, 0.3
ISOLATED = [
    f"{b}_{n}"
    for b in ("CAN", "RS485")
    for n in ("GNDISO", "ISO_GND", "VISOIN", "VISOOUT")
] + ["CAN_H", "CAN_L", "RS485_A", "RS485_B", "unconnected-(U3-AUXOUT-Pad17)"]
# name: (track, clearance to pads, clearance to other tracks (.kicad_dru), nets)
CLASSES = {
    "Switch": (0.8, 0.2, 0.2, ["U6_SW"]),
    "Power": (0.3, 0.2, 0.2, ["VBAT", "VMOT", "U8_SW"]),
    "Rail": (0.25, 0.2, 0.2, ["GND", "3V3", "5V"]),
    "Motor": (0.3, 0.2, 0.25, ["MOT_OUT1", "MOT_OUT2", "SOL_N"]),
    "Isolated": (0.2, 0.2, 0.2, ISOLATED),
    "Sense": (
        0.18,
        0.2,
        0.3,
        ["ADC_IPROPI", "ADC_VM", "ADC_VBUS", "BRAKE_SENSE", "U5_VREF", "U5_IPROPI"],
    ),
}
HIGH_V = (
    CLASSES["Switch"][3] + CLASSES["Power"][3]
)  # 0.4 mm from each other (.kicad_dru)
# In2 split, mm in the placement frame.  Outside these it is 3V3.
IN2_VBAT = [
    (0.5, 25.2),
    (4.5, 25.2),
    (4.5, 33.7),
    (17.0, 33.7),
    (17.0, 20.0),
    (25.5, 20.0),
    (25.5, 36.0),
    (0.5, 36.0),
]
IN2_VMOT = [
    (0.5, 16.3),
    (4.7, 16.3),
    (4.7, 17.2),
    (16.6, 17.2),
    (16.6, 33.3),
    (4.8, 33.3),
    (4.8, 24.8),
    (0.5, 24.8),
]
# Copper areas on the part face over the high-current links: net, pads whose box they fill.
POURS = [
    ("U6_SW", ("U6.8", "D1.3", "L1.1", "C4.2")),
    ("VMOT", ("L1.2", "C5.1")),
    ("VBAT", ("C1.1", "C2.1", "U6.2")),
    ("U8_SW", ("U8.6", "L2.1", "C8.2")),
    ("5V", ("L2.2", "C9.1", "C10.1")),
]

# Wide copper drawn first, so that nothing is routed through it: net, width, points.
# The motor current enters and leaves U5 on one pin each; copper_rating.py checks these.
WIDE = [
    ("MOT_OUT1", 0.64, [(5.2, 18.7), (4.575, 18.7), (4.575, 21.9)]),
    ("MOT_OUT1", 0.64, [(5.2, 19.2), (4.575, 19.2)]),
    ("MOT_OUT1", 1.3, [(4.2, 21.9), (2.4, 21.9)]),
    ("MOT_OUT2", 0.4, [(5.95, 24.6), (5.95, 25.9)]),
    ("MOT_OUT2", 0.68, [(5.85, 25.9), (4.55, 25.9), (4.55, 24.5), (2.4, 24.5)]),
    ("VMOT", 0.4, [(6.65, 24.6), (6.65, 27.9)]),
    ("GND", 0.36, [(5.32, 24.6), (5.32, 23.1)]),
    ("GND", 0.6, [(5.4, 23.2), (4.5, 23.2)]),
    ("VBAT", 0.5, [(23.6, 23.28), (24.8, 23.28), (24.8, 24.1)]),
    ("VBAT", 0.5, [(24.8, 23.28), (24.8, 22.7)]),
]
# Net, x, y, diameter, drill.  VMOT at U5 pin 11; GND at U5 pin 9, on the exposed pad's copper
# but outside its solder mask opening, so they take no solder; GND at the pack wire (J1 pad 2);
# VBAT at U6 pin 2.
WIDE_VIAS = [("VMOT", x, y, 0.6, 0.4) for y in (26.8, 27.55) for x in (5.2, 5.95, 6.7)]
WIDE_VIAS += [("GND", 5.46, y, 0.6, 0.4) for y in (21.75, 22.5)]
WIDE_VIAS += [("GND", x, 23.2, 0.6, 0.4) for x in (4.5, 5.4, 6.12, 6.84)]
WIDE_VIAS += [("GND", 4.4, y, 0.6, 0.4) for y in (28.7, 29.4, 30.1)]
WIDE_VIAS += [("GND", 0.8, 28.2, 0.6, 0.4)]
WIDE_VIAS += [("VBAT", 24.8, y, 0.6, 0.4) for y in (22.7, 23.4, 24.1)]
VMOT_BOX = [
    (4.9, 26.5),
    (7.05, 26.5),
    (7.05, 28.6),
    (4.9, 28.6),
]  # pour at U5 pin 11, C11, C12


def spacing(a, b):
    """Track and via clearance between two nets (.kicad_dru), with 5 um in hand."""
    if a in HIGH_V and b in HIGH_V:
        return 0.405
    return 0.005 + max(
        next((c[2] for c in CLASSES.values() if n in c[3]), 0.2) for n in (a, b)
    )


def mm(v):
    """Millimeters to board units."""
    return pcbnew.FromMM(float(v))


def pt(x, y):
    """Placement frame to board coordinates."""
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def inside(poly, x, y):
    """Ray-cast point in polygon."""
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def in2_net(x, y):
    """Net of the In2 plane at a point."""
    if inside(IN2_VBAT, x, y):
        return "VBAT"
    return "VMOT" if inside(IN2_VMOT, x, y) else "3V3"


def netlist():
    """Return {ref: (footprint, value, {pin: net})} from the schematic."""
    tmp = Path(tempfile.mkdtemp()) / "board.net"
    subprocess.run(
        [
            "kicad-cli",
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadsexpr",
            "-o",
            str(tmp),
            str(KICAD / f"{NAME}.kicad_sch"),
        ],
        check=True,
        capture_output=True,
    )
    text = tmp.read_text()
    parts = {}
    for m in re.finditer(
        r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*'
        r'\(footprint "([^"]+)"\)',
        text,
    ):
        parts[m[1]] = (m[3], m[2], {})
    for chunk in text.split("(net (code")[1:]:
        name = re.search(r'\(name "([^"]*)"\)', chunk)[1]
        for ref, pin in re.findall(
            r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', chunk
        ):
            parts[ref][2][pin] = name
    return parts


def write_classes(pro):
    """Put this board's net classes in the project file."""
    data = json.loads(pro.read_text())
    ns = data["net_settings"]
    base = next(c for c in ns["classes"] if c["name"] == "Default")
    base.update(track_width=0.2, clearance=0.2, via_diameter=VIA_D, via_drill=VIA_DRILL)
    ns["classes"] = [base]
    ns["netclass_patterns"] = []
    for i, (name, (width, clr, _, nets)) in enumerate(CLASSES.items()):
        ns["classes"].append(
            dict(base, name=name, track_width=width, clearance=clr, priority=i)
        )
        ns["netclass_patterns"] += [{"netclass": name, "pattern": n} for n in nets]
    pro.write_text(json.dumps(data, indent=2) + "\n")


def zone(board, net, layer, poly, prio, clr=0.2, name=""):
    """Add a copper pour, solid to its pads (the board is reflowed)."""
    z = pcbnew.ZONE(board)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for p in poly:
        ch.Append(pt(*p))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    z.SetLayer(layer)
    z.SetNet(board.FindNet(net))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clr))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(name or f"{net}-{board.GetLayerName(layer)}")
    board.Add(z)


def keepout(board, x0, y0, x1, y1, name):
    """No copper of any kind on any layer (pads allowed)."""
    z = pcbnew.ZONE(board)
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ch.Append(pt(*p))
    ch.SetClosed(True)
    z.Outline().AddOutline(ch)
    z.SetLayerSet(pcbnew.LSET.AllCuMask(4))
    z.SetIsRuleArea(True)
    z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetZoneName(name)
    board.Add(z)


def place(board, parts, work):
    """Outline, nets and footprints."""
    corners = [(0, 0), (BOARD_L, 0), (BOARD_L, BOARD_W), (0, BOARD_W)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a))
        s.SetEnd(pt(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.05))
        board.Add(s)
    nets = {}
    for name in sorted({n for p in parts.values() for n in p[2].values()}):
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])
    table = json.loads((work / "table.json").read_text())
    assert set(table) == set(parts), set(table) ^ set(parts)
    for ref, (footprint, value, pins) in sorted(parts.items()):
        lib, name = footprint.split(":")
        folder = (
            REPO / "symbols/footprints/Open_Secure_ESC.pretty"
            if lib == "Open_Secure_ESC"
            else Path("/usr/share/kicad/footprints") / f"{lib}.pretty"
        )
        fp = pcbnew.FootprintLoad(str(folder), name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)
        x, y, rot = table[ref]
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num in pins:
                pad.SetNet(nets[pins[num]])
            elif ref in ("U1", "U2", "U5", "U6") and pad.IsOnLayer(pcbnew.F_Cu):
                pad.SetNet(nets["GND"])  # exposed pads: ground copper at layout


class Fanout:
    """Vias from surface pads to the planes, clear of every other net."""

    def __init__(self, board):
        self.board = board
        self.vias = []
        self.stubs = []
        self.pads = []

        # KiCad's own order changes from run to run, and the route depends on it.
        def key(p):
            at = p.GetPosition()
            return p.GetParentFootprint().GetReference(), p.GetNumber(), at.x, at.y

        for p in sorted(board.GetPads(), key=key):
            if p.IsOnLayer(pcbnew.F_Cu):
                b = p.GetBoundingBox()
                self.pads.append(
                    (
                        p,
                        [
                            pcbnew.ToMM(b.GetLeft()) - OX,
                            pcbnew.ToMM(b.GetTop()) - OY,
                            pcbnew.ToMM(b.GetRight()) - OX,
                            pcbnew.ToMM(b.GetBottom()) - OY,
                        ],
                        p.GetNetname(),
                    )
                )
                if (
                    p.GetParentFootprint().GetReference() == "U9"
                    and p.GetNumber() == "5"
                ):
                    # A square turned 45 degrees: slice it, or its box covers the corner pads.
                    x0, y0, x1, y1 = self.pads.pop()[1]
                    cx, cy, half = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
                    for k in range(8):
                        dy = half * (k + 1) / 8
                        dx = half - half * k / 8
                        self.pads.append(
                            (p, [cx - dx, cy - dy, cx + dx, cy + dy], "GND")
                        )

    @staticmethod
    def gap(box, x, y):
        """Distance from a point to a rectangle."""
        return math.hypot(
            max(box[0] - x, x - box[2], 0), max(box[1] - y, y - box[3], 0)
        )

    @staticmethod
    def seg(px, py, a, b):
        """Distance from a point to a segment."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(
            0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy or 1))
        )
        return math.hypot(a[0] + t * dx - px, a[1] + t * dy - py)

    def clear(self, x, y, r, net):
        """True if a disc of radius r of this net keeps clear of other nets."""
        lim = r + 0.21
        if any(n != net and self.gap(b, x, y) < lim for _, b, n in self.pads):
            return False
        if any(
            n != net and self.seg(x, y, a, b) < r + spacing(net, n) + w / 2
            for a, b, w, n in self.stubs
        ):
            return False
        return not any(
            n != net and math.hypot(vx - x, vy - y) < r + spacing(net, n) + d / 2
            for vx, vy, n, d in self.vias
        )

    def site(self, x, y, net):
        """True if a via may go here."""
        if not (EDGE + 0.3 < y < BOARD_W - EDGE - 0.3 and EDGE + 0.3 < x < VIA_LIMIT_X):
            return False
        if net != "GND" and any(
            in2_net(x + i, y + j) != net for i in (-0.4, 0.4) for j in (-0.4, 0.4)
        ):
            return False
        if any(self.gap(b, x, y) < VIA_D / 2 + 0.05 for _, b, n in self.pads):
            return False  # no via in a pad: it would wick solder
        if any(
            math.hypot(vx - x, vy - y) < (VIA_D + d) / 2 + 0.25
            for vx, vy, n, d in self.vias
        ):
            return False
        return self.clear(x, y, VIA_D / 2, net)

    def add_via(self, x, y, net, size=VIA_D, drill=VIA_DRILL):
        """Add one through via."""
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(pt(x, y))
        v.SetWidth(pcbnew.F_Cu, mm(size))
        v.SetDrill(mm(drill))
        v.SetNet(self.board.FindNet(net))
        self.board.Add(v)
        self.vias.append((x, y, net, size))

    def add_stub(self, a, b, width, net):
        """Add one track on the part face."""
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(pt(*a))
        t.SetEnd(pt(*b))
        t.SetWidth(mm(width))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(self.board.FindNet(net))
        self.board.Add(t)
        self.stubs.append((a, b, width, net))

    def exposed(self, ref, nx, ny, pitch):
        """Thermal vias in an exposed pad."""
        fp = self.board.FindFootprintByReference(ref)
        cx, cy = (
            pcbnew.ToMM(fp.GetPosition().x) - OX,
            pcbnew.ToMM(fp.GetPosition().y) - OY,
        )
        if round(fp.GetOrientationDegrees()) % 180:
            nx, ny = ny, nx
        for i in range(nx):
            for j in range(ny):
                self.add_via(
                    cx + pitch * (i - (nx - 1) / 2),
                    cy + pitch * (j - (ny - 1) / 2),
                    "GND",
                )

    def run(self):
        """Fan out every plane-net pad; returns the pads already on a plane."""
        self.exposed("U1", 3, 3, 1.0)
        self.exposed("U2", 1, 2, 1.0)
        self.exposed("U5", 2, 3, 1.1)
        self.exposed("U6", 2, 3, 1.1)
        for net, width, points in WIDE:
            for a, b in itertools.pairwise(points):
                self.add_stub(a, b, width, net)
        for net, x, y, size, drill in WIDE_VIAS:
            self.add_via(x, y, net, size, drill)
        done = [(r, "") for r in ("U1", "U2", "U5", "U6")] + [("U9", "5")]
        done += [("U5", "11"), ("C11", "1"), ("C12", "2")]  # on VMOT_BOX
        at = {
            p.GetNumber(): ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
            for p, b, _ in self.pads
            if p.GetParentFootprint().GetReference() == "U9" and p.GetNumber()
        }
        self.add_stub(
            at["5"], at["2"], 0.15, "GND"
        )  # LDO thermal pad to its own ground pin
        order = sorted(
            self.pads, key=lambda q: (q[1][2] - q[1][0]) * (q[1][3] - q[1][1])
        )
        for pad, box, net in order:
            if net not in ("GND", "3V3", "VBAT", "VMOT") or not pad.GetNumber():
                continue
            ref = pad.GetParentFootprint().GetReference()
            if ref == "U1" and pad.GetNumber() == "33":
                continue
            w, h = box[2] - box[0], box[3] - box[1]
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if w * h < 2.5:
                continue  # the router finds a via for the small pads
            want, width = (6 if net in HIGH_V else 4), 0.6
            got = 0
            cand = []
            for k in range(-20, 21):
                for d in (0.35, 0.5, 0.7, 0.95, 1.3):
                    ty, tx = k / 20 * h / 2, k / 20 * w / 2
                    cand += [
                        (d + 0.02 * abs(k), box[2] + d, cy + ty, cx, cy + ty),
                        (d + 0.02 * abs(k), box[0] - d, cy + ty, cx, cy + ty),
                        (d + 0.02 * abs(k), cx + tx, box[3] + d, cx + tx, cy),
                        (d + 0.02 * abs(k), cx + tx, box[1] - d, cx + tx, cy),
                    ]
            for _, x, y, sx, sy in sorted(cand):
                if got == want:
                    break
                n = max(2, int(math.hypot(x - sx, y - sy) / 0.1))
                if self.site(x, y, net) and all(
                    self.clear(
                        sx + (x - sx) * i / n, sy + (y - sy) * i / n, width / 2, net
                    )
                    for i in range(n + 1)
                ):
                    self.add_via(x, y, net)
                    self.add_stub((sx, sy), (x, y), width, net)
                    got += 1
            print(f"  {ref}.{pad.GetNumber()} {net}: {got} plane vias")
            if got:
                done.append((ref, pad.GetNumber()))
        return done


def stage_export(work):
    """Placed board with planes and vias, and the DSN."""
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    pcb = work / f"{NAME}.kicad_pcb"
    pro = pcb.with_suffix(".kicad_pro")
    pro.write_text((KICAD / f"{NAME}.kicad_pro").read_text())
    write_classes(pro)
    # The zone filler reads the custom rules from beside the board.
    pcb.with_suffix(".kicad_dru").write_text((KICAD / f"{NAME}.kicad_dru").read_text())
    place(board, netlist_from(work), work)
    pcbnew.SaveBoard(str(pcb), board, True)
    board = pcbnew.LoadBoard(str(pcb))  # picks up the project's net classes
    got = pcbnew.ToMM(board.FindNet("VBAT").GetNetClassSlow().GetTrackWidth())
    assert abs(got - CLASSES["Power"][0]) < 1e-6, "net classes are not in effect"
    logic = [
        (EDGE, EDGE),
        (BAND[0], EDGE),
        (BAND[0], BOARD_W - EDGE),
        (EDGE, BOARD_W - EDGE),
    ]
    zone(board, "GND", pcbnew.In1_Cu, logic, 0)
    zone(board, "3V3", pcbnew.In2_Cu, logic, 0)
    zone(board, "VBAT", pcbnew.In2_Cu, IN2_VBAT, 2)
    zone(board, "VMOT", pcbnew.In2_Cu, IN2_VMOT, 1)
    keepout(board, BAND[0], 0, BAND[1], BOARD_W, "isolation-band")
    e = 0.45
    keepout(board, 0, 0, BOARD_L, e, "edge")
    keepout(board, 0, BOARD_W - e, BOARD_L, BOARD_W, "edge")
    keepout(board, 0, 0, e, BOARD_W, "edge")
    keepout(board, BOARD_L - e, 0, BOARD_L, BOARD_W, "edge")
    fan = Fanout(board)
    write_problem(work, fan, fan.run())
    pcbnew.SaveBoard(str(pcb), board, True)


# Pads joined by track on the part face as well as through the plane: the switching loops and
# the supplies that sit outside their own plane area.
JOIN = [
    ("U8.4", "U8.5", "C37.1", "C7.1"),
    ("U6.2", "C2.1", "C1.1"),
    ("U9.1", "C28.1"),
    ("U3.4", "C31.1"),
    ("U1.4", "C16.1"),
    ("U2.10", "C18.1"),
]
PLANE = {"GND": 9, "3V3": 1, "VBAT": 2, "VMOT": 3}


def write_problem(work, fan, done):
    """Text input for router.cpp, in the placement frame."""
    classes = {n: (w, c, t) for w, c, t, nets in CLASSES.values() for n in nets}
    count = {}
    for _, _, n in fan.pads:
        count[n] = count.get(n, 0) + 1
    names = sorted(n for n in count if n and not n.startswith("unconnected"))
    index = {n: i for i, n in enumerate(names)}
    out = [
        f"{BOARD_L} {BOARD_W} {EDGE} {BAND[0]} {VIA_LIMIT_X} {BAND[1]} {VIA_D / 2}",
        str(len(names)),
    ]
    for n in names:
        w, c, t = classes.get(n, (0.2, 0.2, 0.2))
        out.append(
            f"{n} {w} {c + 0.005} {t + 0.005} {PLANE.get(n, -1)} {int(n in ISOLATED)} "
            f"{int(n in HIGH_V)}"
        )
    out.append(str(len(fan.pads)))
    where = {}
    for i, (pad, box, n) in enumerate(fan.pads):
        out.append(f"{index.get(n, -1)} " + " ".join(f"{v:.4f}" for v in box))
        where.setdefault(
            f"{pad.GetParentFootprint().GetReference()}.{pad.GetNumber()}", i
        )
    fixed = [(n, -1, x, y, x, y, d / 2) for x, y, n, d in fan.vias]
    fixed += [(n, 0, *a, *b, w / 2) for a, b, w, n in fan.stubs]
    out.append(str(len(fixed)))
    out += [
        " ".join([str(index[f[0]]), str(f[1])] + [f"{v:.4f}" for v in f[2:]])
        for f in fixed
    ]
    codes = {"3V3": "1", "VBAT": "2", "VMOT": "3"}
    for j in range(round(BOARD_W / 0.1) + 1):
        row = ""
        for i in range(round(BOARD_L / 0.1) + 1):
            x, y = i / 10, j / 10
            near = {in2_net(x + a, y + b) for a in (-0.4, 0.4) for b in (-0.4, 0.4)}
            row += codes[near.pop()] if len(near) == 1 else "0"
        out.append(row)
    areas = []
    for fp in fan.board.GetFootprints():
        for z in fp.Zones():
            if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
                b = z.GetBoundingBox()
                areas.append(
                    [
                        pcbnew.ToMM(b.GetLeft()) - OX,
                        pcbnew.ToMM(b.GetTop()) - OY,
                        pcbnew.ToMM(b.GetRight()) - OX,
                        pcbnew.ToMM(b.GetBottom()) - OY,
                    ]
                )
    out.append(str(len(areas)))
    out += [" ".join(f"{v:.4f}" for v in a) for a in areas]
    conns = [(fan.pads[where[g[0]]][2], 0, [where[p] for p in g]) for g in JOIN]
    groups = {}
    for i, (pad, _, n) in enumerate(fan.pads):
        if n not in index:
            continue
        ref = pad.GetParentFootprint().GetReference()
        if n in PLANE:
            on_plane = (ref, pad.GetNumber()) in done or (
                ref == "U1" and pad.GetNumber() == "33"
            )
            if not on_plane:
                conns.append((n, 1, [i]))
        elif ref != "L2" and not n.startswith(
            "MOT_OUT"
        ):  # no tracks under L2 (footprint rule area): its pours join it
            groups.setdefault(n, []).append(i)
    conns += [(n, 0, p) for n, p in groups.items() if len(p) > 1]
    out.append(str(len(conns)))
    out += [f"{index[n]} {t} {len(p)} " + " ".join(map(str, p)) for n, t, p in conns]
    (work / "problem.txt").write_text("\n".join(out) + "\n")


def netlist_from(work):
    """The netlist saved by the driver (kicad-cli is outside KiCad's chroot)."""
    return {
        k: (a, b, c)
        for k, (a, b, c) in json.loads((work / "net.json").read_text()).items()
    }


def stage_import(work, out):
    """Tracks back in, outer pours, save."""
    board = pcbnew.LoadBoard(str(work / f"{NAME}.kicad_pcb"))
    for line in (work / "routes.txt").read_text().splitlines():
        kind, net, *v = line.split()
        v = [float(q) for q in v]
        if kind == "V":
            item = pcbnew.PCB_VIA(board)
            item.SetPosition(pt(*v))
            item.SetWidth(pcbnew.F_Cu, mm(VIA_D))
            item.SetDrill(mm(VIA_DRILL))
        else:
            item = pcbnew.PCB_TRACK(board)
            item.SetLayer(pcbnew.B_Cu if v[0] else pcbnew.F_Cu)
            item.SetWidth(mm(v[1]))
            item.SetStart(pt(v[2], v[3]))
            item.SetEnd(pt(v[4], v[5]))
        item.SetNet(board.FindNet(net))
        board.Add(item)
    pours(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    tracks = list(board.GetTracks())
    print(
        "  tracks",
        sum(t.GetClass() == "PCB_TRACK" for t in tracks),
        "vias",
        sum(t.GetClass() == "PCB_VIA" for t in tracks),
        "unconnected",
        board.GetConnectivity().GetUnconnectedCount(False),
    )
    pcbnew.SaveBoard(str(out), board, True)


def pours(board):
    """Outer-layer copper: power shapes first, ground everywhere else."""
    boxes = {}
    for p in board.GetPads():
        if p.IsOnLayer(pcbnew.F_Cu) and p.GetNumber():
            b = p.GetBoundingBox()
            key = f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"
            boxes.setdefault(
                key,
                [
                    pcbnew.ToMM(b.GetLeft()) - OX,
                    pcbnew.ToMM(b.GetTop()) - OY,
                    pcbnew.ToMM(b.GetRight()) - OX,
                    pcbnew.ToMM(b.GetBottom()) - OY,
                ],
            )
    zone(board, "VMOT", pcbnew.F_Cu, VMOT_BOX, 30)
    for i, (net, group) in enumerate(POURS):
        q = [boxes[k] for k in group]
        x0, y0 = (
            max(EDGE, min(b[0] for b in q) - 0.2),
            max(EDGE, min(b[1] for b in q) - 0.2),
        )
        x1, y1 = (
            max(b[2] for b in q) + 0.2,
            min(BOARD_W - EDGE, max(b[3] for b in q) + 0.2),
        )
        zone(
            board,
            net,
            pcbnew.F_Cu,
            [(x0, y0), (x1, y0), (x1, y1), (x0, y1)],
            10 + i,
            name=f"{net}-pour-{i}",
        )
    logic = [
        (EDGE, EDGE),
        (BAND[0], EDGE),
        (BAND[0], BOARD_W - EDGE),
        (EDGE, BOARD_W - EDGE),
    ]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone(board, "GND", layer, logic, 0)


def main():
    """Drive the stages."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--passes", type=int, default=120)
    ap.add_argument("--seed", type=int, default=5, help="net order of the router")
    ap.add_argument("--work", type=Path, help="scratch folder (default: a new one)")
    ap.add_argument("--out", type=Path, default=KICAD / f"{NAME}.kicad_pcb")
    ap.add_argument("--table", type=Path, default=HERE / "layout_table.json")
    ap.add_argument("--stage", choices=("export", "import"))
    a = ap.parse_args()
    a.work = a.work or Path(tempfile.mkdtemp(prefix="tilt-layout-"))
    if a.stage == "export":
        return stage_export(a.work)
    if a.stage == "import":
        return stage_import(a.work, a.out)
    a.work.mkdir(parents=True, exist_ok=True)
    if a.out.parent == KICAD:
        write_classes(KICAD / f"{NAME}.kicad_pro")
    (a.work / "net.json").write_text(json.dumps(netlist()))
    (a.work / "table.json").write_text(a.table.read_text())
    me = [str(Path(__file__).resolve()), "--work", str(a.work), "--out", str(a.out)]
    subprocess.run(["kicad-python3", *me, "--stage", "export"], check=True)
    exe = a.work / "router"
    subprocess.run(["g++", "-O3", "-o", str(exe), str(HERE / "router.cpp")], check=True)
    done = subprocess.run(
        [
            str(exe),
            str(a.work / "problem.txt"),
            str(a.work / "routes.txt"),
            str(a.passes),
            str(a.seed),
        ],
        check=False,
    )
    subprocess.run(["kicad-python3", *me, "--stage", "import"], check=True)
    return done.returncode  # 1: saved, but the router left a conflict or an open link


if __name__ == "__main__":
    sys.exit(main())
