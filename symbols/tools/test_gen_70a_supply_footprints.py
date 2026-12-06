"""Tests for the WBS 19.4.u logic-supply footprints and symbols.

Literals are read from the cited datasheet pages, not from the generator, so a
generator error cannot pass by matching itself. The DQN0004A land is also
compared with KiCad's own stock footprint, an independent source.
"""
# Authored by Claude (Anthropic) 2026-12-06. AI-generated; not human-authored.

import json
import pathlib
import sys

import pytest

kiutils = pytest.importorskip("kiutils")
from kiutils.footprint import Footprint

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gen_70a_supply_footprints as gen

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRETTY = ROOT / "footprints" / "Open_Secure_ESC.pretty"
STOCK = pathlib.Path("/opt/kicad-9.0.2/usr/share/kicad/footprints")
needs_stock = pytest.mark.skipif(
    not STOCK.is_dir(), reason="KiCad 9 stock footprint library not installed"
)


def fp(name, base=PRETTY):
    return Footprint.from_file(str(base / f"{name}.kicad_mod"))


def polys(f):
    """(number, layer set) -> absolute polygon points, for custom pads."""
    out = {}
    for p in f.pads:
        if p.shape != "custom":
            continue
        for prim in p.customPadPrimitives:
            pts = [
                (round(p.position.X + c.X, 4), round(p.position.Y + c.Y, 4))
                for c in prim.coordinates
            ]
            out.setdefault((p.number, frozenset(p.layers)), []).append(pts)
    return out


def norm(pts):
    return sorted(pts)


def test_generator_output_matches_committed_files():
    for name, text in gen.specs().items():
        assert (PRETTY / f"{name}.kicad_mod").read_text() == text


# --------------------------------------------------------------- DBV0006A


def test_dbv0006a_matches_ti_land():
    # [75] p. 31: 6X (1.1) x 6X (0.6), 2X (0.95), (2.6) column span, R0.05.
    pads = {p.number: p for p in fp("TI_DBV0006A_SOT-23-6").pads}
    assert sorted(pads) == list("123456")
    for p in pads.values():
        assert (p.size.X, p.size.Y) == (1.1, 0.6)
        assert abs(p.position.X) == pytest.approx(2.6 / 2)
        assert p.roundrectRatio * 0.6 == pytest.approx(0.05, abs=1e-4)
    assert [pads[n].position.Y for n in "123"] == pytest.approx([-0.95, 0, 0.95])
    assert [pads[n].position.Y for n in "456"] == pytest.approx([0.95, 0, -0.95])
    assert pads["1"].position.X < 0 < pads["6"].position.X


@needs_stock
def test_dbv0006a_within_stock_cross_check():
    stock = {
        p.number: p for p in fp("SOT-23-6", STOCK / "Package_TO_SOT_SMD.pretty").pads
    }
    mine = {p.number: p for p in fp("TI_DBV0006A_SOT-23-6").pads}
    for n in "123456":
        assert mine[n].position.Y == pytest.approx(stock[n].position.Y)
        outer = lambda p: abs(p.position.X) + p.size.X / 2
        assert abs(outer(mine[n]) - outer(stock[n])) <= 0.06


# --------------------------------------------------------------- DQN0004A


def test_dqn0004a_mask_opening_matches_ti_exposed_metal():
    # [76] p. 61: pad 1 0.36 x 0.21, 0.03 flat, chamfer to 0.18 flat, centred
    # rows +/-0.325, chamfer ends (0.86) apart.
    mask = polys(fp("TI_DQN0004A_X2SON-4_1x1mm"))
    pad1 = next(
        v
        for (n, ly), v in mask.items()
        if ly == {"F.Mask"} and v[0][0][0] < 0 and v[0][0][1] < 0
    )[0]
    xs, ys = [x for x, _ in pad1], [y for _, y in pad1]
    assert max(xs) - min(xs) == pytest.approx(0.36)
    assert max(ys) - min(ys) == pytest.approx(0.21)
    assert (max(ys) + min(ys)) / 2 == pytest.approx(-0.325)
    assert (-0.43, -0.22) in pad1  # chamfer end: (0.86) / 2
    assert (-0.25, -0.40) in pad1  # 0.03 flat on the inner edge


def _flat(m, layer):
    return [p for (n, ly), v in m.items() for p in v if ly == {layer}]


