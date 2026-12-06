# Open-Source Hardware Brushed ESC Platform Architectural & Component Framework

**Document type: Mixed** — §1–§3 and §4.1 are descriptive (framework as drafted); §4.2 is directive.

## Executive Summary

> **Note** — Citation status (2026-11-30). Only claims re-verified from a primary
> datasheet held in `docs/datasheets/` are relied on (`AGENTS.md` §1.1). Verified so
> far: the Tier-1 bridge, the **DRV8874-Q1** (`REFERENCES.md` [62] and [63]; first
> instance `builds/6s/10A/BRUSHED_CAN_485_isolation/`), the MSPM0G3518-Q1 [44] and the
> OPTIGA™ Trust M [45]. Every Tier-2/Tier-3 figure and every fab, assembly or compliance
> claim below is `UNVERIFIED — needs primary source (see TODO.md)`; the earlier local bibliography was removed because its numbers collided
> with `REFERENCES.md`. Correction from [63] §6.5: the Tier-1 bridge has **100 mΩ typ /
> 120 mΩ max per high-side and per low-side FET** (about 200 mΩ HS+LS, 240 mΩ worst case),
> not an "integrated 45 mΩ (total H-bridge)".

This document defines a scalable, OSHWA-certifiable (Open Source Hardware Association) Electronic Speed Controller (ESC) architecture designed for brushed DC motors. The framework scales across operating voltages from **2S to 12S LiPo (8.4V – 50.4V)** and continuous current loads from **10A to 120A+**.
To avoid re-engineering core system logic, all framework variants share a unified digital and security architecture:

- **Microcontroller Unit (MCU):** Texas Instruments MSPM0G3518-Q1
- **Root of Trust / Security Element:** Infineon OPTIGA™ Trust M V3 (utilizing $I^2C$ Shielded Connection)

Additionally, this framework specifies an adaptable thermal topology supporting both open-frame **Air (Finned)** cooling and sealed **Conductive Strip (Marine)** cooling, along with strict component sourcing guidelines to ensure supply chain compliance and eliminate single-source dependencies on restricted entities.

## 1. Modular Power Tier Topologies

A single monolithic H-bridge driver cannot cover the entire range from 2S/10A (84W) to 12S/120A (6,000W+) efficiently. The framework establishes three power-tier topologies while keeping pinout configurations and firmware abstractions consistent.

| Feature / Metric | Tier 1 (Low Power) | Tier 2 (Mid Power) | Tier 3 (High Power) |
| :---- | :---- | :---- | :---- |
| **Voltage Range** | 2S – 6S (8.4V – 25.2V) | 2S – 8S (8.4V – 33.6V) | 2S – 12S (8.4V – 50.4V) |
| **Current Rating** | 10A – 20A Continuous | 20A – 60A Continuous | 60A – 120A+ Continuous |
| **Topology** | Monolithic IC H-Bridge | Discrete N-FETs + Integrated Gate Driver | Discrete High-V N-FETs + Dual Drivers |
| **Primary Driver / Bridge** | TI DRV8874-Q1 [63] | TI DRV8706-Q1 (UNVERIFIED — needs primary source (see TODO.md)) | TI DRV8718-Q1 / ADI LTC7000A (UNVERIFIED — needs primary source (see TODO.md)) |
| **Power MOSFETs** | Integrated Internal FETs | Infineon IPT012N08N5 (HSOF-8) (UNVERIFIED — needs primary source (see TODO.md)) | Infineon IPT015N10N5 / Vishay SUM70042E (UNVERIFIED — needs primary source (see TODO.md)) |
| **Current Sensing** | Integrated Driver Analog Output | Low-Side Shunt + Internal MCU OPA | Inline Phase Shunt / Dedicated CSA |
| **Target Application** | Robotics, Aux Drives, Small Rovers | Medium UGVs, Heavy Actuators | Heavy UGVs, Marine Thrusters, Winches |

## 2. Integrated Circuit & Active Silicon Specifications

### 2.1 Microcontroller & Security Root of Trust

- **MCU: TI MSPM0G3518-Q1**
  - Arm® 32-bit Cortex®-M0+ running at up to 80 MHz.
  - Integrated advanced control PWM timers, high-speed 12-bit ADCs, zero-drift Operational Amplifiers (OPAs), and Analog Comparators (COMPs).
- **Root of Trust: Infineon OPTIGA™ Trust M V3**
  - Common Criteria EAL6+ certified hardware security controller ([45] p.1 "Features").
  - Secure key storage, cryptographic identity verification, and anti-tamper authentication for firmware integrity and device pairing.

