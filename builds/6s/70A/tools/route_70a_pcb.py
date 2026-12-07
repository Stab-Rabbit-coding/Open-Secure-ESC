#!/usr/bin/env python3
"""Route a placed 70 A board with FreeRouting, then pour and report.

Governed by AGENTS.md. Plan U13/U14, 2026-12-07. Run under KiCad 9's Python:

    python3 builds/6s/70A/tools/route_70a_pcb.py <board>.kicad_pcb

Run it with the system python3: it drives the job, runs FreeRouting (Java is
not inside KiCad's chroot) and calls `kicad-python3` on itself for the
pcbnew export and import stages.

Adapted from the frozen 50 A tool (builds/6s/50A/CAN_485_faraday/kicad/tools/
autoroute.py), whose lessons it keeps:

- **Net classes live in the .kicad_pro.** Written here before export, so
  the router sees the class widths.
- **Inner layers are planes, not routing space.** In1 is GND (plus each
  isolated domain's own ground); In2 is VM on a power board and 3V3 on a
  logic board. They are marked `(type power)` in the DSN, so the router
  cannot cut slots in them.
- **Pour-only rule areas are not keepouts.** KiCad exports every rule area
  as a Specctra keepout. Only the ones that forbid tracks (the isolation
  barrier and domain gap) are kept; the others (e.g. the ESC B logic key-rib
  footprint keepout) are stripped.
- **The board is only overwritten with a routed result.** The cleared board
  goes to a scratch file; a router that fails leaves the board as it was.

WHAT IT DOES NOT DO
-------------------
It does not size any conductor. Power-net tracks are 1.0 mm and are a
supplement to the planes and pours, not the conductor (19.4.b, 19.4.i).
Power routing by script (plan U13) is still open for the phase and DC runs;
the boards are NOT for fabrication.
"""
# Authored by Claude (Anthropic) 2026-12-07. AI-generated; not human-authored.

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import pcbnew
except ImportError:  # driver mode, outside KiCad's Python
    pcbnew = None

JAR_CANDIDATES = sorted(
    Path("/root/.claude/skills").glob("**/autoroute/freerouting.jar")
)
DSN_NUM = r"-?\d+(?:\.\d+)?"

# (track width, clearance, via diameter, via drill) mm; JUDGEMENT CALL,
# not conductor sizes (no IPC-2152 in REFERENCES.md; 19.4.b).
CLASSES = {
    "Power": ((1.0, 0.2, 0.8, 0.4), ("VM", "PH_A", "PH_B", "PH_C")),
    # Plane nets reach In1/In2 through short stubs and vias; 0.25 mm necks
    # into 0.5 mm-pitch QFN pads (50 A lesson, relax_plane_class).
    "Plane": ((0.25, 0.2, 0.6, 0.3), ("GND", "3V3", "5V", "DRV_VCP", "DRV_VGLS")),
    "Sense": ((0.3, 0.2, 0.6, 0.3), ("ISENSE_A_HI", "ISENSE_B_HI", "ISENSE_C_HI")),
    "Isolated": (
        (0.3, 0.2, 0.6, 0.3),
        (
            "CAN_ISO_GND",
            "CAN_GNDISO",
            "CAN_VISOIN",
            "CAN_VISOOUT",
            "RS485_ISO_GND",
            "RS485_GNDISO",
            "RS485_VISOIN",
            "RS485_VISOOUT",
            "CAN_H",
            "CAN_L",
            "RS485_A",
            "RS485_B",
        ),
    ),
}


def write_netclasses(pro: Path, board_nets: set[str]) -> None:
    data = json.loads(pro.read_text())
    ns = data.setdefault("net_settings", {})
    classes = ns.setdefault("classes", [])
    default = next(c for c in classes if c.get("name") == "Default")
    keep = [default]
    for prio, (name, ((w, clr, vd, vdr), _nets)) in enumerate(CLASSES.items()):
        c = dict(default)
        c.update(
            name=name,
            track_width=w,
            clearance=clr,
            via_diameter=vd,
            via_drill=vdr,
            priority=prio,
        )
        keep.append(c)
    ns["classes"] = keep
    ns["netclass_patterns"] = [
        {"pattern": net, "netclass": name}
        for name, (_, nets) in CLASSES.items()
        for net in nets
        if net in board_nets
    ]
    pro.write_text(json.dumps(data, indent=2) + "\n")


