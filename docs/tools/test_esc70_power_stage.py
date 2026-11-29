"""Tests for docs/tools/esc70_power_stage.py (plan U3 test scenarios)."""

import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import esc70_power_stage as ps

FSW = 24e3


# ── Current sense: the U3 ADC scenario ─────────────────────────────────────
def test_chosen_gain_is_a1_and_fits_70a_with_headroom():
    s = ps.choose_gain(70.0)
    assert s.part == "INA240A1"
    assert s.fits
    assert s.v_out_swing == pytest.approx(0.700)
    assert s.headroom >= 1.25
    ref = ps.VS_V / 2
    for v in (ref + s.v_out_swing, ref - s.v_out_swing):
        assert ps.OUT_LO_MARGIN_V <= v <= ps.VS_V - ps.OUT_HI_MARGIN_V


@pytest.mark.parametrize("gain", [50, 100, 200])
def test_higher_gains_leave_the_linear_range_at_70a(gain):
    assert not ps.sense(gain, 70.0).fits


def test_linear_limit_is_the_tighter_rail():
    # REF 1.65 V: 3.1 - 1.65 = 1.45 V upward, 1.65 - 0.05 = 1.60 V downward.
    assert ps.sense(20, 70.0).v_out_limit == pytest.approx(1.45)
    assert ps.sense(20, 70.0).linear_full_scale_a == pytest.approx(145.0)


def test_adc_resolution_a1():
    assert ps.sense(20, 70.0).amps_per_lsb == pytest.approx(3.3 / 4096 / 0.01)


def test_50a_parent_gain_200_saturates_far_below_50a():
    # Finding carried to TODO: 1 mOhm x 200 V/V is linear to 7.25 A only.
    lim = ps.sense(200, 50.0).v_out_limit
    assert lim / (1e-3 * 200) == pytest.approx(7.25)


def test_no_gain_covers_an_impossible_headroom():
    with pytest.raises(ValueError, match="no INA240 gain"):
        ps.choose_gain(70.0, min_headroom=10.0)


# ── Loss: the U3 loss scenario ─────────────────────────────────────────────
def test_harness_figure_reproduced_at_70a():
    assert ps.harness_total(70.0) == pytest.approx(42.6, abs=0.05)


def test_difference_from_harness_is_fully_explained():
    x = ps.loss("r", 70.0, FSW)
    i = 70.0
    k = (i / 50.0) ** 2
    harness_fets = 12 * (i / 2) ** 2 * ps.rds_hot()
    removed = (
        (harness_fets - x.conduction_w)  # 6 positions -> 2 conducting
        + (ps.HARNESS_P_POUR_50A * k - x.pour_w)  # 3 pours -> 2 carrying I
        + ps.HARNESS_P_GAP_50A * k  # gap fill removed by layout rule
    )
    added = x.switching_w + x.qoss_w + x.qrr_w + x.dead_time_w + x.shunt_w
    assert x.harness_w - removed + added == pytest.approx(x.total_w)
    assert harness_fets == pytest.approx(3 * x.conduction_w)
    assert ps.HARNESS_P_POUR_50A * k == pytest.approx(1.5 * x.pour_w, rel=2e-3)


def test_loss_totals_per_case_in_w():
    totals = {k: ps.loss(k, v, FSW).total_w for k, v in ps.CASES.items()}
    assert totals["sustained 57.0 A (R3, motor max)"] == pytest.approx(16.77, abs=0.01)
    assert totals["motor 60 A for 10 s (R3)"] == pytest.approx(18.39, abs=0.01)
    assert totals["rating 70 A (R1)"] == pytest.approx(24.35, abs=0.01)
    vals = [totals[k] for k in ps.CASES]
    assert vals == sorted(vals)


def test_loss_terms_sum_to_total():
    x = ps.loss("r", 60.0, FSW)
    parts = (
        x.conduction_w,
        x.switching_w,
        x.qoss_w,
        x.qrr_w,
        x.dead_time_w,
        x.shunt_w,
        x.pour_w,
    )
    assert all(p > 0 for p in parts)
    assert sum(parts) == pytest.approx(x.total_w)


