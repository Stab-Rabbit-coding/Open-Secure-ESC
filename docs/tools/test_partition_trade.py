"""Tests for partition_trade.py (plan U8 groundwork).

Run: python3 -m pytest docs/tools/test_partition_trade.py
"""
# Authored by Claude (Anthropic) 2026-12-05. AI-generated; not human-authored.

import copy
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bay_partition_fit as bpf
import partition_trade as pt

G1 = HERE / "bay_lists" / "g1_issue23_INVALID.json"
NEEDS = HERE / "bay_lists" / "esc70_needs.json"


def needs():
    return json.loads(NEEDS.read_text())


def g1_bays():
    return bpf.load_bays(json.loads(G1.read_text()))


def fake_result(fits, margins):
    """bay_partition_fit.score()-shaped result: one ESC per margin list."""
    out = {}
    for esc, ms in zip("AB", margins):
        out[esc] = {
            "fits": fits,
            "bays": [
                {"id": f"{esc}{i}", "margin_per_face_mm2": m} for i, m in enumerate(ms)
            ],
            "total_margin_per_face_mm2": sum(ms),
        }
    return out


def scorer_from(table):
    """A stand-in scorer: table[option](needs) -> (fits, margins)."""

    def score(bays, nd, option):
        fits, margins = table[option](nd)
        return fake_result(fits, margins)

    return score


def flat(fits, margins):
    return lambda nd: (fits, margins)


# -- Ranking ---------------------------------------------------------------


def test_worst_bay_ranks_before_total_margin():
    # axial_shared has the larger total but a worse binding bay.
    table = {o: flat(True, [[50, 50], [50, 50]]) for o in bpf.OPTIONS}
    table["axial_shared"] = flat(True, [[10, 900], [900, 900]])
    table["split"] = flat(True, [[60, 60], [60, 60]])
    ranked = pt.rank([], needs(), scorer_from(table))
    assert ranked[0]["option"] == "split"
    assert ranked[-1]["option"] == "axial_shared"
    assert ranked[-1]["binding_bay"] == "A0"


def test_fitting_option_ranks_before_a_larger_non_fitting_one():
    # lateral has larger margins but fails (e.g. width floor or egress).
    table = {o: flat(True, [[5, 5], [5, 5]]) for o in bpf.OPTIONS}
    table["lateral"] = flat(False, [[500, 500], [500, 500]])
    ranked = pt.rank([], needs(), scorer_from(table))
    assert ranked[-1]["option"] == "lateral"
    assert ranked[0]["fits"]


def test_an_esc_that_does_not_fit_makes_the_option_not_fit():
    res = fake_result(True, [[5], [5]])
    res["B"]["fits"] = False
    assert pt.summarize("split", res)["fits"] is False


def test_ties_break_by_total_then_by_name():
    table = {o: flat(True, [[20, 30], [20, 30]]) for o in bpf.OPTIONS}
    table["lateral"] = flat(True, [[20, 40], [20, 40]])
    ranked = pt.rank([], needs(), scorer_from(table))
    assert ranked[0]["option"] == "lateral"
    rest = [r["option"] for r in ranked[1:]]
    assert rest == sorted(rest)


# -- Sensitivity grid ------------------------------------------------------


def test_grid_includes_both_ends_and_nominal():
    g = pt.grid(0.10, 11)
    assert len(g) == 11
    assert g[0] == pytest.approx(0.9)
    assert g[-1] == pytest.approx(1.1)
    assert g[5] == pytest.approx(1.0)


@pytest.mark.parametrize("span,steps", [(-0.1, 11), (1.0, 11), (0.1, 10), (0.1, 1)])
def test_bad_grid_is_refused(span, steps):
    with pytest.raises(bpf.BayListError):
        pt.grid(span, steps)


def test_scaled_needs_scales_only_part_areas_and_leaves_input_alone():
    n = needs()
    before = copy.deepcopy(n)
    s = pt.scaled_needs(n, 1.1, 0.9)
    assert n == before
    assert s["power_need_mm2"] == pytest.approx(before["power_need_mm2"] * 1.1)
    assert s["logic_parts_mm2"] == pytest.approx(before["logic_parts_mm2"] * 0.9)
    assert s["interconnect_loop_mm"] == before["interconnect_loop_mm"]


def _crossing_table(threshold):
    """split wins until logic_parts_mm2 exceeds threshold; then axial_shared wins."""

    def split(nd):
        return True, [[100 - (nd["logic_parts_mm2"] - threshold)], [100]]

    table = {o: flat(True, [[10], [10]]) for o in bpf.OPTIONS}
    table["split"] = split
    table["axial_shared"] = flat(True, [[100], [100]])
    return table


def test_a_rank_flip_inside_the_span_blocks_the_recommendation():
    base = needs()["logic_parts_mm2"]
    # nominal: split 100 + small; at +10 % logic, split drops below axial_shared.
    table = _crossing_table(threshold=base * 1.05)
    res = pt.sensitivity([], needs(), 0.10, 11, scorer_from(table))
    assert res["nominal_top"] == "split"
    assert not res["top_holds_everywhere"]
    assert res["recommendation"] is None
    flips = {p["f_logic"] for p in res["points_where_top_changes"]}
    assert flips and min(flips) > 1.05
    assert all(p["top"] == "axial_shared" for p in res["points_where_top_changes"])