def add_plane(board, layer, net_name, priority=0):
    """A zone over the whole board outline on one inner layer."""
    net = board.FindNet(net_name)
    if net is None:
        return None
    outline = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(outline):
        raise SystemExit("board outline is not closed")
    z = pcbnew.ZONE(board)
    z.Outline().AddOutline(outline.Outline(0))
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(priority)
    # 0.3 mm plane clearance, 0.25 mm minimum fill width: JUDGEMENT CALL
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetZoneName(f"{net_name}-{board.GetLayerName(layer)}")
    board.Add(z)
    return z


def ensure_in2_plane(board) -> str:
    """The In2 plane over the whole board, kept out of the isolated domains.

    The builder's isolated-ground zones on In1 mark each domain. An In2
    pour-only rule area is laid over each one, so the plane never fills under
    a field side, whatever the island-removal setting (code review,
    2026-12-07).
    """
    zones = list(board.Zones())
    names = {z.GetZoneName() for z in zones}
    domains = [
        z.GetBoundingBox()
        for z in zones
        if not z.GetIsRuleArea() and z.GetNetname() in ("CAN_ISO_GND", "RS485_ISO_GND")
    ]
    net = "VM" if board.FindNet("VM") is not None else "3V3"
    if not any(n.endswith("-In2.Cu") or n == f"{net}-In2" for n in names):
        add_plane(board, pcbnew.In2_Cu, net)
    if "iso-domain-In2" not in names:
        for bb in domains:
            z = pcbnew.ZONE(board)
            ch = pcbnew.SHAPE_LINE_CHAIN()
            for px, py in (
                (bb.GetLeft(), bb.GetTop()),
                (bb.GetRight(), bb.GetTop()),
                (bb.GetRight(), bb.GetBottom()),
                (bb.GetLeft(), bb.GetBottom()),
            ):
                ch.Append(pcbnew.VECTOR2I(px, py))
            ch.SetClosed(True)
            z.Outline().AddOutline(ch)
            z.SetLayer(pcbnew.In2_Cu)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowTracks(False)
            z.SetDoNotAllowVias(False)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
            z.SetZoneName("iso-domain-In2")
            board.Add(z)
    return net


EDGE_KEEP_MM = 0.35  # >= the board's 0.3 mm copper-to-edge rule


def add_edge_keepout(board) -> int:
    """Thin no-route strips on every Edge.Cuts segment.

    FreeRouting routes right up to the DSN boundary and never sees KiCad's
    copper-to-edge rule (the 50 A board's open 12.5.az). Each strip is
    centred on the edge, so EDGE_KEEP_MM of it lies inside the board. Pours
    stay allowed, so the zones still fill to their own edge clearance.
    """
    n = 0
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        a, b = d.GetStart(), d.GetEnd()
        h = pcbnew.FromMM(EDGE_KEEP_MM)
        x0, x1 = sorted((a.x, b.x))
        y0, y1 = sorted((a.y, b.y))
        z = pcbnew.ZONE(board)
        ch = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in (
            (x0 - h, y0 - h),
            (x1 + h, y0 - h),
            (x1 + h, y1 + h),
            (x0 - h, y1 + h),
        ):
            ch.Append(pcbnew.VECTOR2I(int(px), int(py)))
        ch.SetClosed(True)
        z.Outline().AddOutline(ch)
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        z.SetIsRuleArea(True)
        z.SetDoNotAllowCopperPour(False)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetZoneName("edge-keepout")
        board.Add(z)
        n += 1
    return n


PLANE_NETS_IN1 = ("GND", "CAN_ISO_GND", "RS485_ISO_GND")
# Fan-out via and stub (JUDGEMENT CALL, no fab chosen): the board's 0.6/0.3 mm
# default via, a 0.25 mm stub (the Plane class) and the 0.2 mm default
# clearance.
VIA_D, VIA_DRILL, STUB_W, CLR = 0.6, 0.3, 0.25, 0.2
# Via in pad only on an IC's exposed (thermal) pad: a U* footprint pad of at
# least this area. Never on passives, shunts or wire/harness pads, where an
# open via wicks solder (sprint-close code review, 2026-12-07). JUDGEMENT CALL.
EP_MIN_MM2 = 2.0
# Harness and wire pads take no fan-out stub or via (J6/J7 have no vias under
# them; J4/J5 carry wire).
NO_FANOUT_PREFIX = ("J",)
# Ring distances (mm beyond the pad's half-extent) tried for a fan-out site;
# a search grid, JUDGEMENT CALL.
FANOUT_RINGS_MM = (0.5, 0.8, 1.1, 1.5, 2.0, 2.6)


