---
date: 2026-11-29
problem_type: developer_experience
category: developer-experience
module: symbols
component: tooling
severity: medium
applies_when:
  - "Reading a land-pattern or dimension table from a datasheet PDF"
  - "pdftotext -layout output shows values that do not line up with their rows"
tags:
  - datasheets
  - land-pattern
  - pdftotext
  - footprints
related_components:
  - symbols/tools/gen_70a_u5_footprints.py
  - docs/datasheets/wslp.pdf
---

# Read merged datasheet table cells from the image, not the text

## Context

Plan U4/U5 (2026-11-29) read the Vishay WSLP2512 "Solder Pad Dimensions"
table ([23] p. 2). In `pdftotext -layout` output, the a, b and l values for
the low-resistance rows sit between rows. Nothing in the text says which
rows a merged cell spans.

## Guidance

- When a value in `pdftotext -layout` output is not clearly on one row,
  render the page (`pdftoppm -f N -l N -r 110 -png`) and read the table
  image.
- Record which rows a merged cell spans. For WSLP2512, a = 0.120 in, b =
  0.145 in and l = 0.050 in cover both the 0.0005–0.00099 Ω and the
  0.001–0.0049 Ω rows. That one fact showed that the 50 A build's 1 mΩ land
  was also wrong (TODO 19.4.m).
- Check the reading against a second source: a KiCad IPC-7351 stock land,
  or a physical sanity check such as the land covering the body length.
- Some figures in a datasheet exist only as images, such as Toshiba's
  package drawings ([49] pp. 8–9). Read those the same way.

## Why This Matters

A misread merged cell gives a land that looks plausible, renders in KiCad and
passes DRC, yet fails at soldering. Only the image shows the span.

## When to Apply

Every footprint taken from a datasheet table, and every dimension or rating
taken from a table with merged or wrapped cells.

## Examples

- WSLP2512 0.5 mΩ: 3.05 × 3.68 mm pads with a 1.27 mm gap. KiCad's stock
  R_2512 land is 1.225 × 3.35 mm, which does not fit.
- KEMET 1210, Table 3: C is the distance from the part's centre to each pad's
  centre. Reading it as a centre-to-centre span leaves a 0.35 mm gap under a
  3.2 mm body, which the physical check rules out.
