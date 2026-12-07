---
date: 2026-12-07
problem_type: design_constraint
category: design-patterns
module: placement
component: pcb
severity: high
symptoms:
  - "The area scorer gave ESC B power +102 mm2 per face, yet 7 parts would not place"
  - "Every part left over was taller than the 1.1 mm inner-face cap"
root_cause: area_model_pools_both_faces
resolution_type: owner_decision_and_model_change
applies_when:
  - "Scoring or placing a two-sided board whose two faces have different height caps"
  - "Using docs/tools/bay_partition_fit.py or partition_trade.py margins to say a board fits"
  - "Choosing parts for a board where the inner face is shallower than the outer"
tags:
  - placement
  - height-cap
  - outer-face
  - bay-partition
  - packing
related_components:
  - builds/6s/70A/tools/build_70a_pcb.py
  - docs/tools/bay_partition_fit.py
  - docs/briefs/2026-12-07-esc-b-power-outer-face.md
---

# The outer-face budget, not total area, binds a two-sided board

**Document type: Descriptive.** Written by Claude (Anthropic), 2026-12-07,
from plan U10/U11.

## Problem

`bay_partition_fit.py` pools both faces: margin = (both-face area − need) / 2.
That treats any part as able to go on either face. On the 70 A boards the
faces have different caps: the outer face takes parts up to 0.104 in
(2.65 mm), the inner face only 0.043 in (1.1 mm).

Every bulk 1210 capacitor (1.9 mm), the INA240 TSSOPs (1.2 mm), the buck
(1.45 mm), the shield frame (1.9 mm), the isolators (2.65 mm) and the wire pads
can therefore only go on the outer face.

ESC B's power board scored +102 mm² per face, but its outer face was 91 % full
in courtyard area. The isolation strip cut the free area into strips, so seven
tall parts did not place (brief OF-1). ESC A's power board, at 90 %, placed
only because its free area was one block.

## Why it was missed

The feasibility review of the U8 partition doc warned about this
("per-face pooling hides outer-face crowding", 19.7.e). The scorer still
reported area only. The gap showed up only when a real packer
(`build_70a_pcb.py`) tried to place courtyards on a chosen face.

## What to do

- **Keep a separate outer-face budget.** Total the courtyards of every part
  over the inner cap, plus through-hole parts and wire pads, and compare that
  with the outer face's usable area after keep-outs. Above about 85 % fill, a
  greedy packer is likely to fail on a cut-up outline. That figure is an
  ESTIMATE from these two boards (90 % placed, 91 % did not).
- **Spend the inner face on purpose.** A part at or under the inner cap
  moves outer-face area to the inner face. Use a part's height as a
  selection criterion (brief OF-1, option O1). Use the space under a shield
  can for short parts (U6–U8 under SH1).
- **Size a placeholder before it fills a face.** The 6 bulk capacitors were a
  count nobody had derived (19.4.k).