def fanout(board, in2_net: str) -> tuple[int, int]:
    """Give every pad on a plane net a stub and a via to its plane.

    FreeRouting 1.9 treats a plane net as connected by its plane, but never
    drops the via that reaches it, so SMD pads stay unconnected. Candidate
    sites ring each pad; a site is used only if the via keeps CLR from every
    other-net pad and from earlier fan-out vias, and EDGE_KEEP_MM + CLR from
    the edge, and the stub keeps CLR from other-net pads, the edge and no-via
    rule areas. Stubs are not checked against other stubs: KiCad DRC catches
    that case after routing.
    Returns (placed, failed).
    """
    nets = set(PLANE_NETS_IN1) | {in2_net}
    iu = pcbnew.FromMM
    edges = [
        (d.GetStart(), d.GetEnd())
        for d in board.GetDrawings()
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT
    ]
    keep_rules = []
    for z in board.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowVias():
            keep_rules.append(z.GetBoundingBox())
    pads = list(board.GetPads())
    obstacles = [(p.GetBoundingBox(), p.GetNetname()) for p in pads]
    placed_vias = []
    placed_stubs = []  # (start, end, net)

    def seg_dist(px, py, a, b):
        ax, ay, bx, by = a.x, a.y, b.x, b.y
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
        return ((ax + t * dx - px) ** 2 + (ay + t * dy - py) ** 2) ** 0.5

    def path_ok(c, x, y, net):
        """The stub from the pad centre to (x, y) keeps CLR from other nets."""
        rad = iu(STUB_W / 2 + CLR)
        for k in range(1, 21):
            px = c.x + (x - c.x) * k / 20
            py = c.y + (y - c.y) * k / 20
            if min(seg_dist(px, py, ea, eb) for ea, eb in edges) < iu(
                STUB_W / 2 + EDGE_KEEP_MM + CLR
            ):
                return False
            for kb in keep_rules:
                if (
                    kb.GetLeft() - rad < px < kb.GetRight() + rad
                    and kb.GetTop() - rad < py < kb.GetBottom() + rad
                ):
                    return False
            for bb, n in obstacles:
                if n == net:
                    continue
                if (
                    bb.GetLeft() - rad < px < bb.GetRight() + rad
                    and bb.GetTop() - rad < py < bb.GetBottom() + rad
                ):
                    return False
            for vx, vy, n in placed_vias:
                if n != net and ((vx - px) ** 2 + (vy - py) ** 2) ** 0.5 < iu(
                    STUB_W / 2 + VIA_D / 2 + CLR
                ):
                    return False
            for a, b, n in placed_stubs:
                if n != net and seg_dist(px, py, a, b) < iu(STUB_W + CLR):
                    return False
        return True

    def site_ok(x, y, net):
        rad = iu(VIA_D / 2 + CLR)
        if min(seg_dist(x, y, a, b) for a, b in edges) < iu(
            VIA_D / 2 + EDGE_KEEP_MM + CLR
        ):
            return False
        for bb in keep_rules:
            if (
                bb.GetLeft() - rad < x < bb.GetRight() + rad
                and bb.GetTop() - rad < y < bb.GetBottom() + rad
            ):
                return False
        for bb, n in obstacles:
            if n == net:
                continue
            if (
                bb.GetLeft() - rad < x < bb.GetRight() + rad
                and bb.GetTop() - rad < y < bb.GetBottom() + rad
            ):
                return False
        for a, b, n in placed_stubs:
            if n != net and seg_dist(x, y, a, b) < iu(VIA_D / 2 + STUB_W / 2 + CLR):
                return False
        for vx, vy, n in placed_vias:
            if ((vx - x) ** 2 + (vy - y) ** 2) ** 0.5 < iu(VIA_D + CLR) and n != net:
                return False
            if ((vx - x) ** 2 + (vy - y) ** 2) ** 0.5 < iu(VIA_D + 0.1):
                return False
        return True

    ok = fail = 0
    for pad in pads:
        net = pad.GetNetname()
        if net not in nets or pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            continue
        ref = pad.GetParentFootprint().GetReference()
        if ref.startswith(NO_FANOUT_PREFIX):
            continue
        c = pad.GetPosition()
        bb = pad.GetBoundingBox()
        reach = max(bb.GetWidth(), bb.GetHeight()) / 2
        site = None
        # only an IC's exposed pad takes the via inside (see EP_MIN_MM2)
        area_mm2 = pcbnew.ToMM(bb.GetWidth()) * pcbnew.ToMM(bb.GetHeight())
        if ref.startswith("U") and area_mm2 >= EP_MIN_MM2 and site_ok(c.x, c.y, net):
            site = (c.x, c.y)
        for dist_mm in FANOUT_RINGS_MM:
            if site:
                break
            d = reach + iu(dist_mm) if dist_mm else 0
            if not d:
                continue
            for k in range(16):
                import math

                ang = 2 * math.pi * k / 16
                x, y = int(c.x + d * math.cos(ang)), int(c.y + d * math.sin(ang))
                if site_ok(x, y, net) and path_ok(c, x, y, net):
                    site = (x, y)
                    break
            if site:
                break
        if site is None:
            fail += 1
            continue
        layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        nobj = board.FindNet(net)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(*site))
        v.SetWidth(pcbnew.F_Cu, iu(VIA_D))
        v.SetDrill(iu(VIA_DRILL))
        v.SetNet(nobj)
        board.Add(v)
        if site != (c.x, c.y):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(c)
            t.SetEnd(pcbnew.VECTOR2I(*site))
            t.SetWidth(iu(STUB_W))
            t.SetLayer(layer)
            t.SetNet(nobj)
            board.Add(t)
            placed_stubs.append((c, pcbnew.VECTOR2I(*site), net))
        placed_vias.append((site[0], site[1], net))
        ok += 1
    return ok, fail