@needs_stock
def test_dqn0004a_equals_kicad_stock_on_every_layer():
    mine = polys(fp("TI_DQN0004A_X2SON-4_1x1mm"))
    stock = polys(fp("Texas_X2SON-4_1x1mm_P0.65mm", STOCK / "Package_SON.pretty"))
    for layer in ("F.Mask", "F.Paste"):
        # corner pads only: stock draws pad 5 as a rotated roundrect
        a = sorted(norm(p) for p in _flat(mine, layer) if len(p) == 5)
        b = sorted(norm(p) for p in _flat(stock, layer) if len(p) == 5)
        assert len(a) == len(b) == 4, layer
        for pa, pb in zip(a, b):
            assert pa == pytest.approx(pb, abs=1e-3), layer
    for n in "1234":
        a = norm(mine[(n, frozenset({"F.Cu"}))][0])
        b = norm(stock[(n, frozenset({"F.Cu"}))][0])
        assert a == pytest.approx(b, abs=1e-3), n


def test_dqn0004a_thermal_pad_is_diamond_048_mask_045_paste():
    # [76] p. 61: (square 0.48) mask opening, copper 0.05 beyond; p. 62: 0.45 paste
    m = polys(fp("TI_DQN0004A_X2SON-4_1x1mm"))
    half = {}
    for layer in ("F.Mask", "F.Paste", "F.Cu"):
        (d,) = [p for p in _flat(m, layer) if len(p) == 4]
        assert (0.0, max(y for _, y in d)) in d  # a diamond: vertices on the axes
        half[layer] = max(abs(x) for x, _ in d)
    assert half["F.Mask"] == pytest.approx(0.48 / 2**0.5, abs=1e-4)
    assert half["F.Paste"] == pytest.approx(0.45 / 2**0.5, abs=1e-4)
    assert half["F.Cu"] == pytest.approx(0.58 / 2**0.5, abs=1e-4)


# --------------------------------------------------------------- Würth


def test_wurth_land_matches_datasheet():
    # [78] p. 1: 3.4 x 3.4 overall, 0.8 gap.
    f = fp("Wurth_WE-MAPI_3020_3.0x3.0mm")
    pads = {p.number: p for p in f.pads}
    assert sorted(pads) == ["1", "2"]
    for p in pads.values():
        assert (p.size.X, p.size.Y) == (1.3, 3.4)
    gap = pads["2"].position.X - pads["1"].position.X - 1.3
    assert gap == pytest.approx(0.8)
    assert pads["2"].position.X + 0.65 - (pads["1"].position.X - 0.65) == pytest.approx(
        3.4
    )
    text = (PRETTY / "Wurth_WE-MAPI_3020_3.0x3.0mm.kicad_mod").read_text()
    assert "(keepout (tracks not_allowed) (vias not_allowed)" in text


def test_offset_grows_a_square_by_d():
    sq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    assert gen.offset(sq, 0.1) == pytest.approx(
        [(-1.1, -1.1), (1.1, -1.1), (1.1, 1.1), (-1.1, 1.1)]
    )
    assert gen.offset(list(reversed(sq)), 0.1)[0] == pytest.approx((-1.1, 1.1))


# --------------------------------------------------------------- specs and symbols


@pytest.mark.parametrize("spec", ["LMR51410", "TPS7A20_DQN", "WURTH_74438336100"])
def test_spec_footprint_and_symbol_exist(spec):
    d = json.loads((ROOT / "specs" / f"{spec}.json").read_text())
    nick, name = d["footprint"].split(":")
    assert nick == "Open_Secure_ESC"
    assert (PRETTY / f"{name}.kicad_mod").exists()
    assert (ROOT / f"{spec}.kicad_sym").exists()


def test_lmr51410_pin_map_matches_table_5_1():
    # [75] Table 5-1 p. 3.
    d = json.loads((ROOT / "specs" / "LMR51410.json").read_text())
    assert {p["num"]: p["name"] for p in d["pins"]} == {
        "1": "CB",
        "2": "GND",
        "3": "FB",
        "4": "EN",
        "5": "VIN",
        "6": "SW",
    }


def test_tps7a20_dqn_pin_map_matches_pin_functions():
    # [76] "Pin Functions: X2SON, SOT-23" p. 4.
    d = json.loads((ROOT / "specs" / "TPS7A20_DQN.json").read_text())
    assert {p["num"]: p["name"] for p in d["pins"]} == {
        "1": "OUT",
        "2": "GND",
        "3": "EN",
        "4": "IN",
        "5": "EP",
    }