### 2.2 Tier 1: Integrated H-Bridge IC (2S – 6S / 10A – 20A)

- **TI DRV8874-Q1 [63]** (the non-Q1 twin is [62]):
  - 4.5–37 V operating supply; 100 mΩ typ / 120 mΩ max $R_{DS(on)}$ per FET (high-side and low-side each); 6 A peak ([63] §6.5).
  - Provides direct PWM/PH-EN interfaces, an integrated current-sense proportional output, and protections (OCP, TSD, UVLO).

### 2.3 Tier 2 & Tier 3: Discrete MOSFET & Gate Driver Options

The figures in this subsection came from vendor product and datasheet-mirror pages (TI product pages for DRV8706-Q1 and DRV8718-Q1, ADI product page for LTC7000A, Infineon datasheets for IPT012N08N5, IPT015N10N5 and IPB072N15N3, Vishay document 63052 for SUM70042E). None is held locally.

- **Smart Gate Drivers:**
  - **TI DRV8706-Q1 (Tier 2):** 37V operating gate driver with integrated current sense amplifier, programmable gate drive currents (for EMI tuning), and charge pump. `UNVERIFIED — needs primary source (see TODO.md)`
  - **TI DRV8718-Q1 (Tier 3):** Automotive 40V, 8-channel smart gate driver with integrated wide common-mode inline current sense amplifiers. `UNVERIFIED — needs primary source (see TODO.md)`
  - **ADI LTC7000A (Tier 3 Alternative):** High-side N-channel MOSFET gate driver operating up to 135V, featuring an internal charge pump for 100% duty-cycle operation and adjustable overcurrent protection. `UNVERIFIED — needs primary source (see TODO.md)`
- **Discrete N-Channel Power MOSFETs:**
  - **Infineon IPT012N08N5 (80V, 1.2 mΩ, HSOF-8):** OptiMOS 5 Power Transistor, 80V breakdown voltage, 1.2 mΩ maximum $R_{DS(on)}$, 400A continuous drain current ($T_C=25^\circ\text{C}$), in an HSOF-8 (TO-LL) package. `UNVERIFIED — needs primary source (see TODO.md)`
  - **Infineon IPT015N10N5 (100V, 1.5 mΩ, HSOF-8):** OptiMOS 5 Power Transistor, 100V breakdown voltage, 1.5 mΩ typical / 1.6 mΩ maximum $R_{DS(on)}$, 300A continuous drain current ($T_C=25^\circ\text{C}$), in an HSOF-8 package. `UNVERIFIED — needs primary source (see TODO.md)`
  - **Vishay SUM70042E (100V, 4.0 mΩ, TO-263 / D²PAK):** N-Channel 100V TrenchFET power MOSFET, 4.0 mΩ maximum $R_{DS(on)}$ at $V_{GS}=10\text{V}$, 150A continuous drain current in a surface-mount / hand-solderable TO-263 package. `UNVERIFIED — needs primary source (see TODO.md)`
  - **Infineon IPB072N15N3G (150V, 7.2 mΩ, TO-263):** OptiMOS 3 Power Transistor, 150V breakdown voltage, 7.2 mΩ maximum $R_{DS(on)}$ in a TO-263 package. `UNVERIFIED — needs primary source (see TODO.md)`

## 3. Dual Cooling Thermal Implementation Strategy

To allow a single printed circuit board (PCB) design to serve open-air and sealed/marine applications, the physical component layout uses a top-bottom functional separation.

### 3.1 PCB Layout Strategy

1. **Top Side:** MCU, OPTIGA Trust M V3, gate drivers, passive filters, communications (CAN/RS485/UART), and signal routing.
2. **Bottom Side:** Power MOSFETs (HSOF-8 or D²PAK) and high-current power traces.
3. **Thermal Via Array:** A matrix of 0.3mm plugged/capped thermal vias under all MOSFET drain pads, transferring heat efficiently across internal 2oz or 3oz copper layers.

### 3.2 Thermal Interface Architectures

```text
AIR COOLED (OPEN FRAME / FINNED)          SEALED / MARINE (CONDUCTIVE STRIP)

+-----------------------------------+     +-----------------------------------+
|  Top Components, MCU & Logic      |     |  Top Components, MCU & Logic      |
+-----------------------------------+     +-----------------------------------+
|  PCB (4-Layer, 2oz/3oz Copper)    |     |  PCB (4-Layer, 2oz/3oz Copper)    |
+-----------------------------------+     +-----------------------------------+
| Bottom MOSFETs (Bare Thermal Pad) |     | Bottom MOSFETs (Bare Thermal Pad) |
+-----------------------------------+     +-----------------------------------+
| Thermal Gap Pad (1.5mm - 3.0mm)   |     | High-K Thermal Interface Pad      |
+-----------------------------------+     +-----------------------------------+
| Anodized Aluminum Finned Heatsink |     | Aluminum/Copper Spreader Bar      |
+-----------------------------------+     +-----------------------------------+
                                          | Sealed Enclosure / Cold Plate     |
                                          +-----------------------------------+
```