def strip_pour_keepouts(dsn: Path, board) -> int:
    """Drop DSN keepouts whose rule area allows tracks and vias (see docstring)."""
    mm = pcbnew.pcbIUScale.IU_PER_MM
    routable = []
    for z in board.Zones():
        if z.GetIsRuleArea() and not (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
            bb = z.GetBoundingBox()
            routable.append(
                (
                    bb.GetLeft() / mm,
                    bb.GetRight() / mm,
                    bb.GetTop() / mm,
                    bb.GetBottom() / mm,
                )
            )
    if not routable:
        return 0
    text = dsn.read_text()
    out, removed, i = [], 0, 0
    while True:
        k = text.find("(keepout ", i)
        if k < 0:
            out.append(text[i:])
            break
        depth, j = 0, k
        while j < len(text):
            depth += {"(": 1, ")": -1}.get(text[j], 0)
            if depth == 0:
                break
            j += 1
        blk = text[k : j + 1]
        # (keepout "<name>" (polygon <layer> <aperture> x y x y ...)): take the
        # numbers after the aperture; a layer name such as In1.Cu holds a digit.
        m = re.search(r"\(polygon\s+\S+\s+" + DSN_NUM + r"\s+([^)]*)\)", blk)
        nums = [float(v) / 1000.0 for v in re.findall(DSN_NUM, m.group(1))] if m else []
        xs, ys = nums[0::2], [-v for v in nums[1::2]]
        hit = xs and any(
            abs(min(xs) - left) < 0.1
            and abs(max(xs) - right) < 0.1
            and abs(min(ys) - top) < 0.1
            and abs(max(ys) - bot) < 0.1
            for left, right, top, bot in routable
        )
        out.append(text[i:k])
        if hit:
            removed += 1
        else:
            out.append(blk)
        i = j + 1
    dsn.write_text("".join(out))
    return removed


def planes_non_routable(dsn: Path) -> int:
    text = dsn.read_text()
    n = 0
    for layer in ("In1.Cu", "In2.Cu"):
        a = f"(layer {layer}\n      (type signal)"
        if a in text:
            text = text.replace(a, f"(layer {layer}\n      (type power)")
            n += 1
    dsn.write_text(text)
    return n


def unrouted(board) -> int:
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(False)


def stage_export(pcb: Path, work: Path) -> None:
    pro = pcb.with_suffix(".kicad_pro")
    nets = set(re.findall(r'\(net \d+ "([^"]*)"\)', pcb.read_text()))
    write_netclasses(pro, nets)
    board = pcbnew.LoadBoard(str(pcb))
    # Every container read happens BEFORE any removal: after Remove() the
    # accessors can return a bare SwigPyObject (pcbnew 9.0.2; see
    # docs/solutions/architecture-patterns/pcbnew-bulk-removal-segfault.md).
    plane = ensure_in2_plane(board)
    if not any(z.GetZoneName() == "edge-keepout" for z in board.Zones()):
        add_edge_keepout(board)
    old = list(board.GetTracks())
    fo, ff = fanout(board, plane)  # reads containers, so it runs before removal
    for t in old:
        board.Remove(t)
        t.thisown = False  # no destructor is wrapped; avoid the exit-time SIGSEGV
    print(f"  fan-out: {fo} plane vias placed, {ff} pads without a site")
    # Planes must be filled before export, or the DSN carries no plane copper
    # and the router cannot reach GND/3V3/VM pads through them.
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    before = unrouted(board)
    shutil.copy2(pro, work / "cleared.kicad_pro")
    board.Save(str(work / "cleared.kicad_pcb"))
    dsn = work / "b.dsn"
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit("ExportSpecctraDSN failed")
    cut = strip_pour_keepouts(dsn, board)
    planes = planes_non_routable(dsn)
    print(f"{pcb.name}: In2 plane {plane}; unrouted before: {before}")
    print(
        f"  DSN: {planes} plane layers non-routable, {cut} pour-only keepouts stripped"
    )


def stage_import(pcb: Path, work: Path) -> None:
    routed = pcbnew.LoadBoard(str(work / "cleared.kicad_pcb"))
    if not pcbnew.ImportSpecctraSES(routed, str(work / "b.ses")):
        raise SystemExit("ImportSpecctraSES failed; board untouched")
    segs = sum(1 for t in routed.GetTracks() if t.GetClass() == "PCB_TRACK")
    vias = sum(1 for t in routed.GetTracks() if t.GetClass() == "PCB_VIA")
    pcbnew.ZONE_FILLER(routed).Fill(routed.Zones())
    after = unrouted(routed)
    routed.Save(str(pcb))
    print(f"  routed: {segs} segments, {vias} vias; unrouted after: {after}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pcb", type=Path)
    ap.add_argument("--passes", type=int, default=40)
    ap.add_argument("--timeout", type=int, default=1500)
    ap.add_argument("--stage", choices=("export", "import"), help=argparse.SUPPRESS)
    ap.add_argument("--work", type=Path, help=argparse.SUPPRESS)
    a = ap.parse_args()
    pcb = a.pcb.resolve()
    if a.stage:
        if pcbnew is None:
            raise SystemExit("--stage needs kicad-python3")
        (stage_export if a.stage == "export" else stage_import)(pcb, a.work)
        return 0
    if not JAR_CANDIDATES:
        raise SystemExit("freerouting.jar not found")
    me = str(Path(__file__).resolve())
    with tempfile.TemporaryDirectory(dir=pcb.parent, prefix=".route-") as td:
        work = Path(td)
        subprocess.run(
            ["kicad-python3", me, str(pcb), "--stage", "export", "--work", str(work)],
            check=True,
        )
        # FreeRouting 1.9 opens a GUI frame even in batch mode; xvfb-run
        # gives it a virtual display.
        cmd = [
            "xvfb-run",
            "-a",
            "java",
            "-jar",
            str(JAR_CANDIDATES[0]),
            "-de",
            str(work / "b.dsn"),
            "-do",
            str(work / "b.ses"),
            "-mp",
            str(a.passes),
        ]
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=a.timeout, check=False
            )
        except subprocess.TimeoutExpired:
            raise SystemExit(
                f"router exceeded {a.timeout} s; board untouched"
            ) from None
        if not (work / "b.ses").is_file():
            print((proc.stdout + proc.stderr)[-1500:], file=sys.stderr)
            raise SystemExit("router produced no .ses; board untouched")
        subprocess.run(
            ["kicad-python3", me, str(pcb), "--stage", "import", "--work", str(work)],
            check=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
