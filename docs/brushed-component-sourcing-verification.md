# Active Components Compliance & Origin Analysis

**Document type: Mixed** — §§1–5 are descriptive (component origin tables); the substitution recommendation and the BOM rules for procurement are directive.

> **Note** — No compliance verdict has been reached for any row below (`WBS.md` 18.4). Fab and assembly sites in §§1–4 came from vendor pages and are uncited. Only §5 traces its entries to datasheets, and it records that no datasheet states the sites. Every unverified site and status is `UNVERIFIED — needs primary source (see TODO.md)` and **Pending**.

To satisfy defense procurement and supply chain security standards (such as **NDAA Section 889**, **DFARS 252.225-7007**, or **ITAR / EAR compliance**), silicon shall not originate from restricted entity lists or covered regions (primarily China and Russia). The regulatory texts are not yet in `REFERENCES.md`: `UNVERIFIED — needs primary source (see TODO.md)`.

Where this document and `docs/OpenSecureESC-Brushed-Specifications.md` disagree, both values are `UNVERIFIED — needs primary source (see TODO.md)` and the disagreement is stated once, in the note under §4.

## 1. Core Microcontroller & Security Root of Trust

| Component | Function | Vendor | Claimed fab / assembly (vendor page, uncited) | Compliance Status |
| :---- | :---- | :---- | :---- | :---- |
| **MSPM0G3518-Q1** | Primary Microcontroller | Texas Instruments (USA) | USA / Japan; Malaysia / Taiwan / Thailand | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **OPTIGA™ Trust M V3** | Security Element / Common Criteria | Infineon (Germany) | Dresden, Germany / Villach, Austria; Malaysia / Philippines | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |

## 2. Tier 1: Integrated H-Bridge ICs (2S–6S / 10A–20A)

| Component | Function | Vendor | Claimed fab / assembly (vendor page, uncited) | Compliance Status |
| :---- | :---- | :---- | :---- | :---- |
| **DRV8873-Q1 / DRV8874** (vendor-page family claim) | Integrated H-Bridge Driver | Texas Instruments (USA) | USA (Dallas, TX / Sherman, TX); Taiwan / Malaysia | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |

The orderable Tier-1 part on the 10 A build is the DRV8874-Q1 [63] (see §5).

## 3. Tier 2 & Tier 3: Gate Drivers & Controller Interfaces

| Component | Function | Vendor | Claimed fab / assembly (vendor page, uncited) | Compliance Status |
| :---- | :---- | :---- | :---- | :---- |
| **DRV8706-Q1** | Smart Gate Driver (Up to 37V) | Texas Instruments (USA) | USA; Taiwan / Philippines | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **DRV8718S-Q1** | Multi-Channel Gate Driver (High-V) | Texas Instruments (USA) | USA; Taiwan / Malaysia | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **LTC7010** | High-Side / Half-Bridge Driver | Analog Devices / LTC (USA) | USA (Camas, WA / Milpitas, CA); Malaysia / Philippines | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **L6387E** | Gate Driver (*Optional Spec*) | STMicroelectronics (EU) | Agrate, Italy / Crolles, France; Shenzhen, China | **Use caution / replace** (backend assembly claimed in China) — `UNVERIFIED — needs primary source (see TODO.md)` |

**Substitution Recommendation:** Replace the ST L6387E with the **Texas Instruments DRV8706-Q1** or **Analog Devices LTC7004 / LTC7010** across all builds, to keep gate drivers within US/EU supply chain directives. The L6387E backend-assembly claim is `UNVERIFIED — needs primary source (see TODO.md)`.

## 4. Power MOSFET Silicon (Discrete Power Stage)