- **Air Cooling (Open Frame):** Anodized aluminum finned heatsink mounted to the bottom layer via an electrically insulating thermal gap pad.
- **Conductive Strip Cooling (Marine / Sealed):** Flat aluminum or copper spreader plate bolted directly against the MOSFET thermal pad array. Heat transfers from the spreader plate to the vessel hull, chassis, or liquid cold-plate.
- **Environmental Protection:** Conformal coating (IPC-CC-830 acrylic or silicone) applied across top-side logic components, leaving bottom thermal contact surfaces uncoated.

## 4. Supply Chain Compliance & Component Origin Verification

To satisfy supply chain standards (e.g., NDAA Section 889, DFARS 252.225-7007, EAR/ITAR rules), active components shall not originate from restricted entity lists or covered regions (primarily China and Russia). The regulatory texts are not yet in `REFERENCES.md`: `UNVERIFIED — needs primary source (see TODO.md)`.

### 4.1 Active Component Sourcing & Fab Compliance Matrix

The site claims below came from vendor pages and are uncited. No compliance verdict has been reached for any row. The same matrix in `docs/brushed-component-sourcing-verification.md` disagrees with this one on the L6387E status ("Non-Compliant" here, "Use Caution / Replace" there), on the SUM70042E $R_{DS(on)}$ (4.0 mΩ here, 4.2 mΩ there), and on the Tier-3 parts (DRV8718-Q1 and LTC7000A here; DRV8718S-Q1, LTC7004 and LTC7010 there). All of these values are `UNVERIFIED — needs primary source (see TODO.md)`.

| Component | Function / Spec | Vendor | Claimed fab / assembly (vendor page, uncited) | Compliance Status |
| :---- | :---- | :---- | :---- | :---- |
| **MSPM0G3518-Q1** | Primary Microcontroller | Texas Instruments (USA) | USA / Japan; Malaysia / Taiwan / Thailand | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **OPTIGA™ Trust M V3** | Root of Trust Security | Infineon (Germany) | Germany / Austria; Malaysia / Philippines | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **DRV8874-Q1 [63]** | Integrated H-Bridge IC | Texas Instruments (USA) | not stated in [63] | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **DRV8706-Q1** | Smart Gate Driver (37V) | Texas Instruments (USA) | USA; Taiwan / Philippines | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **DRV8718-Q1** | Multi-Channel Driver | Texas Instruments (USA) | USA; Taiwan / Malaysia | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **LTC7000A** | High-Side Gate Driver (135V) | Analog Devices (USA) | USA (CA / WA); Malaysia / Philippines | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **L6387E** | Gate Driver (*Alternative*) | STMicroelectronics (EU) | Italy / France; Shenzhen, China | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **IPT012N08N5** | MOSFET 80V, 1.2mΩ | Infineon (Germany) | Austria / Germany; Malaysia / Germany | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **IPT015N10N5** | MOSFET 100V, 1.5mΩ | Infineon (Germany) | Austria / Germany; Malaysia / Germany | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **SUM70042E** | MOSFET 100V, 4.0mΩ | Vishay Siliconix (USA) | USA (Santa Clara, CA); Israel / Taiwan | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |
| **IPB072N15N3G** | MOSFET 150V, 7.2mΩ | Infineon (Germany) | Austria / Germany; Malaysia | **Pending** — `UNVERIFIED — needs primary source (see TODO.md)` |

### 4.2 Procurement & Design Verification Rules

1. **Driver Standardization:** Do not use the STMicroelectronics L6387E (up to 600V driver) while its backend packaging in China is unresolved (`UNVERIFIED — needs primary source (see TODO.md)`). Standardize all gate drivers on Texas Instruments (DRV series) and Analog Devices (LTC series) components.
2. **Traceability:** Before manufacturing, obtain a Certificate of Origin (COO) for all silicon lots from authorized distributors (e.g., Arrow, Mouser, Digi-Key).
3. **OSHWA Certification Alignment:** All schematic, Gerber, and BOM files shall publish full manufacturing part numbers (MPNs) alongside verified non-restricted distributor SKUs.
