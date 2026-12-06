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
STRIP = 7.5 + 2 * 1.43  # 10.36 mm barrier strip
DELETE = object()


def g1():
    return json.loads(G1.read_text())


def needs():
    return json.loads(NEEDS.read_text())


def per_face(key):
    return needs()[key] / 2


def margins(res):
    return {b["id"]: b["margin_per_face_mm2"] for e in res.values() for b in e["bays"]}


def panel(width, length, profile=None, keepouts=None):
    p = {"name": "p", "width_mm": width, "length_mm": length}
    if profile is not None:
        p["profile"] = profile
    if keepouts is not None:
        p["keepouts"] = keepouts
    return p


def one_bay(power_area, signal_area, egress=None):
    return {
        "bays": [
            {
                "id": "A-only",
                "esc": "A",
                "role": "both",
                "azimuth_deg": 300,
                "run_mm": 120.0,
                "height_caps_mm": {"outer": 2.0, "inner": 1.1},
                "egress": egress or {"pack": "fwd", "phases": "fwd", "signal": "fwd"},
                "panels": [
                    {
                        "name": "power",
                        "width_mm": 20.0,
                        "area_per_face_mm2": power_area,
                    },
                    {
                        "name": "signal",
                        "width_mm": 14.0,
                        "area_per_face_mm2": signal_area,
                    },
                ],
            }
        ]
    }


# -- Golden: issue 23's G1 margins ------------------------------------------


def test_g1_axial_two_reproduces_issue23_per_bay_margins():
    m = margins(bpf.score(bpf.load_bays(g1()), needs(), "axial_two"))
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


def test_g1_axial_shared_charges_one_barrier():
    m = margins(bpf.score(bpf.load_bays(g1()), needs(), "axial_shared"))
    need = per_face("logic_parts_mm2") + 6.0 * 34.0 + STRIP * 34.0
    assert m["A-logic"] == pytest.approx(734.2 + 516.8 - need, abs=0.2)
    assert m["B-logic"] == pytest.approx(440.0 + 307.7 - need, abs=0.2)


def test_g1_lateral_charges_two_edge_strips_along_the_run():
    res = bpf.score(bpf.load_bays(g1()), needs(), "lateral")
    m = margins(res)
    base = per_face("logic_parts_mm2") + 6.0 * 34.0
    assert m["A-logic"] == pytest.approx(1251.0 - base - 2 * STRIP * 38.0, abs=0.2)
    assert m["B-logic"] == pytest.approx(747.7 - base - 2 * STRIP * 22.0, abs=0.2)
    assert res["A"]["width_ok"] is True  # 34 mm >= 31.86 mm floor


def test_g1_isolators_on_power_moves_barrier_area_to_power_bay():
    m = margins(bpf.score(bpf.load_bays(g1()), needs(), "isolators_on_power"))
    barrier = 2 * STRIP * 34.0
    assert m["B-logic"] == pytest.approx(-534 + barrier, abs=TOL_G1)
    assert m["B-power"] == pytest.approx(505 - barrier, abs=TOL_G1)


def test_split_balances_two_bays_and_reports_the_moved_area():
    base = bpf.score(bpf.load_bays(g1()), needs(), "axial_two")["A"]
    a = bpf.score(bpf.load_bays(g1()), needs(), "split")["A"]
    mp, ml = (b["margin_per_face_mm2"] for b in base["bays"])
    sp, sl = (b["margin_per_face_mm2"] for b in a["bays"])
    assert sp == pytest.approx(sl, abs=0.2)
    assert a["moved_logic_per_face_mm2"] == pytest.approx((mp - ml) / 2, abs=0.2)
    assert sp + sl == pytest.approx(mp + ml, abs=0.2)
    for b in a["bays"]:  # reported need includes the moved area
        net = b["available_per_face_mm2"] - b["need_per_face_mm2"]
        assert net == pytest.approx(b["margin_per_face_mm2"], abs=0.2)


