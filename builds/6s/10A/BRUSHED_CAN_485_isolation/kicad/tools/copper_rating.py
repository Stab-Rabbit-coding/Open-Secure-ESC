#!/usr/bin/env python3
"""Rate the high-current copper of the 6S / 10 A brushed controller board.

    python3 copper_rating.py [board.kicad_pcb] [--outer-oz 1] [--inner-oz 1]

For each high-current net: read the real copper (pours, tracks, pads, vias) from the
board, push the net's current in at its source pads and out at its load pads, and
solve Ohm's law on a 0.1 mm grid of all four layers.  Then spread the heat that all of
these nets make through the board's own copper and give it off to still air.

Limits used here:
* vias: TI SLVA959B Table 3-1 (p. 12, 1 oz, 18 F (10 C) rise, which TI states is per
  IPC-2152).  0.3 mm (11.8 mil) drills use the 10 mil row, 0.81 A; 0.4 mm (15.7 mil)
  drills take 1.08 A, between the 12 and 16 mil rows.  TI says "via diameter"; it is
  read here as the drill.
* copper: no spot more than 18 F (10 C) over the board's mean from the copper loss alone,
  ENGINEERING JUDGMENT.
The temperature is a calculation, not an IPC-2152 [46] result: that standard is unread.
It leaves out the heat of the chips and inductors, which is larger (see README.md).
"""

# Authored by Claude (Anthropic) 2026-12-28. AI-generated; not human-authored.

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "open_secure_esc_6s_10a_brushed_can485_iso"
OX, OY = 100.0, 80.0
L, W, G = 42.9, 36.5, 0.1  # board and grid, mm
LAYERS = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
RHO = 1.68e-8 * (
    1 + 0.00393 * (85 - 20)
)  # ohm m at 85 C (docs/tools/conductor_sizing.py)
OZ = 34.8e-6  # m
PLATING = 20e-6  # m, via wall, ASSUMED
H_AIR = 5.0  # W/m2K each face, ASSUMED: low end for still air, no radiation credit
K_FR4, T_BOARD = 0.3, 1.6e-3  # W/mK ASSUMED, m
VIA_A = {0.3: 0.81, 0.4: 1.08}  # by drill, mm (see the top)
RISE_C = 10.0
# Currents, A.  Motor: ITRIP 3.29 (README BOM R20).  Solenoid 0.5 (host table).
I_MOT, I_SOL = 3.29, 0.5
I_VMOT = I_MOT + I_SOL
I_IN = 3.0  # branch fuse rating
# net: {pad: current in (+) or out (-)}
CASES = {
    "VBAT": {"J1.1": I_IN, "U6.2": -(I_IN - 0.25), "U8.4": -0.125, "U8.5": -0.125},
    "U6_SW": {"U6.8": I_VMOT, "L1.1": -I_VMOT},
    "VMOT": {"L1.2": I_VMOT, "U5.11": -I_MOT, "J3.1": -I_SOL},
    "MOT_OUT1": {"U5.8": I_MOT, "J2.1": -I_MOT},
    "MOT_OUT2": {"U5.10": I_MOT, "J2.2": -I_MOT},
    "SOL_N": {"J3.2": I_SOL, "U7.15": -I_SOL / 2, "U7.16": -I_SOL / 2},
    "5V": {"L2.2": 0.49, "U3.3": -0.26, "U9.4": -0.23},
    "U8_SW": {"U8.6": 0.49, "L2.1": -0.49},
    # Low pack: the most current back to the pack.
    "GND": {
        "U5.9": I_MOT,
        "U7.8": I_SOL,
        "J1.2": -I_IN,
        "D1.1": -(I_VMOT - I_IN) / 2,
        "D1.2": -(I_VMOT - I_IN) / 2,
    },
}


def export(board_file, out):
    """Copper polygons per net and layer, pads and vias (KiCad's Python)."""
    import pcbnew

    board = pcbnew.LoadBoard(str(board_file))
    mm = pcbnew.ToMM
    ids = {n: board.GetLayerID(n) for n in LAYERS}
    data = {"copper": {}, "pads": {}, "vias": {}}

    def rings(poly):
        for i in range(poly.OutlineCount()):
            yield (
                [[mm(p.x) - OX, mm(p.y) - OY] for p in poly.Outline(i).CPoints()],
                [
                    [[mm(p.x) - OX, mm(p.y) - OY] for p in poly.Hole(i, k).CPoints()]
                    for k in range(poly.HoleCount(i))
                ],
            )

    def add(net, layer, item):
        poly = (
            item if isinstance(item, pcbnew.SHAPE_POLY_SET) else pcbnew.SHAPE_POLY_SET()
        )
        if poly is not item:
            item.TransformShapeToPolygon(
                poly, ids[layer], 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE
            )
        data["copper"].setdefault(net, {}).setdefault(layer, []).extend(rings(poly))

    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            at = t.GetPosition()
            data["vias"].setdefault(t.GetNetname(), []).append(
                [mm(at.x) - OX, mm(at.y) - OY, mm(t.GetDrill())]
            )
        for n in LAYERS:
            if t.IsOnLayer(ids[n]):
                add(t.GetNetname(), n, t)
    for p in board.GetPads():
        if p.IsOnLayer(ids["F.Cu"]) and p.GetNumber():
            add(p.GetNetname(), "F.Cu", p)
            poly = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(
                poly, ids["F.Cu"], 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE
            )
            ref = p.GetParentFootprint().GetReference()
            data["pads"].setdefault(f"{ref}.{p.GetNumber()}", []).extend(rings(poly))
    for z in board.Zones():
        if not z.GetIsRuleArea():
            for n in LAYERS:
                if z.IsOnLayer(ids[n]):
                    add(z.GetNetname(), n, z.GetFilledPolysList(ids[n]))
    Path(out).write_text(json.dumps(data))