def test_shunt_within_rating_at_70a():
    x = ps.loss("r", 70.0, FSW)
    assert x.shunt_each_max_w == pytest.approx(2.45)
    assert x.shunt_each_max_w < ps.SHUNT_P_RATED_W


def test_switching_terms_scale_with_fsw():
    a = ps.loss("r", 60.0, 24e3)
    b = ps.loss("r", 60.0, 48e3)
    assert b.switching_w == pytest.approx(2 * a.switching_w)
    assert b.conduction_w == pytest.approx(a.conduction_w)


# ── Gate drive ─────────────────────────────────────────────────────────────
def test_edges_and_dead_time():
    t_r, t_f = ps.switching_times()
    assert t_r == pytest.approx(46e-9 / 0.45)
    assert t_f == pytest.approx(46e-9 / 0.90)
    assert ps.T_DEAD_S > t_f


def test_vcp_ceiling_above_default_fsw():
    assert ps.vcp_fsw_ceiling() == pytest.approx(25e-3 / (3 * 2 * 103e-9))
    assert ps.vcp_fsw_ceiling() > FSW


def test_rds_hot():
    assert ps.rds_hot() == pytest.approx(0.85e-3 * 1.65)
    assert ps.position_r() == pytest.approx(ps.rds_hot() / 2)


# ── Copper: the U3 cross-section scenario ──────────────────────────────────
def test_copper_golden_50a_returns_the_50a_pour():
    c = ps.copper(50.0)
    assert c["width_2oz_mm"] == pytest.approx(7.5)
    assert c["area_mm2"] == pytest.approx(7.5 * 2 * ps.OZ_MM)


@pytest.mark.parametrize("i, w", [(57, 8.55), (60, 9.00), (70, 10.50)])
def test_copper_per_case(i, w):
    assert ps.copper(i)["width_2oz_mm"] == pytest.approx(w, abs=0.005)


# ── Refusals ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("bad", [0, -1, True, "70", None, float("nan"), float("inf")])
def test_refuses_bad_current(bad):
    with pytest.raises(ValueError):
        ps.loss("r", bad, FSW)
    with pytest.raises(ValueError):
        ps.copper(bad)
    with pytest.raises(ValueError):
        ps.sense(20, bad)
    with pytest.raises(ValueError):
        ps.harness_total(bad)


@pytest.mark.parametrize("bad", [0, -24e3, False, float("nan"), float("inf")])
def test_refuses_bad_fsw(bad):
    with pytest.raises(ValueError):
        ps.loss("r", 60.0, bad)


# ── CLI ────────────────────────────────────────────────────────────────────
def test_cli_text(capsys):
    assert ps.main([]) == 0
    out = capsys.readouterr().out
    assert "chosen: INA240A1" in out
    assert "NOT an IPC-2152 result" in out