| Component | Specs & Package | Vendor | Claimed fab / assembly (vendor page, uncited) | Compliance Status |
| :---- | :---- | :---- | :---- | :---- |
| **IPT012N08N5** | 80V, 1.2mΩ (HSOF-8) | Infineon (Germany) | Villach, Austria / Dresden, Germany; Melaka, Malaysia / Regensburg, Germany | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **IPT015N10N5** | 100V, 1.5mΩ (HSOF-8) | Infineon (Germany) | Villach, Austria / Dresden, Germany; Melaka, Malaysia / Regensburg, Germany | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **SUM70042E** | 100V, 4.2mΩ (TO-263) | Vishay Siliconix (USA) | USA (Santa Clara, CA); Migdal HaEmek, Israel / Taiwan | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **IPB072N15N3G** | 150V, 7.2mΩ (TO-263) | Infineon (Germany) | Villach, Austria; Melaka, Malaysia | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |

> **Note** — The Brushed-Specifications document differs from this one on three points, all `UNVERIFIED — needs primary source (see TODO.md)`: SUM70042E $R_{DS(on)}$ (4.0 mΩ there, 4.2 mΩ here); the L6387E status ("Non-Compliant" there, "Use caution / replace" here); and the Tier-3 gate drivers (DRV8718-Q1 and LTC7000A there; DRV8718S-Q1, LTC7004 and LTC7010 here).

## 5. Nacelle-tilt build (6S / 10 A / brushed) — parts added 2026-09-17

Rows added for `builds/6s/10A/BRUSHED_CAN_485_isolation/`. Vendor comes from each datasheet's imprint (`REFERENCES.md` tags);
fab and assembly sites are **not stated in any datasheet** and are carried
as `UNVERIFIED — needs primary source (see TODO.md)` until a vendor
country-of-origin statement or a distributor COO document is on file (`WBS.md` 18.4).
Nothing in this table may be read as a compliance verdict until then.

| Component | Function | Vendor | Wafer Fab / Primary Diffusion | Assembly & Test | Compliance Status |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **DRV8874-Q1** [63] | Tier-1 integrated brushed H-bridge (orderable; [62] is the non-Q1 twin) | Texas Instruments (USA) | see §2 row for DRV8873-Q1 / DRV8874 — same family; site not stated in [63] | as §2 | **Pending** — UNVERIFIED — needs primary source (see TODO.md) |
| **TPS54560B** [65] | 6–7 V motor/solenoid rail buck, 4.5–60 V in, 5 A | Texas Instruments (USA) | not stated in [65] — UNVERIFIED — needs primary source (see TODO.md) | not stated in [65] — UNVERIFIED — needs primary source (see TODO.md) | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **TPL7407L** [66] | Pin-brake solenoid low-side driver (2 channels paralleled), clamp to COM | Texas Instruments (USA) | not stated in [66] — UNVERIFIED — needs primary source (see TODO.md) | not stated in [66] — UNVERIFIED — needs primary source (see TODO.md) | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **AEAT-8800-Q24** [64] | Remote worm-shaft absolute magnetic encoder (off-board, SPI/SSI) | Broadcom (imprint "Copyright © 2016–2017 by Broadcom"; HQ location not stated in [64]) | not stated in [64] — UNVERIFIED — needs primary source (see TODO.md) | not stated in [64] — UNVERIFIED — needs primary source (see TODO.md) | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |

## Verification Summary & BOM Rules for Procurement (directive)

> **Note** — No component in this document has a verified country-of-origin verdict (`WBS.md` 18.4).

- **Core architecture:** the TI MSPM0 MCU, the OPTIGA Trust M V3 security chip and the Infineon OptiMOS power MOSFETs are claimed to originate from fabs and packaging facilities in the United States, Western Europe, Israel, Taiwan, Thailand and Malaysia. This claim is `UNVERIFIED — needs primary source (see TODO.md)`.
- **Gate driver standardization:** standardize on TI's automotive driver suite (**DRV8706-Q1** and **DRV8718S-Q1**) or Analog Devices drivers rather than generic European drivers (such as ST's L6387E), so that backend assembly remains outside China.
- **Traceability:** require a **Certificate of Origin (COO)** from the authorized distributor (for example Arrow, Mouser, Digi-Key) for each batch reel before PCB assembly, for OSHWA and government/industrial supply chain verification.