def solve(data, oz):
    """Return per-net results and the heat map, W per cell."""
    import numpy as np
    import shapely
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve

    nx, ny = round(L / G), round(W / G)
    xs, ys = np.meshgrid((np.arange(nx) + 0.5) * G, (np.arange(ny) + 0.5) * G)

    def raster(polys):
        shape = shapely.union_all([shapely.Polygon(o, h).buffer(0) for o, h in polys])
        return shapely.contains_xy(shape, xs, ys)

    def lattice(mask, sheet):
        """Neighbor links (a, b, conductance) between copper cells."""
        idx = np.arange(mask.size).reshape(mask.shape)
        out = []
        for a, b, m in (
            (idx[:, :-1], idx[:, 1:], mask[:, :-1] & mask[:, 1:]),
            (idx[:-1], idx[1:], mask[:-1] & mask[1:]),
        ):
            out.append((a[m], b[m], np.full(m.sum(), 1 / sheet)))
        return out

    heat = np.zeros((ny, nx))
    cu = np.zeros((ny, nx))  # copper thickness for heat spreading, m
    for layers in data["copper"].values():
        for k, n in enumerate(LAYERS):
            if n in layers:
                cu += raster(layers[n]) * oz[k] * OZ
    results = {}
    size = nx * ny
    for net, loads in CASES.items():
        masks = [
            raster(data["copper"][net][n])
            if n in data["copper"][net]
            else np.zeros((ny, nx), bool)
            for n in LAYERS
        ]
        links, via_links = [], []
        for k, m in enumerate(masks):
            links += [
                (a + k * size, b + k * size, g)
                for a, b, g in lattice(m, RHO / (oz[k] * OZ))
            ]
        for x, y, drill in data["vias"].get(net, []):
            near = np.hypot(xs - x, ys - y) < 0.25
            for k in range(
                3
            ):  # 0.2 / 1.13 / 0.2 mm between layers, 4-layer 1.6 mm stack
                a, b = (
                    np.flatnonzero((np.ones_like(masks[q]) & near).ravel())
                    for q in (k, k + 1)
                )
                gap = (0.2e-3, 1.13e-3, 0.2e-3)[k]
                area = np.pi * drill * 1e-3 * PLATING
                g = area / (RHO * gap)
                via_links.append((a + k * size, b + (k + 1) * size, g, drill))
                # the barrel shorts its own annulus on every layer, copper there or not
            for k in range(4):
                c = np.flatnonzero(near.ravel()) + k * size
                links.append((c[:-1], c[1:], np.full(len(c) - 1, 1e5)))
        rows = [np.concatenate([p[0] for p in links] + [p[0] for p in via_links])]
        cols = [np.concatenate([p[1] for p in links] + [p[1] for p in via_links])]
        vals = np.concatenate(
            [p[2] for p in links]
            + [np.full(len(p[0]), p[2] / len(p[0])) for p in via_links]
        )
        a, b = rows[0], cols[0]
        rhs = np.zeros(4 * size)
        pads = {}
        for pad, amps in loads.items():
            c = np.flatnonzero((raster(data["pads"][pad]) & masks[0]).ravel())
            pads[pad] = c
            rhs[c] += amps / len(c)
            a = np.concatenate([a, c[:-1]])  # the solder joint and lead short the pad
            b = np.concatenate([b, c[1:]])
            vals = np.concatenate([vals, np.full(len(c) - 1, 1e5)])
        # keep the connected copper only
        from scipy.sparse.csgraph import connected_components

        n_all = 4 * size
        graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(n_all, n_all))
        label = connected_components(graph, directed=False)[1]
        first = label[next(iter(pads.values()))[0]]
        assert all(label[c[0]] == first for c in pads.values()), (
            f"{net}: pads not joined"
        )
        keep = np.flatnonzero(label == first)
        new = np.full(n_all, -1)
        new[keep] = np.arange(len(keep))
        ok = label[a] == first
        ia, ib, g = new[a[ok]], new[b[ok]], vals[ok]
        n = len(keep)
        lap = coo_matrix(
            (
                np.concatenate([g, g, -g, -g]),
                (np.concatenate([ia, ib, ia, ib]), np.concatenate([ia, ib, ib, ia])),
            ),
            shape=(n, n),
        ).tocsc()
        v = np.zeros(n)
        v[1:] = spsolve(lap[1:, 1:], rhs[keep][1:])
        cur = g * (v[ia] - v[ib])
        loss = cur * (v[ia] - v[ib])
        cell = keep % size
        np.add.at(heat.ravel(), cell[ia], loss / 2)
        np.add.at(heat.ravel(), cell[ib], loss / 2)
        vfull = np.zeros(n_all)
        vfull[keep] = v
        via_i = [
            (float(np.sum(p[2] / len(p[0]) * (vfull[p[0]] - vfull[p[1]]))), p[3])
            for p in via_links
            if new[p[0][0]] >= 0
        ]
        copper = g < 1e4
        dens = np.zeros(n)  # A per mm of width through a cell
        np.maximum.at(dens, ia[copper], np.abs(cur[copper]) / G)
        worst = int(np.argmax(dens))
        w = keep[worst] % size
        results[net] = {
            "amps": max(loads.values()),
            "drop_mV": 1e3 * float(v.max() - v.min()),
            "loss_W": float(loss.sum()),
            "via_max_A": max((abs(i) for i, _ in via_i), default=0.0),
            "via_use": max(
                (abs(i) / VIA_A[round(d, 2)] for i, d in via_i), default=0.0
            ),
            "worst_A_per_mm": float(dens.max()),
            "layer": LAYERS[keep[worst] // size],
            "at": [round(float(xs.ravel()[w]), 1), round(float(ys.ravel()[w]), 1)],
        }
    return results, heat, cu


def warm(heat, cu):
    """Steady temperature rise of the board from the copper loss, C."""
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve

    kt = 390.0 * cu + K_FR4 * T_BOARD  # W/K per square, through-thickness taken as one
    ny, nx = heat.shape
    idx = np.arange(nx * ny).reshape(ny, nx)
    ra, rb, g = [], [], []
    for a, b, p, q in (
        (idx[:, :-1], idx[:, 1:], kt[:, :-1], kt[:, 1:]),
        (idx[:-1], idx[1:], kt[:-1], kt[1:]),
    ):
        ra.append(a.ravel())
        rb.append(b.ravel())
        g.append((2 * p * q / (p + q)).ravel())
    a, b, g = map(np.concatenate, (ra, rb, g))
    d = np.arange(nx * ny)
    air = np.full(nx * ny, 2 * H_AIR * (G * 1e-3) ** 2)
    m = coo_matrix(
        (
            np.concatenate([g, g, -g, -g, air]),
            (np.concatenate([a, b, a, b, d]), np.concatenate([a, b, b, a, d])),
        )
    ).tocsc()
    return spsolve(m, heat.ravel()).reshape(ny, nx)


def main():
    """Print the table; exit 1 when a limit is passed."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "board", nargs="?", type=Path, default=HERE.parent / f"{NAME}.kicad_pcb"
    )
    ap.add_argument("--outer-oz", type=float, default=1.0)
    ap.add_argument("--inner-oz", type=float, default=1.0)
    ap.add_argument("--export", type=Path)
    a = ap.parse_args()
    if a.export:
        export(a.board, a.export)
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "copper.json"
        subprocess.run(
            [
                "kicad-python3",
                str(Path(__file__).resolve()),
                str(a.board),
                "--export",
                str(out),
            ],
            check=True,
        )
        data = json.loads(out.read_text())
    res, heat, cu = solve(data, (a.outer_oz, a.inner_oz, a.inner_oz, a.outer_oz))
    rise = warm(heat, cu)
    bad = False
    print(f"copper {a.outer_oz} oz outer, {a.inner_oz} oz inner")
    print("net        A     drop mV  loss mW  max via A  max A/mm  where")
    for net, r in res.items():
        over = r["via_use"] > 1
        bad |= over
        print(
            f"{net:9s} {r['amps']:5.2f} {r['drop_mV']:8.1f} {1e3 * r['loss_W']:8.1f} "
            f"{r['via_max_A']:9.2f}{'!' if over else ' '} {r['worst_A_per_mm']:8.1f}  "
            f"{r['layer']} {r['at']}"
        )
    top = float(rise.max())
    local = top - float(rise.mean())
    bad |= local > RISE_C
    print(
        f"copper loss {heat.sum():.2f} W; hottest copper {1.8 * local:.1f} F ({local:.1f} C) "
        f"over the board mean, {1.8 * top:.1f} F ({top:.1f} C) over still air"
    )
    print("RESULT:", "FAIL" if bad else "PASS (calculation, see the limits at the top)")
    return int(bad)


if __name__ == "__main__":
    sys.exit(main())