def test_a_flip_outside_the_span_does_not_block_it():
    base = needs()["logic_parts_mm2"]
    table = _crossing_table(threshold=base * 1.25)
    res = pt.sensitivity([], needs(), 0.10, 11, scorer_from(table))
    assert res["top_holds_everywhere"] and res["top_fits_everywhere"]
    assert res["recommendation"] == "split"


def test_top_that_stops_fitting_on_the_grid_is_not_recommended():
    def split(nd):
        ok = nd["power_need_mm2"] <= needs()["power_need_mm2"] * 1.05
        return ok, [[200], [200]]

    table = {o: flat(False, [[-50], [-50]]) for o in bpf.OPTIONS}
    table["split"] = split
    res = pt.sensitivity([], needs(), 0.10, 11, scorer_from(table))
    assert res["nominal_top"] == "split"
    assert res["top_holds_everywhere"]  # still first: every other option fails too
    assert not res["top_fits_everywhere"]
    assert res["recommendation"] is None
    assert {p["f_power"] for p in res["points_where_top_does_not_fit"]} == {
        1.06,
        1.08,
        1.1,
    }


def test_no_option_fitting_gives_no_recommendation():
    table = {o: flat(False, [[-5], [-5]]) for o in bpf.OPTIONS}
    res = pt.sensitivity([], needs(), 0.10, 3, scorer_from(table))
    assert res["recommendation"] is None


# -- Against the real scorer ----------------------------------------------


def test_nominal_ranking_rows_match_the_scorer_directly():
    bays, n = g1_bays(), needs()
    for row in pt.rank(bays, n):
        direct = bpf.score(bays, n, row["option"])
        worst = min(
            b["margin_per_face_mm2"] for e in direct.values() for b in e["bays"]
        )
        assert row["worst_margin_per_face_mm2"] == worst
        assert row["fits"] == all(e["fits"] for e in direct.values())


def test_g1_arithmetic_has_no_recommendation():
    # G1 is INVALID (skin-ray bug); arithmetic only. No option fits ESC B there.
    res = pt.sensitivity(g1_bays(), needs())
    assert res["recommendation"] is None
    assert not any(r["fits"] for r in res["nominal_ranking"])


def test_g1_margins_move_with_the_needs_where_the_model_says_they_should():
    # axial_two charges logic parts to the logic bay: +10 % logic lowers B-logic.
    bays, n = g1_bays(), needs()
    lo = pt.rank(bays, pt.scaled_needs(n, 1.0, 1.0))
    hi = pt.rank(bays, pt.scaled_needs(n, 1.0, 1.1))
    w = {r["option"]: r["worst_margin_per_face_mm2"] for r in lo}
    w_hi = {r["option"]: r["worst_margin_per_face_mm2"] for r in hi}
    assert w_hi["axial_two"] == pytest.approx(
        w["axial_two"] - 0.1 * n["logic_parts_mm2"] / 2, abs=0.2
    )


# -- CLI --------------------------------------------------------------------


def test_cli_refuses_an_invalid_list_without_the_flag(capsys):
    assert pt.main([str(G1)]) == pt.EXIT_INVALID_INPUT
    assert "Gate E" in capsys.readouterr().err


def test_cli_scores_an_invalid_list_with_the_flag_and_labels_it(capsys):
    assert pt.main([str(G1), "--allow-invalid", "--steps", "3"]) == 0
    out = capsys.readouterr().out
    assert "INPUT MARKED INVALID" in out
    assert "Recommendation: none" in out


def test_cli_json_labels_invalid_input(capsys):
    assert pt.main([str(G1), "--allow-invalid", "--steps", "3", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["input_invalid"] is True


def test_cli_accepts_a_valid_list(tmp_path, capsys):
    data = json.loads(G1.read_text())
    del data["_status"]
    f = tmp_path / "bays.json"
    f.write_text(json.dumps(data))
    assert pt.main([str(f), "--steps", "3", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["input_invalid"] is False


def test_cli_refuses_a_bad_list_with_exit_2(tmp_path, capsys):
    f = tmp_path / "bad.json"
    f.write_text("[]")
    assert pt.main([str(f)]) == 2
    assert "refused" in capsys.readouterr().err


def test_cli_esc_filter_scores_one_esc(capsys):
    assert (
        pt.main([str(G1), "--allow-invalid", "--steps", "3", "--json", "--esc", "A"])
        == 0
    )
    res = json.loads(capsys.readouterr().out)
    assert res["esc"] == "A"
    assert {r["binding_bay"][0] for r in res["nominal_ranking"]} == {"A"}


def test_isolator_group_scales_with_logic_parts():
    n = {**needs(), "isolator_group_mm2": 600.0}
    s = pt.scaled_needs(n, 1.0, 1.1)
    assert s["isolator_group_mm2"] == pytest.approx(660.0)
    assert s["isolator_group_mm2"] <= s["logic_parts_mm2"]
    assert n["isolator_group_mm2"] == 600.0


def test_cli_separate_domains_ranks_no_shared_barrier_option(capsys):
    args = [str(G1), "--allow-invalid", "--steps", "3", "--json"]
    assert pt.main([*args, "--separate-domains"]) == 0
    res = json.loads(capsys.readouterr().out)
    ranked = {r["option"] for r in res["nominal_ranking"]}
    assert ranked == set(bpf.available_options(needs(), bpf.SEPARATE_DOMAINS))
    assert not any(o.endswith("_shared") for o in ranked)


def test_isolated_side_scales_with_logic_parts():
    n = {**needs(), "isolated_side_mm2": 100.0}
    assert pt.scaled_needs(n, 1.0, 0.9)["isolated_side_mm2"] == pytest.approx(90.0)
