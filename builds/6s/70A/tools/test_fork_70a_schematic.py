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
# WBS 19.4.u option 1 (owner 2026-12-06): logic supply and isolator decoupling.
SUPPLY = {"U9", "U10", "L1", "R15", "R16"} | {f"C{n}" for n in range(28, 34)}
ISO_DECOUPLING = {f"C{n}" for n in range(34, 42)}
TO_5V = {("U3", "3"), ("U4", "2"), ("U4", "8")}  # isoPower VCC ([10] p. 15)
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
def partition_l(tmp):
    out = tmp / "partition_l"
    return {
        b: netlist(fork.generate(b, out / b, iso_board="logic"), tmp) for b in BUILDS
    }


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
    assert {f.name for f in out.iterdir()} == {f.name for f in committed_dir.iterdir()}
    for f in sorted(out.iterdir()):
        text = f.read_text()
        if f.name.endswith(
            "-lib-table"
        ):  # library root differs only by output location
            text = text.replace(fork.lib_root(out), fork.lib_root(committed_dir))
        assert text == (committed_dir / f.name).read_text(), f.name


def test_generator_refuses_output_open_in_kicad(monkeypatch, tmp_path):
    build = BUILDS[0]
    (tmp_path / build).mkdir()
    (tmp_path / build / "power.kicad_sch.lck").write_text("")
    monkeypatch.setattr("sys.argv", ["x", "--out", str(tmp_path), "--build", build])
    with pytest.raises(SystemExit, match="lock"):
        fork.main()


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
    build, partition_l, partition_p
):
    def strip(nets):
        return {
            n: [x for x in v if x[0] not in IC_REFS]
            for n, v in nets.items()
            if not re.match(r"unconnected-\(J[67]-", n)
        }

    (_, l_nets), (p_parts, p_nets) = partition_l[build], partition_p[build]
    assert strip(l_nets) == strip(p_nets)
    changed = {
        pin
        for name in set(l_nets) | set(p_nets)
        for pin in set(l_nets.get(name, [])) ^ set(p_nets.get(name, []))
        if pin[0] in IC_REFS
    }
    # P pins carry only with partition P; L pins (5V, WBS 19.4.u) only with L
    p_only = {
        str(r["pin"]) for r in INTERCONNECT["pins"] if r["partition"] in ("P", "L")
    }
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
    added = (
        {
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
        | SUPPLY
        | ISO_DECOUPLING
    )
    assert set(parts) - set(parent_parts) == added
    removed = {"R4", "R5"}  # VREF_MID divider (owner, TODO 19.4.z)
    assert set(parent_parts) - set(parts) == removed
    ina = {"U6", "U7", "U8"}
    diffs = {
        n
        for n in set(old) | set(new)
        if old.get(n) != new.get(n) and n[0] not in added | ina | removed
    }
    assert (
        diffs
        == {
            ("C7", "1"),  # DRV8353S VREF tied to 3V3 ([21] §7.3 p. 11)
            ("U5", "24"),
            ("R9", "1"),  # ENABLE pull-up -> pull-down (owner, TODO 19.4.w)
            ("U1", "11"),  # pads absent from the parent's 28-pin U1 symbol
            ("U1", "26"),
            ("U1", "30"),
            ("U1", "31"),
            ("U1", "33"),
        }
        | TO_5V
    )
    assert all(new[n] == "5V" and old[n] == "3V3" for n in TO_5V)
    assert new[("U5", "24")] == "3V3"
    # Owner 2026-11-29, TODO 19.4.w: MCU drives ENABLE, reads nFAULT; EP to GND
    assert new[("U1", "11")] == new[("U5", "31")] == "DRV_ENABLE"
    assert new[("U1", "31")] == new[("U5", "26")] == "DRV_nFAULT"
    assert new[("R9", "1")] == new[("U1", "33")] == "GND"
    assert new[("U1", "26")] == new[("U1", "30")] == "NC"  # spare PA22, PA26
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
            if d in ("3", "7"):  # REF2, REF1: midsupply connection, below
                continue
            assert old[(ref, d)] == new[(ref, pw)], (ref, d, pw)
        # Owner 2026-11-30, TODO 19.4.z: REF1 to GND, REF2 to VS ([22] §8.4.3.2
        # p. 14, §9.2.1.2 p. 20), replacing the parent's shared R4/R5 divider.
        assert old[(ref, "7")] == old[(ref, "3")] == "VREF_MID"
        assert new[(ref, "7")] == "GND", ref  # PW pin 7 = REF1
        assert new[(ref, "6")] == "3V3", ref  # PW pin 6 = REF2
    assert "VREF_MID" not in set(new.values())
    # Logic side unchanged: every MCU, secure-element and interface pin
    for node, net in old.items():
        if node[0] in {"U1", "U2", "U3", "U4", "J1", "J2", "J3"} and node not in TO_5V:
            assert new[node] == net, node


D_TO_PW = {
    "1": "3",
    "8": "2",
    "3": "6",
    "4": "1",
    "5": "8",
    "7": "7",
    "6": "5",
    "2": "4",
}


def test_net_rename_is_injective_and_collision_free(tmp):
    _, parent_nets = netlist(fork.PARENT_SCH, tmp)
    targets = list(fork.NET_RENAME.values())
    assert len(targets) == len(set(targets))
    assert not set(targets) & set(parent_nets)
    assert set(fork.NET_RENAME) <= set(parent_nets)


@pytest.mark.parametrize("build", BUILDS)
def test_parent_net_partition_is_preserved(build, committed, tmp):
    """Compare node groupings, not names: a rename that merges or splits nets fails here."""
    _, parent_nets = netlist(fork.PARENT_SCH, tmp)
    _, nets = committed[build]
    new = node_map(nets)
    intended_merge = {"Net-(U5-VREF)": "3V3"}  # [21] §7.3 p. 11, TODO 19.4.s

    def moved(node):
        ref, pin = node
        return (ref, D_TO_PW[pin]) if ref in {"U6", "U7", "U8"} else node

    # R9 pin 1 leaves 3V3 for GND (ENABLE pull-down, owner, TODO 19.4.w)
    assert new[("R9", "1")] == "GND"
    # VREF_MID is split on purpose: REF1 to GND, REF2 to 3V3, R4/R5 removed
    # (owner, TODO 19.4.z). The delta test pins each node; skip it here.
    removed = {"R4", "R5"}
    assert not {n for n in new if n[0] in removed}
    # U3/U4 isoPower VCC leave 3V3 for 5V (WBS 19.4.u option 1, 19.4.aa)
    assert all(new[n] == "5V" for n in TO_5V)
    image = {}
    for name, nodes in parent_nets.items():
        if name == "VREF_MID":
            continue
        nodes = [
            n
            for n in nodes
            if n != ("R9", "1") and n[0] not in removed and n not in TO_5V
        ]
        names = {new[moved(n)] for n in nodes}
        assert len(names) == 1, f"parent net {name} split into {names}"
        image[name] = names.pop()
        if name.startswith("unconnected-"):
            assert image[name].startswith("unconnected-"), name
    for name, target in intended_merge.items():
        assert image.pop(name) == target
    connected = [v for k, v in image.items() if not k.startswith("unconnected-")]
    assert len(connected) == len(set(connected)), "two parent nets merged"


@pytest.mark.parametrize("build", BUILDS)
def test_partition_p_erc_zero_errors_zero_warnings(build, tmp):
    sch = fork.generate(build, tmp / "erc_p" / build, iso_board="power")
    rpt = tmp / f"{build}-erc-p.rpt"
    subprocess.run(
        ["kicad-cli", "sch", "erc", "--severity-all", "-o", str(rpt), str(sch)],
        check=True,
        capture_output=True,
    )
    assert "ERC messages: 0  Errors 0  Warnings 0" in rpt.read_text()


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
    assert (new[("C5", "1")], new[("C5", "2")]) == (
        "DRV_CPH",
        "DRV_CPL",
    )  # CSW, [21] Table 21
    assert (new[("C24", "1")], new[("C24", "2")]) == ("VM", "GND")  # CVM1
    for ref, ina in (("C25", "U6"), ("C26", "U7"), ("C27", "U8")):  # [22] §10.1
        assert (
            (new[(ref, "1")], new[(ref, "2")])
            == (new[(ina, "5")], new[(ina, "4")])
            == ("3V3", "GND")
        )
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
        side = "Power" if fork.GATE_P_ISO_BOARD[build] == "power" else "Logic"
        assert sheets == {f"/{side} board/{name}/"}


def test_committed_partition_follows_gate_p(committed):
    for build, side in fork.GATE_P_ISO_BOARD.items():
        parts, _ = committed[build]
        assert board(parts["U3"][2]) == board(parts["U4"][2]) == side


# ------------------------------------------------------------ retired MCU text


@pytest.mark.parametrize("build", BUILDS)
def test_no_retired_mcu_text_in_generated_sheets(build):
    """The parent caches S32K144-era text in U2's Description and in the C3,
    C4 and R7 notes. The fork replaces it (owner, 2026-11-30); a sheet that
    names the S32K144 or its CSEc again has lost an override."""
    for f in root(build).parent.glob("*.kicad_sch"):
        text = f.read_text()
        assert "S32K" not in text, f.name
        assert "CSEc" not in text, f.name


def test_u2_description_comes_from_the_library():
    assert "OPTIGA_TRUST_M:OPTIGA_TRUST_M" in fork.FROM_LIBRARY
    assert set(fork.NOTE_OVERRIDES) == {"C3", "C4", "R7"}


# ------------------------------------------------------------ logic supply (WBS 19.4.u)


@pytest.mark.parametrize("build", BUILDS)
def test_logic_supply_sheet_nets(build, committed):
    parts, nets = committed[build]
    node = node_map(nets)
    for ref in SUPPLY:
        assert parts[ref][2] == "/Power board/Logic supply/", ref
    # LMR51410 [75] Table 5-1 p. 3; EN tied to VIN (README §6.7)
    assert node[("U9", "5")] == node[("U9", "4")] == "VM"
    assert node[("U9", "2")] == "GND"
    assert {node[("U9", "6")], node[("L1", "1")]} == {"BUCK_SW"}
    assert node[("L1", "2")] == "5V"
    # Feedback 118k over 22.1k ([75] Table 8-1 p. 15): 0.8 V x (1 + 118/22.1)
    assert parts["R15"][0].startswith("118k") and parts["R16"][0].startswith("22.1k")
    assert {node[("R15", "1")], node[("R15", "2")]} == {"5V", "BUCK_FB"}
    assert {node[("R16", "1")], node[("R16", "2")]} == {"BUCK_FB", "GND"}
    assert node[("U9", "3")] == "BUCK_FB"
    assert {node[("C30", "1")], node[("C30", "2")]} == {"BUCK_CB", "BUCK_SW"}
    # TPS7A20 X2SON [76] p. 4: IN 4, EN 3, OUT 1, GND 2, EP 5 to GND
    assert node[("U10", "4")] == node[("U10", "3")] == "5V"
    assert node[("U10", "1")] == "3V3"
    assert node[("U10", "2")] == node[("U10", "5")] == "GND"
    assert parts["U9"][0] == "LMR51410YFDBVR"
    assert parts["U10"][0] == "TPS7A2033PDQNR"


@pytest.mark.parametrize("build", BUILDS)
def test_isolator_supply_pins_have_local_decoupling(build, committed):
    """[10] p. 15: U3 VCC 0.1 + 10 uF, VIO 0.01 + 0.1 uF; [9] p. 8: U4 VCC
    pin 2 0.1 + 0.01 uF, pin 8 0.1 + 10 uF. Each cap sits on its isolator's sheet."""
    parts, nets = committed[build]
    node = node_map(nets)
    want = {
        "CAN-FD isolated interface": {
            "5V": ["10uF", "100nF"],
            "3V3": ["100nF", "10nF"],
        },
        "RS-485 isolated interface": {"5V": ["100nF", "10nF", "100nF", "10uF"]},
    }
    for sheet, rails in want.items():
        got = {}
        for ref in ISO_DECOUPLING:
            if parts[ref][2].endswith(f"/{sheet}/"):
                assert node[(ref, "2")] == "GND", ref
                got.setdefault(node[(ref, "1")], []).append(parts[ref][0].split("/")[0])
        assert {k: sorted(v) for k, v in got.items()} == {
            k: sorted(v) for k, v in rails.items()
        }, sheet
