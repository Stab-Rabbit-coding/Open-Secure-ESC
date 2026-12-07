"""Tests for the creepage-safe SOIC-20W land (plan U10).

Literals come from R4 ([9] Table 6) and the RW-20 drawing [79], not from the
generator.
"""
# Authored by Claude (Anthropic) 2026-12-06. AI-generated; not human-authored.

import pathlib

import pytest

kiutils = pytest.importorskip("kiutils")
from kiutils.footprint import Footprint

PRETTY = (
    pathlib.Path(__file__).resolve().parents[1]
    / "footprints"
    / "Open_Secure_ESC.pretty"
)
FP = PRETTY / "SOIC-20W_7.5x12.8mm_P1.27mm_Creep7.6.kicad_mod"
R4_MM = 7.5  # [9] Table 6
HEEL_WORST_MM = 10.00 / 2 - 1.27  # [79]: min span, longest foot -> innermost heel
HEEL_OVERHANG_MAX_MM = 0.1  # accepted at that tolerance corner (generator docstring)
TOE_MM = 10.65 / 2  # [79]: outermost toe


def pads():
    return [p for p in Footprint.from_file(str(FP)).pads if p.type == "smd"]


def test_twenty_pads_numbered_1_to_20():
    assert sorted(int(p.number) for p in pads()) == list(range(1, 21))


def test_pad_gap_across_the_barrier_meets_r4():
    inner = min(abs(p.position.X) - p.size.X / 2 for p in pads())
    assert 2 * inner >= R4_MM


def test_pads_cover_the_toe_and_the_heel_to_within_the_accepted_overhang():
    for p in pads():
        x = abs(p.position.X)
        assert x - p.size.X / 2 - HEEL_WORST_MM <= HEEL_OVERHANG_MAX_MM
        assert x + p.size.X / 2 >= TOE_MM


def test_pin_pitch_and_sides_match_the_stock_header_order():
    ps = {int(p.number): p for p in pads()}
    assert ps[1].position.X < 0 and ps[20].position.X > 0
    assert ps[2].position.Y - ps[1].position.Y == pytest.approx(1.27)