# -- Negative control -------------------------------------------------------


def test_negative_control_bay_below_barrier_area_fails_except_isolators_off_bay():
    d = g1()
    for b in d["bays"]:
        if b["id"] == "B-power":
            for p in b["panels"]:
                p["area_per_face_mm2"] = 5000.0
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
    assert bpf.score(bays, needs(), "isolators_on_power")["B"]["fits"] is True


# -- One bay per ESC --------------------------------------------------------


def test_one_bay_scores_power_and_signal_panels_as_separate_rows():
    res = bpf.score(bpf.load_bays(one_bay(2400, 1680)), needs(), "axial_two")
    m = margins(res)
    assert set(m) == {"A-only/power", "A-only/signal"}
    # No inter-board loop; barriers span the signal panel only.
    assert m["A-only/power"] == pytest.approx(
        2400 - per_face("power_need_mm2"), abs=0.2
    )
    sig_need = per_face("logic_parts_mm2") + 2 * STRIP * 14.0
    assert m["A-only/signal"] == pytest.approx(1680 - sig_need, abs=0.2)
    assert res["A"]["fits"] is True


def test_one_bay_power_shortfall_is_not_hidden_by_a_large_signal_panel():
    res = bpf.score(bpf.load_bays(one_bay(500, 2000)), needs(), "axial_two")
    assert margins(res)["A-only/power"] < 0
    assert res["A"]["fits"] is False


def test_one_bay_lateral_fails_the_width_floor():
    res = bpf.score(bpf.load_bays(one_bay(2400, 3000)), needs(), "lateral")
    assert res["A"]["width_ok"] is False  # signal panel 14 mm < 31.86 mm
    assert res["A"]["fits"] is False


# -- Egress rule (plan R6) --------------------------------------------------


def test_egress_rule_flags_esc_a_lead_leaving_aft():
    d = copy.deepcopy(g1())
    d["bays"][0]["egress"]["phases"] = "aft"
    res = bpf.score(bpf.load_bays(d), needs(), "axial_two")
    assert res["A"]["egress_ok"] is False
    assert res["B"]["egress_ok"] is True


def test_egress_rule_flags_esc_b_pack_leaving_aft():
    d = copy.deepcopy(g1())
    d["bays"][2]["egress"]["pack"] = "aft"
    assert bpf.score(bpf.load_bays(d), needs(), "axial_two")["B"]["egress_ok"] is False


def test_egress_rule_needs_the_phase_leads_declared():
    eg = {"pack": "fwd", "signal": "fwd"}
    res = bpf.score(bpf.load_bays(one_bay(2400, 1680, egress=eg)), needs(), "axial_two")
    assert res["A"]["egress_ok"] is False


def test_egress_alone_blocks_an_otherwise_fitting_esc():
    eg = {"pack": "fwd", "phases": "aft", "signal": "fwd"}
    res = bpf.score(bpf.load_bays(one_bay(2400, 1680, egress=eg)), needs(), "axial_two")
    assert all(b["margin_per_face_mm2"] > 0 for b in res["A"]["bays"])
    assert res["A"]["fits"] is False


def test_fits_uses_the_unrounded_margin():
    # A margin of -0.04 mm2 rounds to -0.0 but is still a deficit.
    power = per_face("power_need_mm2") - 0.04
    res = bpf.score(bpf.load_bays(one_bay(power, 5000)), needs(), "axial_two")
    assert res["A"]["fits"] is False


# -- Refusals ---------------------------------------------------------------


def _mutate(path, value):
    d = g1()
    target = d
    for key in path[:-1]:
        target = target[key]
    if value is DELETE:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return d


