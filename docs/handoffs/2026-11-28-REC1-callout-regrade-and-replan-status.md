---
artifact_contract: "ce-handoff/v1"
created_at: "2026-11-28T17:55:14Z"
title: "70 A nacelle-64 ESC plan: REC1 record updates"
summary: "Invalid-envelope callout regraded to Note; Serenity-UAV re-plan status recorded for U2 and U8."
keywords: ["70a", "nacelle-64", "issue-23", "rec1", "gate-e", "callout", "u2"]
cwd: "/home/user/Open-Secure-ESC"
resume_focus: "Start U2 (bay fit scorer) on branch build-70A-NAC64-s2-s3, then U3."
repository: "Stab-Rabbit-coding/Open-Secure-ESC"
repo_root_sha: "8406062ebd47"
branch: "claude/70a-esc-sprint-plan-3xkjg7"
head: "e6a3435 (before the REC1 commit)"
---

## Handoff: REC1 record updates (2026-11-28)

AI-generated (Claude, Anthropic). Not human-reviewed. This is a record-only
pass between U1 and U2, not a numbered sprint. Plan:
`docs/plans/2026-11-22-001-feat-70a-nacelle64-esc-sprint-plan.md`.

## What changed

- **Callout regrade.** The invalid-envelope callout in the plan and in
  `builds/6s/70A/README.md` changed from WARNING to Note. This matches the
  owner's 2026-11-23 regrade of the issue 23 comment. Rationale: an invalid
  envelope carries no injury or hardware-destruction risk (`AGENTS.md` §4a).
  This closes the "callout level" item left open in the U1 handoff. The
  bench WARNINGs in U17 (6S pack, charged bus capacitor) are unchanged.
- **Gate E status.** The plan now records Serenity-UAV's re-plan through
  2026-11-28:
  - Brief I X3 socket fill (`eefc73a`);
  - ESC B covers as H1 housings (`a6fdb06`);
  - the S4.4 rigid-panel outline with ESC A measured below the optimiser's
    read (`d311fb6`);
  - the ESC B logic key-rib keep-out;
  - the owner's S5-first sequence (`a989771`).

  Serenity-UAV has not stated a date for the issue 23 re-issue.
- **U2 inputs and tests.** Each panel takes a per-ring width profile and
  keep-out bands. Three new test scenarios have fixed geometry and expected
  areas: taper, keep-out, and taper with keep-out.
- **U8 and Assumptions.** Bay areas come from rigid-panel outlines, not the
  optimiser's per-ring widths.
- **TODO.** 19.6.a added: `UNVERIFIED` for the Gate E figures, which rest on
  commit messages only.

## Exit result

There is no exit gate, since this is a record pass. The checks that ran:

| Check | Result |
| --- | --- |
| `markdownlint-cli2` | 0 errors |
| Doc wording (staged) | 0 errors |
| Doc review (separate context) | 6 findings, all fixed |
| Quick code review | 1 nit, fixed |
| `ce-compound-refresh` | 9 learnings kept |
| `ce-compound` | none: the one lesson is Serenity-UAV's and is already in the plan's Assumptions |

One review figure was itself wrong. 1,499 mm² is 2.323 in², not the 2.324
in² the reviewer gave, and the plan uses 2.323.

## Open items carried forward

- Gate E is still closed: TODO 19.6, with 19.6.a for the unverified status.
- The duplicate `[67]` tag still needs an owner ruling (TODO 19.2). REC1
  avoided citing it by pointing to `AGENTS.md` §4a.
- CI's `markdownlint-cli2` is still unpinned in `.github/workflows/lint.yml`.
- The U1 handoff's dated text still describes the callout as WARNING and
  open. That text is kept as a record, with a "CORRECTED 2026-11-28" Note
  beside it marking the label wrong and the item closed.

## Budgets

No hardware was designed. Mass: 0 lbm. Loss: 0 W. Clearance: none.

## Next sprint: first read

U2 on branch `build-70A-NAC64-s2-s3`, which carries U2 and then U3.

- Plan sections "### U2." and "### Gate E".
- `docs/tools/isolation_envelope.py`.
- Serenity-UAV `tools/esc80_cooptimize.py`, for the `bays` output shape and
  the per-ring profile it now reports. Also the G1 bay list at `e8b1299`,
  used as an arithmetic golden only.
