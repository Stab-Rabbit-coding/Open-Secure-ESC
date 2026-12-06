"""Tests for outline_to_bay_list.py (plan U8).

Run: python3 -m pytest docs/tools/test_outline_to_bay_list.py
"""
# Authored by Claude (Anthropic) 2026-12-06. AI-generated; not human-authored.

import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bay_partition_fit as bpf
import outline_to_bay_list as conv

OUTLINE = HERE / "bay_lists" / "serenity_f3797cc_outline.json"
BAYS = HERE / "bay_lists" / "issue23_reissue_f3797cc.json"
# Issue 23 re-issue (comment 7461210877), usable per face, mm2
POSTED = {"A-power": 1440, "A-logic": 1035, "B-power": 2040, "B-logic": 748}
KEY_RIB_PER_FACE = (11.3 - 7.3) * 22.0 / 2  # one face of 22 stations


def per_face(bay):
    return sum(bpf.panel_area(p, f) for p in bay["panels"] for f in bpf.FACES) / 2


def test_committed_bay_list_equals_converter_output():
    out = conv.convert(json.loads(OUTLINE.read_text()))
    assert json.loads(BAYS.read_text()) == json.loads(json.dumps(out))


def test_scorer_area_equals_posted_envelope():
    bays = {b["id"]: b for b in bpf.load_bays(json.loads(BAYS.read_text()))}
    for bid, posted in POSTED.items():
        rib = KEY_RIB_PER_FACE if bid == "B-logic" else 0.0
        assert per_face(bays[bid]) + rib == pytest.approx(posted, abs=0.5), bid


def test_zero_width_station_becomes_a_both_face_keepout():
    p = conv.panel("power", [20.0, 0.0, 18.0], [])
    assert [seg[1] for seg in p["profile"]] == [20.0, 20.0, 18.0]
    assert {k["face"] for k in p["keepouts"]} == {"top", "bottom"}
    assert all(k["z_mm"] == [1.0, 2.0] for k in p["keepouts"])
    area = sum(bpf.panel_area(p, f) for f in bpf.FACES) / 2
    assert area == pytest.approx(38.0, abs=0.05)


def test_station_wider_than_nominal_is_refused():
    with pytest.raises(ValueError):
        conv.panel("signal", [14.0, 14.5], [])


def test_key_rib_is_on_b_logic_power_panel_bottom_only():
    bays = {b["id"]: b for b in json.loads(BAYS.read_text())["bays"]}
    power = next(p for p in bays["B-logic"]["panels"] if p["name"] == "power")
    rib = [k for k in power["keepouts"] if k["from_hinge_mm"] == [7.3, 11.3]]
    assert rib == [{"face": "bottom", "from_hinge_mm": [7.3, 11.3]}]


def test_egress_follows_plan_r6():
    bays = bpf.load_bays(json.loads(BAYS.read_text()))
    res = bpf.score(
        bays,
        json.loads((HERE / "bay_lists/esc70_needs_u8.json").read_text()),
        "axial_shared",
    )
    assert res["A"]["egress_ok"] and res["B"]["egress_ok"]