def test_cli_json(capsys):
    assert ps.main(["--json", "--fsw-khz", "20"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["fsw_hz"] == 20e3
    assert len(r["loss"]) == len(ps.CASES)


def test_cli_refuses_zero_fsw(capsys):
    assert ps.main(["--fsw-khz", "0"]) == 2
    assert "fsw_khz" in capsys.readouterr().err


def test_choose_gain_takes_the_highest_gain_that_fits():
    # At 10 A every gain covers 1.25x; the highest (best resolution) wins.
    assert ps.choose_gain(10.0).part == "INA240A4"
    assert ps.choose_gain(30.0).part == "INA240A2"


def test_unlisted_gain_is_refused():
    with pytest.raises(ValueError, match="gain must be one of"):
        ps.sense(25, 70.0)


@pytest.mark.parametrize("bad", [0, -1, 0.5, float("nan")])
def test_choose_gain_refuses_headroom_below_one(bad):
    with pytest.raises(ValueError):
        ps.choose_gain(70.0, min_headroom=bad)


def test_choose_gain_never_returns_a_saturating_gain():
    assert ps.choose_gain(70.0, min_headroom=1.0).fits


def test_decomposition_rows_match_the_readme_at_70a():
    x = ps.loss("r", 70.0, FSW)
    k = (70.0 / 50.0) ** 2
    harness_fets = 12 * 35.0**2 * ps.rds_hot()
    assert harness_fets - x.conduction_w == pytest.approx(13.74, abs=0.01)
    assert ps.HARNESS_P_POUR_50A * k - x.pour_w == pytest.approx(4.36, abs=0.01)
    assert ps.HARNESS_P_GAP_50A * k == pytest.approx(8.92, abs=0.01)
    extra = x.switching_w + x.qoss_w + x.qrr_w + x.dead_time_w
    assert extra == pytest.approx(3.86, abs=0.01)
    assert x.shunt_w == pytest.approx(4.90, abs=0.01)
    assert x.total_w - x.harness_w == pytest.approx(-18.26, abs=0.01)


def test_57a_total_pinned():
    assert ps.loss("r", 57.0, FSW).total_w == pytest.approx(16.77, abs=0.01)


def test_cli_warns_above_gate_supply_ceiling(capsys):
    assert ps.main(["--fsw-khz", "48"]) == 0
    assert "exceeds the 3-position gate-supply" in capsys.readouterr().err


def test_cli_refuses_nan_fsw(capsys):
    assert ps.main(["--fsw-khz", "nan"]) == 2


# ── Soldered bar option ────────────────────────────────────────────────────
def test_bar_resistance_1x1_22mm():
    # rho(85 C) = 1.68e-8 x (1 + 0.00393 x 65); 22 mm over 1 mm^2.
    rho = 1.68e-8 * (1 + 0.00393 * 65)
    assert ps.bar_resistance(1.0, 1.0, 22.0) == pytest.approx(rho * 0.022 / 1e-6)
    assert ps.bar_resistance(1.0, 1.0, 22.0) == pytest.approx(0.464e-3, abs=1e-6)


def test_bar_in_parallel_with_10p5mm_pour():
    r = ps.phase_path(10.5, 1.0, 1.0)
    assert r == pytest.approx(0.268e-3, abs=1e-6)
    assert 70.0**2 * r == pytest.approx(1.31, abs=0.01)
    assert r < ps.phase_path(10.5, None, None)


def test_bar_table_rows():
    rows = ps.bar_table()
    assert len(rows) == 8
    assert all(r["r_ohm"] > 0 for r in rows)
    pour_only = [r for r in rows if r["bar_w_mm"] == 0]
    assert len(pour_only) == 2


@pytest.mark.parametrize("bad", [0, -1, True, float("nan")])
def test_bar_refuses_bad_geometry(bad):
    with pytest.raises(ValueError):
        ps.bar_resistance(bad, 1.0, 22.0)


def test_bar_on_its_own_land_matches_the_area_model():
    import esc70_bar_area as ba

    assert ps.BAR_LAND_OVERHANG_MM == ba.LAND_OVERHANG_MM
    land = [r for r in ps.bar_table() if r["pour_w_mm"] == pytest.approx(1.6)]
    assert len(land) == 1
    assert land[0]["w_at_70a"] == pytest.approx(2.05, abs=0.01)
    two = [r for r in ps.bar_table() if r["pour_w_mm"] == pytest.approx(2.6)]
    assert two[0]["w_at_70a"] == pytest.approx(1.04, abs=0.01)


def test_phase_path_needs_both_bar_dimensions():
    with pytest.raises(ValueError, match="both"):
        ps.phase_path(10.5, 1.0, None)


def test_wire_on_land_belden_8013():
    # 13.5 ohm/km x 22 mm at 85 C, in parallel with a 1.9 mm 2 oz land.
    r_w = 13.5e-3 * 0.022 * (1 + 0.00393 * 65)
    assert ps.wire_resistance(22.0) == pytest.approx(r_w)
    assert ps.wire_resistance(22.0) == pytest.approx(3.729e-4, abs=1e-7)
    assert ps.wire_on_land() == pytest.approx(3.371e-4, abs=1e-7)
    r = ps.wire_on_land()
    assert r < r_w
    assert 70.0**2 * r == pytest.approx(1.65, abs=0.01)
