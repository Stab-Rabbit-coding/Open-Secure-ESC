"""Tests for logic_rail_budget.py (WBS 19.4.u load audit).

Run: python3 -m pytest docs/tools/test_logic_rail_budget.py
"""
# Authored by Claude (Anthropic) 2026-12-05. AI-generated; not human-authored.

import dataclasses
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import logic_rail_budget as lrb

# Every load on the 3V3 net of the 70 A fork netlist (exported 2026-12-05),
# excluding capacitors and connectors.
NET_LOADS = {
    ("U1", "VDD"),
    ("U2", "VCC"),
    ("U3", "VCC"),
    ("U3", "VIO"),
    ("U4", "VCC"),
    ("U5", "VREF"),
    ("U6", "VS"),
    ("U7", "VS"),
    ("U8", "VS"),
} | {(r, "-") for r in ("R6", "R7", "R11", "R12", "R13", "R14")}


def test_every_netlist_load_is_counted_once():
    keys = [(x.ref, x.pin) for x in lrb.loads()]
    assert len(keys) == len(set(keys))
    assert set(keys) == NET_LOADS


def test_totals_from_the_cited_maxima():
    b = lrb.budget()
    # 80 + 15 + 5 + 260 + 230 + 2.5 + 3 x 2.6 + 6 x 0.33
    assert b["total_ma"] == pytest.approx(602.3, abs=0.05)
    assert b["isolator_isopower_ma"] == pytest.approx(490.0)
    assert b["logic_only_ma"] == pytest.approx(112.3, abs=0.05)


def test_one_buck_cannot_carry_the_isolators():
    b = lrb.budget()
    assert not b["total_fits"]
    assert b["logic_only_fits"]
    # even the 0.41 A minimum switch current limit is exceeded
    assert b["total_ma"] > b["buck_ilimit_min_ma"]


def test_the_can_isolator_supply_is_flagged_as_needing_5v():
    assert lrb.budget()["needs_5v"] == ["U3 VCC"]


def test_no_typical_value_hides_as_a_maximum():
    flagged = lrb.budget()["unverified"]
    assert flagged == ["U2 VCC"]
    for x in lrb.loads():
        assert x.source and x.basis
        assert x.max_ma > 0


def test_a_load_over_the_rating_alone_flips_the_verdict():
    # negative control: shrink the isolators to zero and the budget passes
    items = [
        dataclasses.replace(x, max_ma=0.0)
        if x.pin == "VCC" and x.ref in ("U3", "U4")
        else x
        for x in lrb.loads()
    ]
    assert lrb.budget(items)["total_fits"]


def test_cli_json(capsys):
    assert lrb.main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out)["total_fits"] is False


# -- Option 1 (owner 2026-12-06): LMR51410YF to 5 V, TPS7A2033P to 3V3 -------


def test_option1_passes_every_check():
    o = lrb.option1()
    for key in ("buck_ok", "peak_ok", "v5_ok_for_adm3055e", "v5_ok_for_ldo", "ldo_ok"):
        assert o[key], key
    assert o["buck_out_ma"] == pytest.approx(604.3, abs=0.05)
    assert o["ldo_out_ma"] == pytest.approx(112.3, abs=0.05)


def test_option1_ripple_matches_eq8_by_hand():
    # dI = Vout (Vin - Vout) / (Vin L f) = 5 x 20.2 / (25.2 x 10e-6 x 1.1e6)
    assert lrb.option1()["ripple_pp_ma"] == pytest.approx(364.4, abs=0.1)


def test_v5_window_brackets_nominal():
    lo, hi = lrb.v5_window()
    assert lo < 5.0 < hi
    # Table 8-1's 118k / 22.1k gives 5.07 V at VFB = 0.8 V exactly
    assert 0.8 * (1 + 118 / 22.1) == pytest.approx(5.072, abs=0.001)


def test_option1_fails_when_the_isolators_double(monkeypatch):
    # negative control: a 1.2 A load must fail the 1 A buck
    items = [
        dataclasses.replace(x, max_ma=2 * x.max_ma)
        if x.pin == "VCC" and x.ref in ("U3", "U4")
        else x
        for x in lrb.loads()
    ]
    assert not lrb.option1(items)["buck_ok"]


def test_option1_fails_a_divider_that_overshoots_5v5(monkeypatch):
    monkeypatch.setattr(lrb, "RFBT", 140e3)  # about 5.9 V
    o = lrb.option1()
    assert not o["v5_ok_for_adm3055e"]


def test_option1_inductor_74438336100():
    o = lrb.option1()
    assert o["inductor_isat30_ok"]
    assert o["inductor_l_at_limit_ok"]  # 8.5 µH typ x 0.8 = 6.8 µH >= 6.1 µH
    assert o["inductor_l_at_limit_worst_uh"] == pytest.approx(6.8, abs=0.01)
    assert o["inductor_rms_ma"] == pytest.approx(613.4, abs=0.5)
    assert o["inductor_dcr_loss_w"] == pytest.approx(0.121, abs=0.002)


def test_inductor_floor_catches_a_softer_part(monkeypatch):
    # negative control: a part that sags to 7.5 µH typ at the limit fails
    monkeypatch.setattr(lrb, "IND_L_AT_LIMIT_TYP_UH", 7.5)
    assert not lrb.option1()["inductor_l_at_limit_ok"]