@pytest.mark.parametrize(
    "path, value, match",
    [
        (("bays", 1, "height_caps_mm"), DELETE, r"bays\[1\]\.height_caps_mm"),
        (("bays", 0, "panels", 0, "width_mm"), -34.0, r"width_mm must be a number > 0"),
        (("bays", 0, "panels", 0, "width_mm"), 0.0, r"width_mm must be a number > 0"),
        (("bays", 3, "run_mm"), -50.0, r"run_mm must be a number > 0"),
        (("bays", 1, "id"), "A-power", r"used twice"),
        (("bays", 0, "esc"), "ESC-A", r"esc must be one of"),
        (("bays", 0, "role"), "spare", r"role must be one of"),
        (("bays", 0, "egress"), ["fwd"], r"egress must be an object"),
        (("bays", 0, "egress", "phases"), "sideways", r"egress\.phases"),
        (("bays", 0, "panels"), [], r"panels must not be empty"),
        (("bays", 2, "role"), "logic", r"roles .* not supported"),
    ],
)
def test_bad_bay_lists_are_refused_with_a_named_field(path, value, match):
    with pytest.raises(bpf.BayListError, match=match):
        bpf.load_bays(_mutate(path, value))


@pytest.mark.parametrize(
    "bad, match",
    [
        ({"area_per_face_mm2": 500, "length_mm": 10}, "exactly one of"),
        ({"area_per_face_mm2": 500, "profile": [[1, 14, 14]]}, "needs a length_mm"),
        ({"length_mm": -5.0}, "length_mm must be"),
        ({"length_mm": 20, "profile": [[20, 14, 40]]}, "wider than width_mm"),
        ({"length_mm": 30, "profile": [[20, 14, 14]]}, "profile lengths"),
        (
            {"length_mm": 20, "keepouts": [{"face": "TOP", "from_hinge_mm": [1, 2]}]},
            "face",
        ),
        (
            {"length_mm": 20, "keepouts": [{"face": "top", "from_hinge_mm": [10, 0]}]},
            "a < b",
        ),
        (
            {
                "length_mm": 20,
                "keepouts": [{"face": "top", "from_hinge_mm": [1, 2], "z_mm": [15, 5]}],
            },
            "z0 < z1",
        ),
    ],
)
def test_bad_panels_are_refused(bad, match):
    p = {"name": "p", "width_mm": 14.0, **bad}
    with pytest.raises(bpf.BayListError, match=match):
        bpf.panel_area(p, "top")


def test_a_both_bay_without_named_panels_is_refused():
    d = one_bay(2400, 1680)
    d["bays"][0]["panels"][1]["name"] = "logic"
    with pytest.raises(bpf.BayListError, match="named 'power' and 'signal'"):
        bpf.load_bays(d)


def test_bad_needs_and_option_are_refused():
    bays = bpf.load_bays(g1())
    with pytest.raises(bpf.BayListError, match="needs.power_need_mm2"):
        bpf.score(bays, {"logic_parts_mm2": 1, "interconnect_loop_mm": 1}, "axial_two")
    with pytest.raises(bpf.BayListError, match="option must be one of"):
        bpf.score(bays, needs(), "diagonal")


# -- Panel geometry: taper and keep-out (plan U2 scenarios) -----------------


def test_taper_scores_integrated_area_not_width_times_length():
    p = panel(14.0, 45.0, profile=[[20.0, 14.0, 14.0], [25.0, 14.0, 7.35]])
    assert bpf.panel_area(p, "top") == pytest.approx(546.875, abs=0.5)


def test_keepout_band_removes_strip_from_bottom_face_only():
    ko = [{"face": "bottom", "from_hinge_mm": [7.3, 11.3]}]
    p = panel(14.0, 22.0, keepouts=ko)
    assert bpf.panel_area(p, "bottom") == pytest.approx(220.0, abs=0.5)
    assert bpf.panel_area(p, "top") == pytest.approx(308.0, abs=0.5)


def test_keepout_z_range_removes_only_that_stretch():
    ko = [{"face": "bottom", "from_hinge_mm": [7.3, 11.3], "z_mm": [5.0, 10.0]}]
    p = panel(14.0, 22.0, keepouts=ko)
    assert bpf.panel_area(p, "bottom") == pytest.approx(308.0 - 4.0 * 5.0, abs=0.5)


