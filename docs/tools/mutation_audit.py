#!/usr/bin/env python3
"""Negative-control audit: plant faults in a docs/tools calculator and check the tests fail.

Governed by AGENTS.md. Plan U8 groundwork (the scorer audit before U8 uses it).

WHY THIS EXISTS
---------------
A test suite that passes proves nothing until it has been seen to fail on a
wrong model. This tool applies each mutation in a mutation file to a scratch
copy of docs/tools/, runs the named tests, and reports KILLED (the tests
failed, as they should) or SURVIVED (a wrong model passed).

It follows two learnings:
- docs/solutions/logic-errors/fit-scorer-must-reject-nonpositive-geometry.md:
  each mutation's `old` text shall occur exactly once, or the mutation is
  refused (a mutation that changed nothing would read as SURVIVED);
- docs/solutions/test-failures/mutation-check-reads-stale-bytecode.md: tests
  run with PYTHONDONTWRITEBYTECODE=1, `-p no:cacheprovider`, and every
  __pycache__ removed from the scratch copy, so a mutated module is imported
  from its source, not from stale bytecode.

An unmutated CONTROL run comes first. If it fails, the audit stops: a suite
that is already red would "kill" every mutation.

The repository's files are never written; all mutation happens in a
temporary directory.

Mutation file (JSON):
    {"target": "bay_partition_fit.py",
     "tests": ["test_bay_partition_fit.py"],
     "mutations": [{"id": "...", "old": "...", "new": "...", "why": "..."}]}

Exit codes: 0 all killed; 1 a mutation survived; 2 bad mutation file or the
control run failed.

Usage:
    python3 docs/tools/mutation_audit.py docs/tools/mutations/bay_partition_fit.json
"""
# Authored by Claude (Anthropic) 2026-12-05. AI-generated; not human-authored.

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

TOOLS = pathlib.Path(__file__).resolve().parent


class MutationFileError(ValueError):
    """A mutation file that cannot be applied, naming the problem."""


def load(path: pathlib.Path) -> dict:
    spec = json.loads(path.read_text())
    for key in ("target", "tests", "mutations"):
        if key not in spec:
            raise MutationFileError(f"{path.name}: '{key}' is required")
    if not spec["mutations"]:
        raise MutationFileError(f"{path.name}: no mutations")
    ids = [m.get("id") for m in spec["mutations"]]
    if len(set(ids)) != len(ids) or None in ids:
        raise MutationFileError(f"{path.name}: each mutation needs a unique id")
    src = (TOOLS / spec["target"]).read_text()
    for m in spec["mutations"]:
        if m.get("old") == m.get("new"):
            raise MutationFileError(f"{m['id']}: old and new are the same")
        n = src.count(m["old"])
        if n != 1:
            raise MutationFileError(
                f"{m['id']}: 'old' occurs {n} times in {spec['target']}, not once"
            )
    return spec


def _clean(tree: pathlib.Path) -> None:
    for d in tree.rglob("__pycache__"):
        shutil.rmtree(d, ignore_errors=True)


def run_tests(tree: pathlib.Path, tests: list[str]) -> bool:
    """True when the tests pass."""
    _clean(tree)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *tests]
    proc = subprocess.run(
        cmd, cwd=tree, env=env, capture_output=True, text=True, check=False
    )
    return proc.returncode == 0


def audit(spec: dict) -> dict:
    with tempfile.TemporaryDirectory(prefix="mutation_audit_") as tmp:
        tree = pathlib.Path(tmp) / "tools"
        shutil.copytree(
            TOOLS, tree, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache")
        )
        target = tree / spec["target"]
        original = target.read_text()
        if not run_tests(tree, spec["tests"]):
            return {"control_passed": False, "results": []}
        results = []
        for m in spec["mutations"]:
            target.write_text(original.replace(m["old"], m["new"], 1))
            killed = not run_tests(tree, spec["tests"])
            target.write_text(original)
            results.append({"id": m["id"], "killed": killed, "why": m.get("why", "")})
        return {"control_passed": True, "results": results}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    ap.add_argument("mutation_files", nargs="+", help="mutation JSON file(s)")
    args = ap.parse_args(argv)
    worst = 0
    for f in args.mutation_files:
        try:
            spec = load(pathlib.Path(f))
        except (OSError, json.JSONDecodeError, MutationFileError) as exc:
            print(f"{f}: refused: {exc}", file=sys.stderr)
            return 2
        res = audit(spec)
        if not res["control_passed"]:
            print(
                f"{f}: CONTROL FAILED -- the unmutated tests are red; audit void",
                file=sys.stderr,
            )
            return 2
        survived = [r for r in res["results"] if not r["killed"]]
        print(
            f"== {spec['target']} ({len(res['results'])} mutations, tests: {', '.join(spec['tests'])})"
        )
        for r in res["results"]:
            print(
                f"  {'KILLED  ' if r['killed'] else 'SURVIVED'} {r['id']}: {r['why']}"
            )
        print(
            f"  {len(res['results']) - len(survived)} killed, {len(survived)} survived"
        )
        if survived:
            worst = 1
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
