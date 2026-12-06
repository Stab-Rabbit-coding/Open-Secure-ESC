"""Tests for mutation_audit.py: the auditor shall be able to report a survivor.

Run: python3 -m pytest docs/tools/test_mutation_audit.py
"""
# Authored by Claude (Anthropic) 2026-12-05. AI-generated; not human-authored.

import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mutation_audit as ma

TARGET = "partition_trade.py"
TESTS = ["test_partition_trade.py"]


def write(tmp_path, mutations, tests=TESTS):
    f = tmp_path / "m.json"
    f.write_text(json.dumps({"target": TARGET, "tests": tests, "mutations": mutations}))
    return f


def test_a_harmless_mutation_is_reported_as_survived(tmp_path, capsys):
    # A comment change cannot fail any test; the auditor shall say SURVIVED.
    f = write(
        tmp_path,
        [{"id": "comment", "old": "AREA_KEYS = (", "new": "AREA_KEYS = (  # x\n   "}],
    )
    assert ma.main([str(f)]) == 1
    assert "SURVIVED comment" in capsys.readouterr().out


def test_a_real_fault_is_reported_as_killed(tmp_path, capsys):
    f = write(
        tmp_path,
        [{"id": "any", "old": '"fits": all(r["fits"]', "new": '"fits": any(r["fits"]'}],
    )
    assert ma.main([str(f)]) == 0
    assert "KILLED   any" in capsys.readouterr().out


def test_a_red_control_voids_the_audit(tmp_path, capsys):
    f = write(
        tmp_path,
        [{"id": "any", "old": '"fits": all(r["fits"]', "new": '"fits": any(r["fits"]'}],
        tests=["test_no_such_file.py"],
    )
    assert ma.main([str(f)]) == 2
    assert "CONTROL FAILED" in capsys.readouterr().err


@pytest.mark.parametrize(
    "mutations,match",
    [
        ([{"id": "x", "old": "no such text anywhere", "new": "y"}], "occurs 0 times"),
        ([{"id": "x", "old": "return", "new": "yield"}], "not once"),
        ([{"id": "x", "old": "AREA_KEYS", "new": "AREA_KEYS"}], "the same"),
        (
            [
                {"id": "x", "old": "AREA_KEYS = (", "new": "A = ("},
                {
                    "id": "x",
                    "old": "EXIT_INVALID_INPUT = 3",
                    "new": "EXIT_INVALID_INPUT = 4",
                },
            ],
            "unique id",
        ),
        ([], "no mutations"),
    ],
)
def test_bad_mutation_files_are_refused(tmp_path, mutations, match):
    with pytest.raises(ma.MutationFileError, match=match):
        ma.load(write(tmp_path, mutations))


def test_the_repository_copy_is_never_written(tmp_path):
    before = (HERE / TARGET).read_text()
    f = write(
        tmp_path,
        [{"id": "any", "old": '"fits": all(r["fits"]', "new": '"fits": any(r["fits"]'}],
    )
    ma.main([str(f)])
    assert (HERE / TARGET).read_text() == before


@pytest.mark.parametrize("name", ["bay_partition_fit.json", "partition_trade.json"])
def test_committed_mutation_files_load(name):
    spec = ma.load(HERE / "mutations" / name)
    assert len(spec["mutations"]) >= 10