def test_keepout_is_clipped_to_local_width_of_a_taper():
    ko = [{"face": "bottom", "from_hinge_mm": [7.3, 11.3]}]
    # 10 mm at 14 wide, then 10 mm at 5 wide (narrower than the band start).
    p = panel(14.0, 20.0, profile=[[10.0, 14.0, 14.0], [10.0, 5.0, 5.0]], keepouts=ko)
    assert bpf.panel_area(p, "bottom") == pytest.approx(140 - 40 + 50, abs=0.5)
    assert bpf.panel_area(p, "top") == pytest.approx(190.0, abs=0.5)


# -- CLI --------------------------------------------------------------------


def test_cli_scores_g1_with_an_invalid_input_warning(capsys):
    assert bpf.main([str(G1)]) == 0
    out, err = capsys.readouterr()
    assert "INPUT MARKED INVALID" in out
    assert "WARNING: INPUT MARKED INVALID" in err
    assert "part heights are not checked" in out


def test_cli_json_output_parses(capsys):
    assert bpf.main([str(G1), "--option", "split", "--json"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == {"split"}


def test_cli_refuses_a_bad_list_with_exit_2(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text('{"bays": [{"id": "x"}]}')
    assert bpf.main([str(bad)]) == 2
    assert "bay list refused" in capsys.readouterr().err
    assert bpf.main([str(tmp_path / "missing.json")]) == 2


# -- Isolator group (U8 correction, 2026-12-06) ------------------------------


def _two_bay(power_area, logic_area):
    def bay(bid, role, area):
        return {
            "id": bid,
            "esc": "B",
            "role": role,
            "run_mm": 40.0,
            "height_caps_mm": {"outer": 2.0, "inner": 1.1},
            "egress": {"pack": "fwd", "phases": "aft", "signal": "fwd"},
            "panels": [{"name": "p", "width_mm": 34.0, "area_per_face_mm2": area}],
        }

    return bpf.load_bays(
        {"bays": [bay("B-p", "power", power_area), bay("B-l", "logic", logic_area)]}
    )


ISO_NEEDS = {
    "power_need_mm2": 1000.0,
    "logic_parts_mm2": 800.0,
    "interconnect_loop_mm": 6.0,
    "isolator_group_mm2": 600.0,
}


def test_isolators_on_power_moves_the_isolator_group():
    bays = _two_bay(3000.0, 3000.0)
    plain = {k: v for k, v in ISO_NEEDS.items() if k != "isolator_group_mm2"}
    a = margins(bpf.score(bays, plain, "isolators_on_power"))
    b = margins(bpf.score(bays, ISO_NEEDS, "isolators_on_power"))
    assert b["B-p"] == pytest.approx(a["B-p"] - 300.0, abs=0.1)  # 600 / 2 faces
    assert b["B-l"] == pytest.approx(a["B-l"] + 300.0, abs=0.1)


def test_isolators_on_power_shared_charges_one_barrier():
    bays = _two_bay(3000.0, 3000.0)
    two = margins(bpf.score(bays, ISO_NEEDS, "isolators_on_power"))
    one = margins(bpf.score(bays, ISO_NEEDS, "isolators_on_power_shared"))
    assert one["B-p"] - two["B-p"] == pytest.approx(STRIP * 34.0, abs=0.1)
    assert one["B-l"] == pytest.approx(two["B-l"])


def test_split_never_moves_the_isolator_group():
    # a huge power bay pulls all movable logic; only 800 - 600 = 200 may move
    res = bpf.score(_two_bay(20000.0, 100.0), ISO_NEEDS, "split")
    assert res["B"]["moved_logic_per_face_mm2"] == pytest.approx(100.0, abs=0.1)


@pytest.mark.parametrize("iso", [0.0, -1.0, 900.0])
def test_bad_isolator_group_is_refused(iso):
    with pytest.raises(bpf.BayListError):
        bpf.load_needs({**ISO_NEEDS, "isolator_group_mm2": iso})


def test_isolator_per_board_puts_one_barrier_and_half_the_group_on_each_row():
    bays = _two_bay(3000.0, 3000.0)
    plain = margins(bpf.score(bays, ISO_NEEDS, "axial_shared"))  # 1 logic barrier
    per = margins(bpf.score(bays, ISO_NEEDS, "isolator_per_board"))
    half = ISO_NEEDS["isolator_group_mm2"] / 2 / 2  # half the group, per face
    assert per["B-l"] == pytest.approx(plain["B-l"] + half, abs=0.1)
    assert per["B-p"] == pytest.approx(plain["B-p"] - STRIP * 34.0 - half, abs=0.1)


def test_separate_domains_excludes_the_shared_barrier_options():
    assert "axial_shared" not in bpf.SEPARATE_DOMAINS
    assert "isolators_on_power_shared" not in bpf.SEPARATE_DOMAINS
    assert {"axial_two", "isolators_on_power", "isolator_per_board"} <= set(
        bpf.SEPARATE_DOMAINS
    )


GAP_NEEDS = {**ISO_NEEDS, "isolated_side_mm2": 120.0}


def test_shared_gap_adds_a_domain_strip_over_the_zone_depth():
    bays = _two_bay(3000.0, 3000.0)
    shared = margins(bpf.score(bays, GAP_NEEDS, "axial_shared"))
    gap = margins(bpf.score(bays, GAP_NEEDS, "axial_shared_gap"))
    domain_w = (34.0 - bpf.DOMAIN_STRIP_MM) / 2
    depth = 120.0 / (2 * 2 * domain_w)
    assert gap["B-l"] == pytest.approx(
        shared["B-l"] - bpf.DOMAIN_STRIP_MM * depth, abs=0.1
    )
    assert gap["B-p"] == pytest.approx(shared["B-p"])


def test_power_shared_gap_moves_the_group_and_charges_the_power_row():
    bays = _two_bay(3000.0, 3000.0)
    shared = margins(bpf.score(bays, GAP_NEEDS, "isolators_on_power_shared"))
    gap = margins(bpf.score(bays, GAP_NEEDS, "isolators_on_power_shared_gap"))
    assert gap["B-l"] == pytest.approx(shared["B-l"])
    assert gap["B-p"] < shared["B-p"]


def test_domain_row_minimum_is_both_pin_rows_the_gap_and_two_insets():
    assert bpf.DOMAIN_ROW_MIN_MM == pytest.approx(2 * 11.43 + 7.5 + 0.51 + 2 * 1.43)
    assert bpf.DOMAIN_ROW_MIN_MM <= 34.0  # a 20 + 14 mm row clears it, just


def test_shared_gap_without_isolated_side_is_refused():
    with pytest.raises(bpf.BayListError):
        bpf.score(_two_bay(3000.0, 3000.0), ISO_NEEDS, "axial_shared_gap")


def test_shared_gap_options_keep_the_domains_apart():
    assert {"axial_shared_gap", "isolators_on_power_shared_gap"} <= set(
        bpf.SEPARATE_DOMAINS
    )


def test_shared_gap_on_a_row_narrower_than_the_minimum_does_not_fit():
    bays = _two_bay(9000.0, 9000.0)
    for b in bays:
        for pnl in b["panels"]:
            pnl["width_mm"] = 33.0  # below DOMAIN_ROW_MIN_MM (33.73 mm)
    res = bpf.score(bays, GAP_NEEDS, "axial_shared_gap")["B"]
    assert not res["width_ok"] and not res["fits"]
    wide = bpf.score(_two_bay(9000.0, 9000.0), GAP_NEEDS, "axial_shared_gap")["B"]
    assert wide["width_ok"] and wide["fits"]
