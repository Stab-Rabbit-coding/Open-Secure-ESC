"""Tests for docs/tools/esc70_bar_area.py."""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import esc70_bar_area as ba


def test_harness_need_reproduced():
    # Issue 23: "The power need is 3,041 mm2 both faces".
    assert ba.power_need(ba.HARNESS_RUN_W_MM) == pytest.approx(3041.4, abs=0.1)


@pytest.mark.parametrize(
    "name, need",
    [
        ("Saturn [70] pour-only, split over both faces", 3693.9),
        ("1 x 1 mm bars", 2373.9),
        ("2 x 1 mm bars", 2448.9),
        ("16 AWG round wire (Belden 8013, chosen)", 2396.4),
        ("copper runs removed entirely (bound)", 2253.9),
    ],
)
def test_scenario_needs(name, need):
    assert ba.scenarios()[name] == pytest.approx(need, abs=0.1)


def test_bar_saving_against_harness():
    s = ba.scenarios()
    assert s["harness 10.5 mm pour runs"] - s["1 x 1 mm bars"] == pytest.approx(
        667.5, abs=0.1
    )


def test_single_bay_fails_even_without_copper_runs():
    sb = ba.single_bay(ba.scenarios()["copper runs removed entirely (bound)"])
    assert sb["avail_mm2"] == pytest.approx(2880.0)
    assert sb["margin_mm2"] == pytest.approx(-413.3, abs=0.1)
    assert sb["margin_mm2"] < 0


def test_barrier_charged_on_both_faces():
    sb = ba.single_bay(1000.0)
    assert sb["need_mm2"] == pytest.approx(
        1000.0 + ba.LOGIC_NEED_MM2 + 10.36 * 14.0 * 2
    )


@pytest.mark.parametrize("bad", [0, -1, True, float("nan"), float("inf"), "2"])
def test_refuses_bad_inputs(bad):
    with pytest.raises(ValueError):
        ba.power_need(bad)
    with pytest.raises(ValueError):
        ba.bar_land(bad)
    with pytest.raises(ValueError):
        ba.single_bay(bad)


@pytest.mark.parametrize("bad", [0, -2, True, 2.5])
def test_refuses_bad_run_count(bad):
    with pytest.raises(ValueError):
        ba.power_need(10.0, runs=bad)


def test_main_prints(capsys):
    assert ba.main() == 0
    assert "UNVERIFIED" in capsys.readouterr().out


def test_chosen_wire_one_bay_margin_pinned():
    sb = ba.single_bay(ba.scenarios()["16 AWG round wire (Belden 8013, chosen)"])
    assert sb["margin_mm2"] == pytest.approx(-555.8, abs=0.1)
    assert sb["margin_mm2"] < 0


def test_constants_match_the_loss_model():
    import esc70_power_stage as ps

    assert ba.WIRE_D_MM == ps.WIRE_D_MM
    assert ba.LAND_OVERHANG_MM == ps.BAR_LAND_OVERHANG_MM
