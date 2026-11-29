---
date: 2026-11-29
problem_type: developer_experience
category: developer-experience
module: tools
component: tooling
severity: medium
applies_when:
  - "Running a Windows-only engineering tool under Wine in the cloud container"
  - "Driving a Wine GUI with xdotool and reading results by OCR"
tags:
  - wine
  - xdotool
  - ocr
  - saturn-pcb-toolkit
  - headless
related_components:
  - docs/tools/saturn/saturn_drive.py
  - docs/tools/saturn/saturn-install.sh
---

# Driving a Windows GUI under Wine, headless

## Context

Plan U3/U4 (2026-11-29) ran Saturn PCB Toolkit V8.48 [70] under Wine in the
cloud container to size phase copper. It took five separate failures to get
one trustworthy number out of it.

## Guidance

1. **Use WineHQ, not Ubuntu's `wine` 9.0.** In this Firecracker VM, Ubuntu's
   Wine 9.0 crashed in its 32-bit loader (`SEGV_ACCERR` at `0xffc00000`).
   WineHQ stable (Wine 11.0) runs.
2. **Let `wineboot` finish.** Run `wineboot -i; wineserver -w` with no short
   timeout. A prefix cut off mid-build fails later with
   `could not load kernel32.dll`.
3. **Check the installer type before choosing silent flags.** `strings` shows
   it. Inno Setup's `/VERYSILENT` hangs an Advanced Installer package, which
   needs `/exenoui /qn` instead.
4. **With no window manager, do not move a window.** `xdotool windowmove`
   moves the X window, but Wine keeps its own idea of where the window is,
   so clicks land offset. Leave the window where Wine put it, and offset the
   click coordinates instead.
5. **Unmap the splash child window by its geometry** (`xwininfo -root -tree`).
   It stays painted over the main window.
6. **Tab rows reflow.** The tab you clicked last moves to the bottom row, so
   select a tab by a screenshot check, not by a fixed coordinate.
7. **Make the OCR fail loudly.** Accept only a single number. Bisect only
   after checking that the bracket holds. Exit on any failed read rather than
   breaking out of the loop and printing the bracket edge as a result.

## Why This Matters

Each failure in items 4, 6 and 7 gives a plausible-looking number from the
wrong field or the wrong input, not an error. The first version of the
bisect would have printed "4000 mil" as a result after an OCR failure.

## When to Apply

Any time a GUI-only tool produces a design number in this repo. Re-check
one known result after any change to the driver; the U4 check reproduced
57 A at 854.8 mil.

## Examples

- `docs/tools/saturn/saturn-install.sh`: hash-checked install.
- `docs/tools/saturn/saturn_drive.py`: field setting, OCR and bracketed
  bisection.
