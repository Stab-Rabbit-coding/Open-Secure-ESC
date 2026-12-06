---
date: 2026-11-29
category: architecture-patterns
module: builds
problem_type: architecture_pattern
component: development_workflow
severity: high
applies_when:
  - "Splitting a committed flat .kicad_sch into hierarchical sheets for a new build"
  - "Writing a test that compares a generated netlist against a parent netlist after renaming nets"
  - "A schematic uses one global label per pin, so a cut net shows only as an ERC warning"
  - "CI runs kicad-cli sch erc at --severity-error only"
tags:
  - kicad
  - schematic
  - hierarchical-sheets
  - netlist
  - erc
  - verification
  - silent-pass
related_components:
  - builds/6s/70A/tools/fork_70a_schematic.py
  - builds/6s/70A/tools/test_fork_70a_schematic.py
  - .github/workflows/kicad-erc-drc.yml
---

# Fork a flat KiCad schematic by its netlist, and test net partitions, not net names

## Context

Plan U6 had to split the 50 A build's committed flat schematic into
hierarchical sheets for two 70 A builds: a power board, a logic board, and
isolator sheets that can move between them. The owner ruled out forking the
50 A *generator*: about 40 patch scripts had changed the committed file after
generation (MCU swap, secure element, ERC fixes), and regenerating would lose
them.

Cutting the parent's wires and labels into sheets by hand risks the silent
mis-connections in `schematic-pin-y-sign-when-hand-wiring.md`. The fork
therefore copied **connectivity, not geometry**. Each parent symbol instance
was re-placed, and each pin got one global label carrying the net that
`kicad-cli sch export netlist` reported for it in the parent. The tool is
`builds/6s/70A/tools/fork_70a_schematic.py`.

That worked: ERC gave 0 errors and 0 warnings on both builds. The
verification first written for it had two silent-pass holes. An independent
adversarial review found both by mutation during the U6 sprint close.

## Guidance

1. **Fork by netlist.** Export the parent netlist to a temporary directory,
   map each `(ref, pin)` to its net, and emit one global label per pin at
   `(x + pin_x, y − pin_y)`. Copy the parent's embedded library symbols, so
   symbol versions do not drift. Rename auto-named nets (`Net-(U1-PWM_AH)` →
   `PWM_AH`) through one explicit table.
   **Refreshed 2026-11-30 (U7):** the embedded copy also preserves a defect
   after the library is fixed. U1's 28-pin RHB symbol was corrected in
   `symbols/` (TODO 19.4.w), but the fork kept reading the parent's cached
   copy. List each corrected symbol in the fork's `FROM_LIBRARY` set so it is
   read from `symbols/`, and make the delta test name the new pins.
   **Refreshed 2026-12-05:** text is cached too. Each parent *instance*
   carries its own copy of the symbol's `Description` and its `Note`
   properties, so `FROM_LIBRARY` fixes the library symbol but not what the
   placed part shows. The S32K144 removal found the OPTIGA (`U2`) instance
   still naming the retired CSEc after its library text was fixed. The fork
   now sets `U2`'s instance `Description` from the library symbol, and
   replaces stale parent notes through one explicit `NOTE_OVERRIDES` table.
2. **Test the node grouping, not the names.** A delta test that pushes the
   parent's net names through the generator's own rename table and then
   compares names cannot see a rename that merges two nets: both sides carry
   the same wrong name. Compare **partitions** instead. Each parent net's
   nodes shall land on exactly one new net, and no two parent nets shall land
   on the same new net, apart from an explicit list of intended merges. Also
   assert that the rename table is injective and that its targets do not
   collide with existing parent net names. See
   `test_parent_net_partition_is_preserved` and
   `test_net_rename_is_injective_and_collision_free`.
3. **Gate ERC at every severity for global-label schematics.** When every
   net is a global label, a renamed or deleted label severs the net, and ERC
   reports it only as `global_label_dangling`, which is a **warning**. A CI
   step at `--severity-error` exits 0. Gate these roots at `--severity-all`
   (the "ERC at every severity for the 70 A schematics" step in
   `kicad-erc-drc.yml`). Add the generator, its JSON inputs and `symbols/**`
   to the workflow path filter, so an input edit re-runs the check.
4. **Plant errors as positive controls.** For each guard, prove it bites with
   one deliberate fault: flip the pin Y sign, drop one interface pin, rename
   one net onto another, cut one label in a copy. Run the plants with
   `PYTHONDONTWRITEBYTECODE=1` and a cleared `__pycache__`
   (`docs/solutions/test-failures/mutation-check-reads-stale-bytecode.md`). In U6, the first
   plant run passed on stale bytecode.

## Why This Matters

ERC catches a short only when it joins incompatible pin types, such as two
outputs or two gate drives. A merge of passive or bidirectional nets raises no
ERC complaint at all. Examples are SWDIO onto SWCLK, two analog sense lines,
or two bypass nets. If the netlist test is also name-based, a shorted debug
port or sense line reaches layout with every check green. Likewise, a severed
label in an error-only CI job reaches the PR green.

## When to Apply

- Any fork, split or re-sheeting of a committed schematic whose history is
  patches, not a regenerable source.
- Any generated schematic that connects through labels rather than wires.
- Any test that renames nets before comparing two netlists.

## Examples

The mutation that slipped past the name-based test changed one rename entry:

```python
"Net-(J1-Pin_1)": "SWCLK",   # was "SWDIO": shorts the SWD data and clock nets
```

With the name-based delta test, every U6 test passed, and ERC gave 0 errors
and 0 warnings. After the partition and injectivity tests were added, the
same mutation failed 7 tests.

Cutting one `PWM_AH` label in a copy of `power.kicad_sch` gave `kicad-cli sch
erc --severity-error` exit 0 and `--severity-all` exit 5.

## Related

- `docs/solutions/architecture-patterns/schematic-pin-y-sign-when-hand-wiring.md`
  (the pin transform this fork uses)
- `docs/solutions/architecture-patterns/esc-build-instantiation-workflow.md`
  (Trap 3: check the netlist across any bulk transform)
- `docs/solutions/architecture-patterns/measurement-harness-must-be-audited.md`
  (a check that reports clean on nothing)
- `builds/6s/70A/CAN_485_faraday_faceted/README.md` §6
