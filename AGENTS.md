# AGENTS.md — Governance Rules for Human & AI Contributors

**Document type: Directive.** This file is binding on every contributor
(human or AI agent) working in this repository. It governs technical claims, design decisions, and documentation
in a safety-relevant hardware project (motor speed control + hardware root of
trust). Violating these rules is a defect, not a style issue.

## 1. Mandatory Rules

### 1.1 Strict conformity to verified, authoritative standards

- Every technical claim, part selection, protocol implementation, and design
  decision shall conform to a verified, authoritative source: the component
  manufacturer's own datasheet/errata, the official standards body (IEEE,
  ISO, TIA/EIA, IEC, DoD/MIL, TCG, etc.), or a primary regulatory text.
- "Authoritative" excludes: forum posts, blogs, AI-generated summaries,
  Wikipedia, marketing pages, and unverified mirrors — these may be used to
  *locate* a primary source but never *cited in place of one*.
- If no authoritative source can be found or accessed, the claim shall be
  marked `UNVERIFIED` (see §3) instead of asserted as fact.

### 1.2 IEEE-formatted citations in REFERENCES.md

- Every cited standard, datasheet, specification, regulation, or external
  claim used anywhere in this repo (code comments, docs, schematics notes,
  commit messages describing a design rationale) shall have a corresponding
  entry in `REFERENCES.md`, formatted per IEEE reference style.
- Each entry shall carry a stable citation tag (e.g. `[3]`) used consistently
  at the point of use (README, code comment, schematic annotation, etc.) and
  in `REFERENCES.md`.

### 1.3 No fabrication or assumption

- No reference, specification, standard revision, part number, electrical
  parameter, or design decision shall be fabricated, guessed, inferred
  from training data without verification, or "assumed to probably be
  correct."
- If a value cannot be confirmed against a primary source, it is written as
  `UNVERIFIED — needs primary source` and logged as an open item in
  `WBS.md`, which carries it into the generated `TODO.md`. It is never
  silently filled in with a plausible-sounding number.
- This applies equally to AI agents: do not answer from memory when a
  verifiable primary source is required. Fetch and cite it, or flag it as
  unverified.

### 1.4 Fasteners are SAE (inch) sizes

- Every fastener this repo specifies (screws, nuts, standoffs, threaded
  inserts, and the holes, counterbores and bosses sized for them) shall be an
  SAE (inch) size, UNC or UNF (for example #2-56, #4-40, 6-32). Never metric.
  This matches Serenity-UAV's `AGENTS.md` (branch `Theme-N-S2-S6`,
  `ca75fe85`), per the owner on 2026-12-07.
