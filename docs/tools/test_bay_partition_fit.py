"""Tests for bay_partition_fit.py (plan U2, docs/plans/2026-11-22-001-...).

Run: python3 -m pytest docs/tools/test_bay_partition_fit.py
"""
# Authored by Claude (Anthropic) 2026-11-28. AI-generated; not human-authored.

import copy
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bay_partition_fit as bpf

G1 = HERE / "bay_lists" / "g1_issue23_INVALID.json"
NEEDS = HERE / "bay_lists" / "esc70_needs.json"

# The G1 golden comes from issue 23, which rounds to whole mm2. The panel
# inputs are its in2 figures x 645.16, so a margin can differ from the
# issue's by up to about 3 mm2 of rounding. The model error this catches
# (a wrong barrier or loop term) is 100 mm2 or more.
TOL_G1 = 3.0


def g1():
    return json.loads(G1.read_text())


def needs():
    return json.loads(NEEDS.read_text())


def panel(width, length, profile=None, keepouts=None):
    p = {"name": "p", "width_mm": width, "length_mm": length}
    if profile is not None:
        p["profile"] = profile
    if keepouts is not None:
        p["keepouts"] = keepouts
    return p


# -- Golden: issue 23's G1 margins with axial_two ---------------------------


def test_g1_axial_two_reproduces_issue23_per_bay_margins():
    res = bpf.score(bpf.load_bays(g1()), needs(), "axial_two")
    m = {b["id"]: b["margin_per_face_mm2"] for e in res.values() for b in e["bays"]}
    assert m["A-power"] == pytest.approx(112, abs=TOL_G1)
    assert m["A-logic"] == pytest.approx(-31, abs=TOL_G1)
    assert m["B-power"] == pytest.approx(505, abs=TOL_G1)
    assert m["B-logic"] == pytest.approx(-534, abs=TOL_G1)


def test_g1_axial_two_reproduces_issue23_esc_totals():
    res = bpf.score(bpf.load_bays(g1()), needs(), "axial_two")
    assert res["A"]["total_margin_per_face_mm2"] == pytest.approx(81, abs=TOL_G1)
    assert res["B"]["total_margin_per_face_mm2"] == pytest.approx(-29, abs=TOL_G1)
    assert res["A"]["fits"] is False  # A's logic bay is short
    assert res["B"]["fits"] is False


def test_g1_isolators_on_power_moves_barrier_area_to_power_bay():
    res = bpf.score(bpf.load_bays(g1()), needs(), "isolators_on_power")
    m = {b["id"]: b["margin_per_face_mm2"] for e in res.values() for b in e["bays"]}
    barrier = 2 * (bpf.CREEPAGE_MM + 2 * bpf.CREEP_INSET_MM) * 34.0
    assert m["B-logic"] == pytest.approx(-534 + barrier, abs=TOL_G1)
    assert m["B-power"] == pytest.approx(505 - barrier, abs=TOL_G1)


def test_split_balances_two_bays_without_changing_the_total():
    res = bpf.score(bpf.load_bays(g1()), needs(), "split")
    a = res["A"]
    ma = [b["margin_per_face_mm2"] for b in a["bays"]]
    assert ma[0] == pytest.approx(ma[1], abs=0.5)
    assert sum(ma) == pytest.approx(a["total_margin_per_face_mm2"], abs=0.5)
    assert a["moved_logic_per_face_mm2"] > 0


# -- Negative control -------------------------------------------------------


def test_negative_control_bay_below_barrier_area_fails_except_isolators_off_bay():
    d = g1()
    big_power = {"area_per_face_mm2": 5000.0}
    for b in d["bays"]:
        if b["id"] == "B-power":
            for p in b["panels"]:
                p.update(big_power)
        if b["id"] == "B-logic":
            # 650 mm2 per face: below the two axial barriers alone
            # (2 x 10.36 x 34 = 704.5), but above logic parts + loop
            # (374.7 + 204 = 578.7), so only moving the barriers off-bay fits.
            # Shared (578.7 + 352.2), lateral (578.7 + 2 x 10.36 x 22) and
            # split (moves parts, not barriers) all still exceed 650.
            b["panels"][0]["area_per_face_mm2"] = 390.0
            b["panels"][1]["area_per_face_mm2"] = 260.0
    bays = bpf.load_bays(d)
    for option in ("axial_two", "axial_shared", "lateral", "split"):
        res = bpf.score(bays, needs(), option)
        logic = next(b for b in res["B"]["bays"] if b["id"] == "B-logic")
        assert logic["margin_per_face_mm2"] < 0, option
    res = bpf.score(bays, needs(), "isolators_on_power")
    assert res["B"]["fits"] is True


