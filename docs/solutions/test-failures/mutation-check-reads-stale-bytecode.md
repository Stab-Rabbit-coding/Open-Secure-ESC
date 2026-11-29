---
date: 2026-11-29
problem_type: test_failure
category: test-failures
module: tools
component: testing_framework
severity: medium
symptoms:
  - "A mutation check reported SURVIVED for a mutation the test suite kills when run by hand"
  - "The surviving mutation kept the source file the same length (e.g. '2 *' to '3 *')"
root_cause: test_isolation
resolution_type: test_fix
applies_when:
  - "Writing or running a mutation check on a calculator in docs/tools/"
  - "A script rewrites a Python module and re-runs pytest within one second"
tags:
  - mutation-testing
  - bytecode-cache
  - pyc
  - false-survivor
related_components:
  - docs/tools/esc70_power_stage.py
  - docs/tools/test_esc70_power_stage.py
---

# A mutation check can read stale bytecode

## Problem

During plan U3 (2026-11-29), the mutation check on
`docs/tools/esc70_power_stage.py` reported that the mutation
`cond = 2 * i**2` → `cond = 3 * i**2` SURVIVED. Run by hand, the same
mutation turned the suite red at once.

## Symptoms

- One mutation was reported SURVIVED; the others were KILLED.
- That mutation changed one character and kept the file the same length.
- It was the first mutation applied, within a second of the previous test
  run.

## What Didn't Work

The guard from
`docs/solutions/logic-errors/fit-scorer-must-reject-nonpositive-geometry.md`
(`assert t.count(old) == 1`) proved the mutation was written to the source.
It cannot prove the interpreter imported that source.

## Solution

Stop the test run from importing cached bytecode:

```python
env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
subprocess.run(
    ["python3", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test_file],
    capture_output=True,
    env=env,
)
```

Also delete any `__pycache__/` under the tool directory before the first
mutation. After this change, all nine mutations were killed.

## Why This Works

CPython decides whether a `.pyc` is current from the source file's
modification time, in whole seconds, and its size. A same-length edit made
in the same second as the last compile matches both, so the import loads
the bytecode of the unmutated module. The tests then pass, and the mutation
looks like a survivor. With no bytecode written, every run compiles from the
current source.

## Prevention

- Run every mutation with bytecode writing off, and clear `__pycache__`
  first.
- Re-run any reported survivor by hand before acting on it: write the
  mutant, clear the cache, run pytest.
- The same trap can hide a real survivor in the other direction (a stale
  `.pyc` of an earlier mutant). Clearing the cache covers both.