- Size the hole, counterbore and insert bore from the fastener or insert
  maker's own data, cited in `REFERENCES.md` (§1.1–§1.3). Where a metric
  part exists in an existing design, replace it with the nearest SAE size
  (for example M3 with #4-40) and record the change.
- The frozen 50 A builds (`builds/6s/50A/`) stay as they are until the owner
  unfreezes them.
- This rule converts existing fasteners only. Do not add a hole, boss or
  insert where none exists (owner, 2026-12-07).

## 2. Citation Workflow

1. Locate the primary source (manufacturer site, standards body catalog,
   official government/DoD repository).
2. Record in `REFERENCES.md`, IEEE format, with ALL of:
   - Author/organization
   - Title (document name)
   - Document ID / standard number and revision (if published)
   - Verified source URL
   - Chapter, section, page, and/or paragraph the claim relies on
   - Date accessed
3. If any of the above fields cannot be verified (e.g., a document is
   paywalled and only the catalog page, not chapter/page, is accessible),
   the entry shall say so explicitly (`section/page: not verified —
   document not accessible without purchase`) rather than omit or guess.
4. Add/reuse the citation tag at every point of use in the repo.
5. Never renumber or repurpose an existing tag for a different source.

## 3. Marking Unverified Content

Use this exact marker anywhere a claim, spec, or decision cannot yet be
traced to a primary source:

```text
UNVERIFIED — needs primary source (see TODO.md)
```

Do not merge design files, firmware, or documentation that assert
`UNVERIFIED` content as if it were settled, and do not remove the marker
until a real citation replaces it.

## 4. Design Decisions

Every non-trivial design decision (component selection, protocol choice,
EMI hardening tier, control-loop topology) shall record *why* in terms of a
cited requirement or standard — not preference or convention. If a decision
is a judgment call with no governing standard, say so explicitly rather than
implying one exists.

### 4.1 Prior decisions are already written down — read them first

`docs/solutions/` holds learnings from earlier work: the reasoning behind
decisions already made, traps already hit, and calculations already derived.
Each file carries YAML frontmatter (`problem_type`, `module`, `component`,
`applies_when`, `tags`).

- Before work in a documented area, search it (`grep -r applies_when:` or
  `tags:`), so a decision is not re-derived and a trap is not hit twice.
- Reuse the runnable calculations in `docs/tools/` (for example
  `conductor_sizing.py`, `isolation_envelope.py`).
- Write each new hard-won learning there.

`CONCEPTS.md` defines the project's shared domain vocabulary.

## 4a. Warnings, Cautions, Notes, and Wording

This section applies to every document in the repository, human- or
AI-authored. Callout and requirement-verb definitions follow CNAF M-3710.7
§1.5–1.6, p. 1-5 (*NATOPS General Flight and Operating Instructions*) **[67]**,
with the owner deviation and project additions marked below.

### Callouts

- **WARNING** — a procedure, practice, or condition that may result in
  injury to or death of people if not carefully observed or followed (e.g., a
  charged bus capacitor, a soldering iron, a live battery pack, a failure
  that can bring the aircraft down on people).
- **CAUTION** — a procedure, practice, or condition that may result in damage
  to or loss of equipment, with no risk to people. **Owner deviation from
  CNAF M-3710.7:** CNAF assigns loss of the aircraft to WARNING; here, loss of
  the aircraft with no risk to people is a CAUTION.
- **Note** — information that must be emphasized but carries no WARNING- or
  CAUTION-level risk.

> **Note** — The WARNING and CAUTION definitions, including the owner
> deviation, mirror Serenity-UAV `AGENTS.md` (commit `3d23e68`), per the owner
> 2026-11-29.

- Place a WARNING or CAUTION callout with the directive, instruction or
  checklist item it governs, before the step it protects.
- When one hazardous situation threatens both people and equipment, state
  each in its own callout (owner rule, 2026-11-29).
- Never downgrade a WARNING-level risk into a Note, and never use an ad hoc
  label ("IMPORTANT:", "ATTENTION:") in place of one of these three. Write
  the label as **WARNING**, **CAUTION** or **Note**.

### Requirement wording

| Word | Meaning | Source |
| --- | --- | --- |
| **shall** | Mandatory. | [67] §1.6 a |
| **should** | Recommended, not mandatory. | [67] §1.6 b |
| **may** / **need not** | Optional. | [67] §1.6 c |
| **will** | Futurity only; never a degree of requirement. Do not write "will" where "shall" is meant. | [67] §1.6 d |
| **could** | Only for the physical or performance limits of objects. | Project convention |

### Voice (project convention, not in CNAF M-3710.7)

- **Directive text** uses the active voice ("Torque the fastener to spec,"
  not "The fastener shall be torqued to spec"), except where a requirement
  verb above needs the passive construction to state the requirement.
- **Descriptive (as-built) text** uses the passive voice ("The shunt was
  sized for 70 A") and carries no requirement verbs except when quoting a
  directive.

## 4b. Document Types

Every document is either **directive** or **descriptive**, and says which in
its opening lines.

- **Directive** — prescribes what shall be done: rules, requirements,
  specifications, plans and the work list. Examples: `AGENTS.md`, `WBS.md`,
  `docs/plans/`, design specifications.
- **Descriptive** — records what is or was: overviews, as-built descriptions,
  derivations, findings, history and indexes. Examples: build READMEs,
  `docs/handoffs/`, `docs/solutions/`, `REFERENCES.md`, `CONCEPTS.md`.
- **Mixed** — a document that holds both (for example, a build README
  with requirements for the next sprint) labels each section's type in its
  heading line, for example "### Current sense (directive)".
- **Generated** — `TODO.md` (from `WBS.md`, by `tools/gen_todo.py`) and
  `docs/decision-matrix.json` (from `docs/decision-matrix.xlsx`, by
  `docs/tools/decision_matrix_to_json.py`) are never edited by hand. Edit the
  source and regenerate; the pre-commit hook and CI check both.

`PROJECT_INDEX.md` lists every document with its type.

## 5. Review Checklist (apply before merging any change)

- [ ] Every new technical claim traces to an authoritative source
- [ ] Every citation used in-repo has a matching `REFERENCES.md` entry
- [ ] Every `REFERENCES.md` entry has URL + section/page/paragraph + date
      accessed, or an explicit note on why a field is unverifiable
- [ ] No invented document IDs, revisions, page numbers, or electrical values
- [ ] Any gap is marked `UNVERIFIED` and logged in `WBS.md` (it then appears
      in the generated `TODO.md`), not guessed
- [ ] Every new or changed document declares its type (§4b) and follows the
      voice and wording rules (§4a)
- [ ] Anything learned the hard way is written to `docs/solutions/` (§4.1)