# -- Shape of the bay list --------------------------------------------------


def test_one_bay_per_esc_is_accepted_and_scored():
    d = {
        "bays": [
            {
                "id": "A-only",
                "esc": "A",
                "role": "both",
                "azimuth_deg": 300,
                "run_mm": 120.0,
                "height_caps_mm": {"outer": 2.0, "inner": 1.1},
                "egress": {"pack": "fwd", "phases": "fwd", "signal": "fwd"},
                "panels": [
                    {"name": "power", "width_mm": 20.0, "area_per_face_mm2": 2400},
                    {"name": "signal", "width_mm": 14.0, "area_per_face_mm2": 1680},
                ],
            }
        ]
    }
    res = bpf.score(bpf.load_bays(d), needs(), "axial_two")
    assert len(res["A"]["bays"]) == 1
    # One bay: no inter-board loop. Need = 1520.5 + 374.7 + 704.5 per face.
    need = 3041.0 / 2 + 749.3333 / 2 + 2 * (7.5 + 2 * 1.43) * 34.0
    assert res["A"]["total_margin_per_face_mm2"] == pytest.approx(4080 - need, abs=0.5)


def test_missing_height_cap_is_refused_with_a_named_field():
    d = g1()
    del d["bays"][1]["height_caps_mm"]
    with pytest.raises(bpf.BayListError, match=r"bays\[1\]\.height_caps_mm"):
        bpf.load_bays(d)


def test_egress_rule_flags_esc_a_lead_leaving_aft():
    d = copy.deepcopy(g1())
    d["bays"][0]["egress"]["phases"] = "aft"
    res = bpf.score(bpf.load_bays(d), needs(), "axial_two")
    assert res["A"]["egress_ok"] is False
    assert res["B"]["egress_ok"] is True


# -- Panel geometry: taper and keep-out (plan U2 scenarios) -----------------


def test_taper_scores_integrated_area_not_width_times_length():
    p = panel(14.0, 45.0, profile=[[20.0, 14.0, 14.0], [25.0, 14.0, 7.35]])
    assert bpf.panel_area(p, "top") == pytest.approx(546.875, abs=0.5)
    assert bpf.panel_area(p, "top") != pytest.approx(630.0, abs=1.0)


def test_keepout_band_removes_strip_from_bottom_face_only():
    ko = [{"face": "bottom", "from_hinge_mm": [7.3, 11.3]}]
    p = panel(14.0, 22.0, keepouts=ko)
    assert bpf.panel_area(p, "bottom") == pytest.approx(220.0, abs=0.5)
    assert bpf.panel_area(p, "top") == pytest.approx(308.0, abs=0.5)


def test_keepout_is_clipped_to_local_width_of_a_taper():
    ko = [{"face": "bottom", "from_hinge_mm": [7.3, 11.3]}]
    # 10 mm at 14 wide, then 10 mm at 5 wide (narrower than the band start).
    p = panel(14.0, 20.0, profile=[[10.0, 14.0, 14.0], [10.0, 5.0, 5.0]], keepouts=ko)
    # Band removes 4 x 10 from the wide ring and nothing from the narrow one.
    assert bpf.panel_area(p, "bottom") == pytest.approx(140 - 40 + 50, abs=0.5)
    assert bpf.panel_area(p, "top") == pytest.approx(190.0, abs=0.5)


def test_profile_length_disagreeing_with_length_mm_is_refused():
    p = panel(14.0, 30.0, profile=[[20.0, 14.0, 14.0]])
    with pytest.raises(bpf.BayListError, match="profile"):
        bpf.panel_area(p, "top")
