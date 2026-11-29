# AGENTS.md — Governance Rules for Human & AI Contributors

This file is binding on every contributor (human or AI agent) working in this
repository. It governs technical claims, design decisions, and documentation
in a safety-relevant hardware project (motor speed control + hardware root of
trust). Violating these rules is a defect, not a style issue.

## 1. Mandatory Rules

### 1.1 Strict conformity to verified, authoritative standards

- Every technical claim, part selection, protocol implementation, and design
  decision MUST conform to a verified, authoritative source: the component
  manufacturer's own datasheet/errata, the official standards body (IEEE,
  ISO, TIA/EIA, IEC, DoD/MIL, TCG, etc.), or a primary regulatory text.
- "Authoritative" excludes: forum posts, blogs, AI-generated summaries,
  Wikipedia, marketing pages, and unverified mirrors — these may be used to
  *locate* a primary source but never *cited in place of one*.
- If no authoritative source can be found or accessed, the claim MUST be
  marked `UNVERIFIED` (see §3) instead of asserted as fact.

### 1.2 IEEE-formatted citations in REFERENCES.md

- Every cited standard, datasheet, specification, regulation, or external
  claim used anywhere in this repo (code comments, docs, schematics notes,
  commit messages describing a design rationale) MUST have a corresponding
  entry in `REFERENCES.md`, formatted per IEEE reference style.
- Each entry MUST carry a stable citation tag (e.g. `[3]`) used consistently
  at the point of use (README, code comment, schematic annotation, etc.) and
  in `REFERENCES.md`.

### 1.3 No fabrication or assumption

- No reference, specification, standard revision, part number, electrical
  parameter, or design decision will ever be fabricated, guessed, inferred
  from training data without verification, or "assumed to probably be
  correct."
- If a value cannot be confirmed against a primary source, it is written as
  `UNVERIFIED — needs primary source` and tracked in `TODO.md`. It is never
  silently filled in with a plausible-sounding number.
- This applies equally to AI agents: do not answer from memory when a
  verifiable primary source is required. Fetch and cite it, or flag it as
  unverified.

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
   the entry must say so explicitly (`section/page: not verified —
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
EMI hardening tier, control-loop topology) must record *why* in terms of a
cited requirement or standard — not preference or convention. If a decision
is a judgment call with no governing standard, say so explicitly rather than
implying one exists.

### 4.1 Prior decisions are already written down — read them first

`docs/solutions/` holds documented learnings from earlier work: the reasoning
behind decisions already made, the traps already hit, and the calculations
already derived. Files carry YAML frontmatter (`problem_type`, `module`,
`component`, `applies_when`, `tags`), so grepping `applies_when:` or `tags:`
finds the relevant one without reading the tree.

Consulting it is the cheapest step in any task that touches a documented area
— it is written precisely so a decision is not re-derived from scratch, and so
a trap is not hit twice. Runnable calculations that came out of those
learnings live in `docs/tools/` (for example `conductor_sizing.py` for copper
cross-section and `isolation_envelope.py` for the board width an isolation
requirement forces).

New learnings are added there as work produces them, so the store is expected
to grow rather than stay fixed.

`CONCEPTS.md`, at the repo root, defines this project's shared domain
vocabulary (entities, named processes, status concepts) — relevant when
orienting to the codebase or citing a term precisely.

## 4a. Warnings, Cautions, Notes, and Wording

Callout severity and requirement-verb usage follow CNAF M-3710.7 §1.5–1.6
(NATOPS General Flight and Operating Instructions Manual) **[67]**:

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

The WARNING and CAUTION definitions above, including the owner deviation, are
copied from Serenity-UAV `AGENTS.md` (commit `3d23e68`, "WARNING, CAUTION,
NOTE, and wording"), per the owner 2026-11-29.

One hazardous situation may warrant both a WARNING and a CAUTION: a hazard to
people and a hazard to equipment. When it does, state each in its own callout
(owner rule, 2026-11-29).

Never downgrade a WARNING-level risk into a Note, and never use an ad hoc
label ("IMPORTANT:", "ATTENTION:") in place of one of these three.

Requirement wording, same source **[67]**:

- **Shall** — mandatory.
- **Should** — recommended, not mandatory.
- **May** / **need not** — optional.
- **Will** — futurity only; never a degree of requirement. Do not write
  "will" where "shall" is meant.

**Active vs. passive voice (project addition, not in CNAF M-3710.7):** write
procedural text in the active voice ("Torque the fastener to spec," not
"The fastener shall be torqued to spec") except where the shall/should/
may/will wording above requires the passive construction to state the
requirement itself.

## 5. Review Checklist (apply before merging any change)

- [ ] Every new technical claim traces to an authoritative source
- [ ] Every citation used in-repo has a matching `REFERENCES.md` entry
- [ ] Every `REFERENCES.md` entry has URL + section/page/paragraph + date
      accessed, or an explicit note on why a field is unverifiable
- [ ] No invented document IDs, revisions, page numbers, or electrical values
- [ ] Any gap is marked `UNVERIFIED` and logged in `TODO.md`, not guessed
- [ ] Anything learned the hard way is written to `docs/solutions/` (§4.1)

## Word Usage and Documentation Style

This section applies to all documents in this repository, human- and AI-authored alike.

### Voice

- Use **active voice** for all directions and authoritative specification documents.
- Use **passive voice** for all descriptive as-built documents.

### Mandatory word usage

| Word | Meaning | Example |
| --- | --- | --- |
| **shall** | The action is prescribed as mandatory. | "You shall obey the law." |
| **will** | One thing follows another; no mandatory action is demanded. | "Friday will come after Thursday." |
| **should** | Preferred but not mandatory. | "You may do it that way, but you should do it this way." |
| **may** | A permissible action by an entity (AI or human). | |
| **could** | Used only to describe the physical or performance limits of objects. | |

### Call-out boxes

- A call-out box labeled **WARNING** shall prominently accompany any directive, instruction, or checklist item that, if not followed, creates a hazard to life or bodily injury.
- A call-out box labeled **CAUTION** shall accompany directives, instructions, and checklist items that, if not followed carefully, create a hazard to objects.
- A call-out box labeled **NOTE** will accompany other items that need emphasis but do not present hazardous conditions.

### Reference

The shall/should/may definitions and the WARNING/CAUTION/NOTE call-out
convention above follow CNAF M-3710.7, *NATOPS General Flight and Operating
Instructions*, issued by Commander, Naval Air Forces (CNAF)
(<https://www.secnav.navy.mil/doni/SECNAV%20Manuals1/3710.7%20(CNAF).pdf>).
The will/could definitions and the active-voice/passive-voice distinction
above are this project's own convention, not drawn from that source.
