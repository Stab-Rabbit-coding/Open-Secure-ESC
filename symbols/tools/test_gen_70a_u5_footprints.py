"""Tests for the plan U5 footprints and specs (70 A build).

Every literal below is read from the cited datasheet, not from the generator,
so a generator error cannot pass by matching itself.
"""

import json
import pathlib
import re
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import itertools

import gen_70a_u5_footprints as gen

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRETTY = ROOT / "footprints" / "Open_Secure_ESC.pretty"
PAD = re.compile(
    r'\(pad "(\w+)" smd \w+ \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+) ([-\d.]+)\)'
)


def pads(name: str) -> dict[str, list[tuple[float, float, float, float]]]:
    text = (PRETTY / f"{name}.kicad_mod").read_text()
    out: dict[str, list] = {}
    for num, x, y, w, h in PAD.findall(text):
        out.setdefault(num, []).append(tuple(map(float, (x, y, w, h))))
    return out


def test_generator_output_matches_committed_files():
    for name, text in gen.specs().items():
        assert (PRETTY / f"{name}.kicad_mod").read_text() == text


def test_pw0008a_matches_ti_land():
    # [22] p.34: 8X (1.5) x 8X (0.45), 6X (0.65) pitch, (5.8) row span.
    p = pads("TI_PW0008A_TSSOP-8_4.4x3mm_P0.65mm")
    assert sorted(p) == [str(i) for i in range(1, 9)]
    for (x, y, w, h), *_ in p.values():
        assert (w, h) == (1.5, 0.45)
        assert abs(x) == pytest.approx(5.8 / 2)
    ys = sorted(p[str(i)][0][1] for i in range(1, 5))
    assert [b - a for a, b in itertools.pairwise(ys)] == pytest.approx([0.65] * 3)
    # Pin 1 top-left, pin 8 top-right, pin 5 bottom-right.
    assert p["1"][0][0] < 0 and p["8"][0][0] > 0
    assert p["1"][0][1] == p["8"][0][1] == min(ys)
    assert p["5"][0][1] == max(ys)


def test_pw0008a_within_ipc_cross_check():
    # KiCad stock TSSOP-8_4.4x3mm_P0.65mm: 1.475 x 0.40 at +/-2.8625.
    (x, _, w, h) = pads("TI_PW0008A_TSSOP-8_4.4x3mm_P0.65mm")["1"][0]
    assert abs(abs(x) - 2.8625) <= 0.075
    assert abs(w - 1.475) <= 0.05 and abs(h - 0.40) <= 0.05


def test_wslp2512_0m5_matches_vishay_land():
    # [23] p.2, 0.0005-0.00099 ohm: a 3.05, b 3.68, l (gap) 1.27 mm.
    p = pads("Vishay_WSLP2512_0m5_6.35x3.18mm")
    (x1, _, w1, h1), (x2, _, w2, h2) = p["1"][0], p["2"][0]
    assert (w1, h1) == (w2, h2) == (3.05, 3.68)
    assert (x2 - w2 / 2) - (x1 + w1 / 2) == pytest.approx(1.27)
    assert x1 == pytest.approx(-x2)


def test_kemet_1210_matches_density_b():
    # [71] p.15 Table 3, 1210 Level B: C 1.50, Y 1.15, X 2.70.
    p = pads("KEMET_C1210_3225Metric_DensityB")
    for num, sign in (("1", -1), ("2", 1)):
        x, y, w, h = p[num][0]
        assert (x, y, w, h) == (sign * 1.50, 0.0, 1.15, 2.70)
    # Cross-check: KiCad stock C_1210_3225Metric, 1.15 x 2.7 at +/-1.475.
    assert abs(1.50 - 1.475) <= 0.025


def test_kemet_courtyard_matches_v1_v2():
    text = (PRETTY / "KEMET_C1210_3225Metric_DensityB.kicad_mod").read_text()
    crt = [ln for ln in text.splitlines() if '"F.CrtYd"' in ln]
    xs = {float(v) for ln in crt for v in re.findall(r"\(start ([-\d.]+)", ln)}
    assert max(xs) - min(xs) == pytest.approx(4.70)


def test_wire_land_judgement_dimensions():
    # 1.3 mm nominal [72] + 2 x 0.3 mm (judgement) = 1.9 mm wide, 22 mm run.
    p = pads("Belden8013_WireLand_1.9x22mm")
    assert list(p) == ["1"]
    assert p["1"][0][2:] == (22.0, 1.9)


def test_ina240_pw_spec_matches_table_6_1():
    # [22] Table 6-1, PW (TSSOP) column.
    want = {
        "1": "NC",
        "2": "IN+",
        "3": "IN-",
        "4": "GND",
        "5": "VS",
        "6": "REF2",
        "7": "REF1",
        "8": "OUT",
    }
    spec = json.loads((ROOT / "specs" / "INA240_PW.json").read_text())
    assert {p["num"]: p["name"] for p in spec["pins"]} == want
    assert spec["verification"].startswith("VERIFIED")


@pytest.mark.parametrize(
    "spec",
    [
        "INA240_PW",
        "WSLP2512_0m5",
        "KEMET_C1210C335K5RACAUTO",
        "BELDEN_8013_WIRE",
        "C110_BAR_1p3x1",
    ],
)
def test_spec_footprint_and_symbol_exist(spec):
    d = json.loads((ROOT / "specs" / f"{spec}.json").read_text())
    lib, name = d["footprint"].split(":")
    assert lib == "Open_Secure_ESC"
    assert (PRETTY / f"{name}.kicad_mod").is_file()
    sym = (ROOT / f"{spec}.kicad_sym").read_text()
    for p in d["pins"]:
        assert f'(number "{p["num"]}"' in sym


def test_wire_spec_is_flagged_not_passed():
    d = json.loads((ROOT / "specs" / "BELDEN_8013_WIRE.json").read_text())
    assert "UNVERIFIED — needs primary source (see TODO.md)" in d["verification"]


def test_pw0008a_has_pin1_marks():
    text = (PRETTY / "TI_PW0008A_TSSOP-8_4.4x3mm_P0.65mm.kicad_mod").read_text()
    assert '(layer "F.SilkS")' in text
    fab = [ln for ln in text.splitlines() if "fp_line" in ln and '"F.Fab"' in ln]
    assert len(fab) == 5  # four body edges + the pin-1 chamfer


@pytest.mark.parametrize(
    "spec",
    [
        "INA240_PW",
        "WSLP2512_0m5",
        "KEMET_C1210C335K5RACAUTO",
        "BELDEN_8013_WIRE",
        "C110_BAR_1p3x1",
    ],
)
def test_symbol_pin_types_match_spec(spec):
    # Trap 6: carry the electrical type, not just the name and number.
    d = json.loads((ROOT / "specs" / f"{spec}.json").read_text())
    sym = (ROOT / f"{spec}.kicad_sym").read_text()
    blocks = re.findall(r'\(pin (\w+) \w+.*?\(number "([^"]+)"', sym, re.DOTALL)
    types = {num: etype for etype, num in blocks}
    assert len(types) == len(d["pins"])
    for p in d["pins"]:
        assert types[p["num"]] == p["etype"], p
