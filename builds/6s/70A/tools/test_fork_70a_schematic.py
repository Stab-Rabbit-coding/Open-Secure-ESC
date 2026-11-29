"""Tests for fork_70a_schematic.py (plan U6 test scenarios).

Each check reads ``kicad-cli`` output (ERC report, exported netlist), never
the drawing: a label that misses its pin raises no parse error
(``docs/solutions/architecture-patterns/schematic-pin-y-sign-when-hand-wiring.md``).

Skipped where kiutils or kicad-cli is not installed (the plain pytest CI
runners have neither; the KiCad ERC/DRC workflow runs ERC on both roots).
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("kiutils")
if shutil.which("kicad-cli") is None:  # pragma: no cover - environment dependent
    pytest.skip("kicad-cli not installed", allow_module_level=True)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
_spec = importlib.util.spec_from_file_location("fork", HERE / "fork_70a_schematic.py")
fork = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fork)

BUILDS = sorted(fork.BUILDS)
INTERCONNECT = json.loads(fork.INTERCONNECT.read_text())
IC_REFS = {INTERCONNECT["logic_ref"], INTERCONNECT["power_ref"]}


def root(build: str, base: Path | None = None) -> Path:
    base = base or REPO / "builds/6s/70A" / build / "kicad"
    return base / f"{fork.BUILDS[build][0]}.kicad_sch"


def netlist(sch: Path, tmp: Path):
    """Return (parts: ref -> (value, footprint, sheet name), nets: name -> sorted nodes)."""
    out = tmp / f"{sch.stem}-{abs(hash(str(sch)))}.net"
    subprocess.run(
        ["kicad-cli", "sch", "export", "netlist", "-o", str(out), str(sch)],
        check=True,
        capture_output=True,
    )
    text = out.read_text()
    parts = {}
    for chunk in text[: text.index("(nets")].split("(comp (ref ")[1:]:
        ref = re.match(r'"([^"]+)"', chunk).group(1)
        value = re.search(r'\(value "([^"]*)"\)', chunk).group(1)
        fp = re.search(r'\(footprint "([^"]*)"\)', chunk)
        sheet = re.search(r'\(sheetpath \(names "([^"]*)"\)', chunk).group(1)
        parts[ref] = (value, fp.group(1) if fp else "", sheet)
    nets = {}
    for chunk in text[text.index("(nets") :].split("(net (code ")[1:]:
        name = re.search(r'\(name "([^"]*)"\)', chunk).group(1)
        nets[name] = sorted(
            re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', chunk)
        )
    return parts, nets


def node_map(nets, rename=lambda n: n):
    return {node: rename(name) for name, nodes in nets.items() for node in nodes}


def board(sheet: str) -> str:
    return "power" if sheet.startswith("/Power board/") else "logic"


@pytest.fixture(scope="module")
def tmp(tmp_path_factory):
    return tmp_path_factory.mktemp("u6")


@pytest.fixture(scope="module")
def committed(tmp):
    return {b: netlist(root(b), tmp) for b in BUILDS}


@pytest.fixture(scope="module")
def partition_p(tmp):
    out = tmp / "partition_p"
    return {
        b: netlist(fork.generate(b, out / b, iso_board="power"), tmp) for b in BUILDS
    }


# ---------------------------------------------------------------- reproducible


@pytest.mark.parametrize("build", BUILDS)
def test_committed_files_equal_generator_output(build, tmp):
    out = tmp / "regen" / build
    fork.generate(build, out)
    committed_dir = root(build).parent
    for f in sorted(out.iterdir()):
        assert f.read_text() == (committed_dir / f.name).read_text(), f.name


def test_generator_refuses_50a_output(monkeypatch):
    monkeypatch.setattr("sys.argv", ["x", "--out", str(REPO / "builds/6s/50A/x")])
    with pytest.raises(SystemExit, match="50A"):
        fork.main()


# ---------------------------------------------------------------- ERC


@pytest.mark.parametrize("build", BUILDS)
def test_erc_zero_errors_zero_warnings(build, tmp):
    rpt = tmp / f"{build}-erc.rpt"
    subprocess.run(
        ["kicad-cli", "sch", "erc", "--severity-all", "-o", str(rpt), str(root(build))],
        check=True,
        capture_output=True,
    )
    assert "ERC messages: 0  Errors 0  Warnings 0" in rpt.read_text()


# ---------------------------------------------------------------- partition move


@pytest.mark.parametrize("build", BUILDS)
def test_moving_isolator_sheets_changes_only_interconnect_pins(
    build, committed, partition_p
):
    def strip(nets):
        return {
            n: [x for x in v if x[0] not in IC_REFS]
            for n, v in nets.items()
            if not re.match(r"unconnected-\(J[67]-", n)
        }

    (_, l_nets), (p_parts, p_nets) = committed[build], partition_p[build]
    assert strip(l_nets) == strip(p_nets)
    changed = {
        pin
        for name in set(l_nets) | set(p_nets)
        for pin in set(l_nets.get(name, [])) ^ set(p_nets.get(name, []))
        if pin[0] in IC_REFS
    }
    p_only = {str(r["pin"]) for r in INTERCONNECT["pins"] if r["partition"] == "P"}
    assert {pin for _ref, pin in changed} == p_only
    assert board(p_parts["U3"][2]) == board(p_parts["U4"][2]) == "power"


@pytest.mark.parametrize("variant", ["L", "P"])
@pytest.mark.parametrize("build", BUILDS)
def test_every_cross_board_net_uses_the_interconnect(
    build, variant, committed, partition_p
):
    parts, nets = (committed if variant == "L" else partition_p)[build]
    ic_by_net = {r["net"]: str(r["pin"]) for r in INTERCONNECT["pins"]}
    for name, nodes in nets.items():
        boards = {board(parts[ref][2]) for ref, _ in nodes if ref not in IC_REFS}
        ic_pins = {(ref, pin) for ref, pin in nodes if ref in IC_REFS}
        if len(boards) == 2:
            pin = ic_by_net[name]
            assert ic_pins == {(r, pin) for r in IC_REFS}, name
        elif ic_pins:
            assert name.startswith("unconnected-"), (
                f"{name} crosses the interconnect but stays on one board"
            )


def test_interconnect_symbol_pin_names_equal_interface():
    spec = json.loads((REPO / "symbols/specs/OSE70_INTERCONNECT_24.json").read_text())
    assert [(p["num"], p["name"]) for p in spec["pins"]] == [
        (str(r["pin"]), r["net"]) for r in INTERCONNECT["pins"]
    ]


# ---------------------------------------------------------------- parent delta and U3 table


@pytest.mark.parametrize("build", BUILDS)
def test_netlist_delta_from_parent_is_exactly_the_70a_delta(build, committed, tmp):
    parent_parts, parent_nets = netlist(fork.PARENT_SCH, tmp)
    parts, nets = committed[build]

    def pren(n):
        return fork.rename(n) or "NC"

    old = node_map(parent_nets, pren)
    new = node_map(nets, lambda n: "NC" if n.startswith("unconnected-") else n)
    added = {
        "Q7",
        "Q8",
        "Q9",
        "Q10",
        "Q11",
        "Q12",
        "C19",
        "C20",
        "C21",
        "C22",
        "C23",
        "C24",
        "C25",
        "C26",
        "C27",
        "W1",
        "W2",
        "W3",
        "W4",
        "W5",
        "J6",
        "J7",
    }
    assert set(parts) - set(parent_parts) == added
    assert set(parent_parts) - set(parts) == set()
    ina = {"U6", "U7", "U8"}
    diffs = {
        n
        for n in set(old) | set(new)
        if old.get(n) != new.get(n) and n[0] not in added | ina
    }
    assert diffs == {
        ("C7", "1"),
        ("U5", "24"),
    }  # DRV8353S VREF tied to 3V3 ([21] §7.3 p. 11)
    assert new[("U5", "24")] == "3V3"
    # INA240 D -> PW: same function on the same net, by pin name ([22] Table 6-1)
    d_to_pw = {
        "1": "3",
        "8": "2",
        "3": "6",
        "4": "1",
        "5": "8",
        "7": "7",
        "6": "5",
        "2": "4",
    }
    for ref in ina:
        for d, pw in d_to_pw.items():
            assert old[(ref, d)] == new[(ref, pw)], (ref, d, pw)
    # Logic side unchanged: every MCU, secure-element and interface pin
    for node, net in old.items():
        if node[0] in {"U1", "U2", "U3", "U4", "J1", "J2", "J3"}:
            assert new[node] == net, node


@pytest.mark.parametrize("build", BUILDS)
def test_power_stage_matches_u3_design_table(build, committed):
    parts, nets = committed[build]
    new = node_map(nets)
    fets = sorted(r for r, (v, _f, _s) in parts.items() if v == "TPHR8504PL")
    assert len(fets) == 12
    for n in range(1, 7):  # two FETs per position, one gate output
        for pin in map(str, range(1, 9)):
            assert new[(f"Q{n}", pin)] == new[(f"Q{n + 6}", pin)]
    for ref in ("U6", "U7", "U8"):
        assert parts[ref][:2] == (
            "INA240A1PWR",
            "Open_Secure_ESC:TI_PW0008A_TSSOP-8_4.4x3mm_P0.65mm",
        )
    for ref in ("R1", "R2", "R3"):
        assert parts[ref][:2] == (
            "0.5mOhm",
            "Open_Secure_ESC:Vishay_WSLP2512_0m5_6.35x3.18mm",
        )
    kemet = [
        r
        for r, (_v, f, _s) in parts.items()
        if f == "Open_Secure_ESC:KEMET_C1210_3225Metric_DensityB"
    ]
    assert len(kemet) == 6 and all(
        new[(r, "1")] == "VM" and new[(r, "2")] == "GND" for r in kemet
    )
    assert parts["C5"][0] == "47nF/50V"
    assert {new[(f"W{n}", "1")] for n in range(1, 6)} == {
        "PH_A",
        "PH_B",
        "PH_C",
        "VM",
        "GND",
    }
    for n in range(1, 6):  # each bar land's one pad takes its run's net (no DRC island)
        assert parts[f"W{n}"][:2] == (
            "C110_BAR_1p3x1",
            "Open_Secure_ESC:Belden8013_WireLand_1.9x22mm",
        )
        assert board(parts[f"W{n}"][2]) == "power"


@pytest.mark.parametrize("build", BUILDS)
def test_isolator_sheets_hold_isolator_barrier_and_connector(build, committed):
    parts, _ = committed[build]
    for refs, name in (
        (fork.ISO_CAN, "CAN-FD isolated interface"),
        (fork.ISO_RS485, "RS-485 isolated interface"),
    ):
        sheets = {parts[r][2] for r in refs}
        assert sheets == {f"/Logic board/{name}/"}
