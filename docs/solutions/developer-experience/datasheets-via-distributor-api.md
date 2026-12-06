---
date: 2026-11-29
problem_type: developer_experience
category: developer-experience
module: sourcing
component: tooling
severity: medium
applies_when:
  - "A part must be selected and cited, but the manufacturer's site blocks automated fetches"
  - "Collecting stock status or country of origin for BOM lines"
tags:
  - sourcing
  - digikey-api
  - datasheets
  - bot-blocking
related_components:
  - builds/6s/70A/CAN_485_faraday_faceted/README.md
---

# Get manufacturer datasheets through a distributor API

## Context

In plan U4 (2026-11-29), every manufacturer site tried refused automated
access. TDK returned "Access Denied", and Murata's pages were JavaScript
shells. KEMET's old host had an expired TLS certificate, Würth showed a
JavaScript challenge, and Keystone returned 403. The DigiKey Product
Information API (v4) got past all of them.

## Guidance

1. **Use the API to find parts, never to cite them.** Its parameters (for
   example "Thickness (Max)") are distributor data. Shortlist with them, then
   cite only the manufacturer's PDF (AGENTS.md §1.1).
2. **Follow the API's `DatasheetUrl`.** It often points to a host that serves
   the PDF to a script: KEMET's datasheets moved to `yageogroup.com`, and
   Belden's to `catalog.belden.com`. DigiKey's own `mm.digikey.com` mirror
   also serves some. Add those hosts to the network allowlist.
3. **Country of origin is not in the v4 data.** Its `Classifications` hold
   REACH, RoHS, MSL, ECCN and HTS code only. Get origin some other way.
4. **"No quantity returned" is not zero stock.** Some part numbers come back
   with no `QuantityAvailable` field.
5. **Keep credentials out of files.** The token flow takes the client secret
   in the request body, which the environment's header-only credential form
   cannot inject. Hold the secret in memory for one command. Never write it
   to the repo, the scratchpad or an environment variable.
6. **Check a "nominal" dimension before passing it.** Belden lists 8013's
   diameter as nominal only, so its height stays UNVERIFIED under a
   tolerance-included cap.
7. **Distributor current ratings can be wrong or ambiguous** (2026-12-06,
   WBS 19.4.ab). DigiKey listed Würth 74438336100 as Isat 2.35 A and 1.2 A
   rated current; its PDF gives 1.55 A (10 % drop), 3 A (30 % drop) and
   1.65 A. An inductor's "Isat" in the API does not say which inductance
   drop it means. Shortlist from the API, then read the drop definition and
   the L-versus-current curve in the PDF.
8. **The API takes `Offset + Limit ≤ 300`.** Use the manufacturer filter
   (`FilterOptionsRequest.ManufacturerFilter`, for example Coilcraft 2457,
   TDK 445, Würth 732) and several keyword spellings to cover a large family.
9. **Sites that refuse the container may serve the owner.** The Würth PDFs
   came from the owner's browser when the container's fetch was refused.

## Why This Matters

Without this route the bulk capacitor and the phase conductor would have
stayed unselected. With it, both were cited from the manufacturers' own PDFs
in one sprint.

## When to Apply

Any BOM selection or height, stock or origin check, before asking the owner
to download PDFs by hand.

## Examples

- KEMET C1210C335K5RACAUTO: the API gave 1.90 mm max; the PDF confirmed code
  FM, 1.70 ± 0.20 mm (REFERENCES [71]).
- Belden 8013: the API gave its `DatasheetUrl`; the PDF gave the nominal
  diameter and DCR (REFERENCES [72]).
