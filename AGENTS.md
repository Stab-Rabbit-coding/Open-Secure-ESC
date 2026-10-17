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

## 4a. Warnings, Cautions, Notes, and Wording

Callout severity and requirement-verb usage follow CNAF M-3710.7 §1.5–1.6
(NATOPS General Flight and Operating Instructions Manual) **[67]**:

- **WARNING** — a procedure or condition that may result in injury, death,
  or destruction of hardware if not carefully observed or followed. Reserve
  for genuine safety/asset-loss risk (e.g. a charged bus capacitor, live
  mains, a part that can fail catastrophically under load).
- **CAUTION** — a procedure or condition that may result in equipment
  damage (MOSFET, MCU, isolation barrier) with no injury or asset-loss risk.
- **Note** — information that must be emphasized but carries no
  WARNING/CAUTION-level risk.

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

<!-- workspace-rule: component-sourcing-openness 2026-10-17 -->
## Component Sourcing and Openness (workspace rule, 2026-10-17)

Owner rule (S. Griffing, 2026-10-17), applied to every repository in this workspace. It gates
every part selection before a part enters a schematic, BOM or design document. A part that fails
either rule **shall not** be designed in; existing parts that fail are replaced and tracked in the
repository's work plan.

- **No restricted-country silicon.** No integrated circuit, discrete semiconductor or
  semiconductor-bearing module shall be used whose manufacturer (the design owner / brand of
  record) is:
    - domiciled in a restricted country: the People's Republic of China (including Hong Kong and
      Macau), the Russian Federation, the Islamic Republic of Iran, the Democratic People's
      Republic of Korea, or any country later designated a "foreign country of concern"
      [REF-LAW-003];
    - owned by, controlled by, or subject to the direction of the government or ruling party of a
      restricted country, or a subsidiary or affiliate of such an entity [REF-LAW-002
      §1822(1)(D)-(E)]; or
    - a named or determined covered entity [REF-LAW-001 §5949(j)(3)] [REF-LAW-002 §1822(1)].

  **Scope.** The test is manufacturer domicile and control (owner decision 2026-10-17); wafer-fab
  and assembly/test sites are recorded where the vendor publishes them but do not disqualify a
  part. The rule is stricter than the statutes, which bind U.S. federal procurement; for
  uncrewed aircraft the statute reaches "the components that control the unmanned aircraft" and
  its "communication links" [REF-LAW-002 §1823(a)]. A generic part number sold by many
  manufacturers (e.g. SMAJ33CA) complies only once a compliant manufacturer is named in its
  MPN / BOM entry. Known non-compliant manufacturer: Nexperia (owned by PRC-domiciled Wingtech
  Technology).
- **Open, NDA-free documentation only.** Every IC and module shall have a datasheet, and any
  design information its circuit depends on, that is publicly available and shareable without a
  non-disclosure agreement, a confidentiality marking (e.g. "CONFIDENTIAL: Development Partners
  Only"), or redistribution terms that would stop the repository from citing and archiving it,
  as OSHWA certification requires ("third-party components such as chips must have fully
  accessible and shareable datasheets") [REF-LIC-001]. A free registration wall is acceptable only
  if the documents carry no confidentiality terms; record the access route in `REFERENCES.md`.
- Record every candidate that fails either rule as rejected, with the reason, in the design
  document that considered it, so it is not proposed again.
