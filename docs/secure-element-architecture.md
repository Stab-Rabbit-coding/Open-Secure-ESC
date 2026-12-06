# Secure Element Architecture — OPTIGA™ Trust M + MSPM0G3518-Q1 AESADV

**Document type: Mixed** — §1–§3 and §6 are descriptive; the findings of §4, O-01 to O-05 of §5 and the open items of §7 state directives (shall).

**Status:** design record, 2026-08-10; **revised 2026-08-22** to describe the
project MCU on the schematic (see `WBS.md` §13).
**Applies to:** all builds that use `U1` = **MSPM0G3518-Q1** with `U2` = OPTIGA™ Trust M. The pin numbers of §6 and §6.1 are those of package PM (LQFP-64, the `builds/6s/50A/CAN_485_faraday` baseline); the standard package since 2026-09-06 is RHB (VQFN-32, `README.md`), whose pins are in `symbols/specs/MSPM0G3518_Q1_RHB.json`.
**Governing rules:** `AGENTS.md` §1–§5. Every claim below is either traced to a
primary source in `REFERENCES.md` or explicitly marked `UNVERIFIED` / `OPEN`.

This document is the "full split and security-monitor budget" referenced by
`symbols/specs/OPTIGA_TRUST_M.json`, `symbols/specs/MSPM0G3518_Q1_PM.json`, and
the corresponding `.kicad_sym` Description properties.

---

## 1. Why a secure element, and why not a TPM (descriptive)

The ESC needs an **independent hardware root of trust**: a key store whose
private keys cannot be extracted by compromising the application MCU, and which
can prove the board's identity to a peer.

Three options were considered across this repo's history:

| Option | Verdict | Reason |
| --- | --- | --- |
| Discrete TPM 2.0 (Infineon SLB9672, [2]) | **Dropped 2026-08-03** | Full TPM 2.0 stack (TSS, PCRs, attestation state machine) is far more machinery than an ESC needs, and it consumed an LPSPI channel. See `WBS.md` 4.1 / 11.3. |
| On-chip MCU AES engine alone (MSPM0G3518-Q1 AESADV, [44]) | **Insufficient alone** | Symmetric-only. See §1.1. |
| **Secure element (OPTIGA™ Trust M, [45])** | **Selected** | Supplies exactly the asymmetric layer the MCU lacks, over I²C, in a 3 mm × 3 mm (0.118 in × 0.118 in) package. |

**The Trust M is not a reinstatement of the SLB9672.** It is a different device
class. A TPM is a platform-integrity module built around PCRs and attestation; a
secure element is a key vault with a crypto engine. The Trust M reuses only the
schematic designator `U2` that the SLB9672 vacated. Its datasheet, pin count
and justification are independent of which MCU it talks to over I²C.

### 1.1 The gap the MCU's own AES engine cannot close

The MSPM0G3518-Q1's `AESADV` peripheral provides an AES-128/256 accelerator
with GCM support and a hardware-backed `Keystore` for up to four AES keys
([44] p.1 "Features"; §8.20/§8.21 exist as device sections per [44] p.5 TOC).
The wider MSPM0 platform security architecture — Customer Secure Code (CSC),
Boot Image Manager (BIM), the Keystore's access model, and a hardware
monotonic counter — is described in [40] (SLAAE29A). Per [40] p.2 Table 1-1:
"Only CSC can configure keys into Keystore and the main application can
configure the crypto engine (AES) to use one of the stored keys but can never
access any stored keys." [40] also states plainly that **SHA2-256 and ECDSA
P-256 exist only as software libraries on MSPM0** — "Only supported via
software in MSPM0 devices" (p.2 Table 1-1) — with **no hardware acceleration**
for either, and **no certificate-handling command** anywhere in the cited
material.

That means the MSPM0's on-chip crypto structurally cannot cheaply perform:

- public-key **device authentication** with hardware-accelerated signing
  (proving identity to a party that holds no shared secret);
- **key agreement** with a peer it has never met;
- any form of certificate validation.

A firmware-only ECDSA-P256/SHA-256 software stack is *possible* on the MSPM0
(the SDK libraries exist per [40]), but it runs on the Cortex-M0+ core with no
hardware acceleration, has no protection against key extraction beyond
ordinary flash-read protection, and cannot replicate the Trust M's
fab-provisioned, non-exportable private key or its certificate store. This
repo's design does not attempt to substitute software ECDSA for the Trust M.

---

## 2. Division of labour (descriptive)

| Concern | Device | Rationale |
| --- | --- | --- |
| Device identity, ECDSA signature over a fab-provisioned private key | **Trust M** | Private key never leaves the SE; provisioned at Infineon's fab with the public key signed by a customer CA ([45] p.11 §2 Note). |
| Certificate storage / trust anchors | **Trust M** | 4 × X.509 slots, 3 × trust-anchor slots ([45] p.10 Fig. 1). |
| Ephemeral session-key agreement (ECDHE + KDF) | **Trust M** | ECC NIST P-256/384/521, Brainpool r1, HKDF SHA-256/384/512, TLS v1.2 PRF ([45] pp. 8–9 Table 4). |
| **Per-frame message authentication (hot path)** | **MSPM0 `AESADV`** | AES-128/256 CMAC-class authentication in hardware on the MCU, no I²C round trip to the Trust M, no security-monitor throttle. |
| Session-key custody during flight | **MSPM0 `AESADV` key registers, loaded by software** — custody design `OPEN`, see C-08 | A runtime-negotiated session key cannot enter a Keystore slot: slots are written only while Customer Secure Code runs and stay locked until the next boot reset ([39] §15.2 p. 941). Software writes it to the write-only KEY0–KEY7 registers instead ([39] §13.2.1 p. 832, Table 13-40 p. 888). See C-08 below. |

The one-sentence version: **the Trust M decides *who you are* once; the MCU's
own AES engine proves *this frame is from you* continuously.**

Keystore constraints on the session-key row:

- The MSPM0G3518-Q1's Keystore is CSC-configured only ([40] p.2 Table 1-1;
  [39] §15.2 p. 941). The `AESADV` engine also accepts a key written by
  software to KEY0–KEY7, unless a Keystore transfer has already loaded one
  (STATUS.KEYWR, [39] §13.2.1 p. 832) — see C-08.
- The Keystore holds 4 AES key slots ([44] p.1). See §4 C-08 / `WBS.md`
  13.1.f for the headroom analysis.

---

## 3. The security-monitor budget — the constraint that shapes the design (descriptive)

This is the single most important integration constraint, and it is the reason
the hot path *cannot* live on the secure element. The numbers below come
from [45], not from whichever MCU is on the other end of the I²C bus.

The Trust M contains a security monitor that throttles operations it classes as
**protected** ([45] p.28 §7.1–§7.2, read from the local verified copy):

> `t_max` is set to 5 seconds (± 5%) … One protected operation … per `t_max`
> period. In other words it must not allow more than one out of the protected
> operations per `t_max` period (worst case).

The protected events are ([45] p.28 Table 19):

| Event | Triggered by |
| --- | --- |
| Decryption failure | Failed integrity check during protected update |
| Key derivation | `DeriveKey` on a **persistent** data object |
| **Private key use** | Any internal service using an SE-hosted private key **except** temporary keys from session context |
| Secret key use | Any use of an SE-hosted symmetric key, except session-context temporaries |
| Suspect system behaviour | Internal consistency check failure |

**Design consequences, in order of importance:**

1. **Device authentication is a boot-time event, not a runtime one.** An ECDSA
   signature with the fab-provisioned identity key is "private key use" — one
   per 5 s, worst case. Authenticating per frame, per command, or even per
   second is impossible by construction.
2. **The motor-control hot path shall never call the Trust M.** A 6s/50 A ESC
   updating at kHz rates would exceed the budget by three orders of magnitude
   and be throttled into failure. The MCU's own AES engine carries the hot
   path; this is a hard architectural boundary, not a preference.
3. **Session-context keys are exempt.** The exemption for "temporary keys from
   the session context" is what makes an ECDHE handshake practical: the
   ephemeral key operations inside an established session context are not
   counted as protected operations. The *identity* key use that bootstraps the
   session is.
4. **Re-keying is expensive.** Because re-authentication costs a ≥5 s budget
   slot, sessions are necessarily long-lived, which raises the value of the
   session key and argues for deriving successive MCU-side keys from a KDF
   ladder rather than repeatedly returning to the SE.

---

## 4. Cryptographic assessment (directive findings)

Findings from a cryptographic review of the combined design. Severity is
engineering judgment; the underlying facts are cited.

### C-01 — AES-128 ceiling on the authenticated hot path (RESOLVED 2026-08-10)

The hot-path engine of the earlier MCU was AES-128 only. The MSPM0G3518-Q1
was selected to provide an "AES-128/**256** accelerator with support for GCM"
([44] p.1 "Features"), per the owner: *"I'd rather have AES-256 than be
limited to 128"* (selection record:
`docs/HANDOFF-mcu-swap-s32k144-to-mspm0g3518.md` §1). The hot path can run at
AES-256 if firmware configures it to. 128-bit symmetric strength remains
adequate well beyond 2030 under current NIST guidance, so this was a strength
upgrade, not a fix for a broken design.

### C-02 — No post-quantum algorithm anywhere in the chain; the identity key cannot be rotated to one (Medium, one-way door)

Neither the MSPM0's `AESADV`/software crypto nor the Trust M offers ML-KEM
(FIPS 203), ML-DSA (FIPS 204), or SLH-DSA (FIPS 205). The Trust M's crypto set
is classical ECC/RSA ([45] pp. 8–9 Table 4); [40] describes only classical
software ECDSA-P256/SHA-256 on the MSPM0 side.

The aggravating factor is **immutability**: the identity private key and its
X.509 certificate are generated and provisioned **at Infineon's fab** ([45] p.11
§2 Note). A field firmware update cannot migrate that key to a PQC algorithm,
and this is true regardless of which MCU sits next to the Trust M.
Crypto-agility for device identity therefore requires a **hardware** change.

Mitigating: session keys are ephemeral (ECDHE), so "harvest-now-decrypt-later"
exposure is bounded to identity and attestation, not to bulk flight data — and
the bus is not confidential in the first place (see O-02). This is filed as a
known, accepted limitation of the device class, not a blocker.

### C-03 — Authentication alone does not stop replay; a freshness value is required (High, OPEN)

AES CMAC-class authentication authenticates *content*, not *recency*. Without a
freshness input, a recorded valid frame replays as a valid frame — which on a
motor-control bus means a recorded throttle command can be re-injected. This
holds regardless of which MCU computes the MAC.

The Trust M's 4 monotonic counters ([45] p.10 Fig. 1) are boot/session-scale
objects and are far too slow to serve as a per-frame freshness source (each use
risks the §3 budget). The MSPM0 has its own hardware monotonic counter ([40]
p.37 §4.7) intended for firmware anti-rollback, not per-frame freshness at
control-loop rates; using it per-frame has not been evaluated and is not
assumed to be appropriate.

**Required:** a monotonically increasing freshness value inside the
MCU-authenticated payload, maintained by firmware and reset only on
re-authentication. **This is a firmware design obligation and is not yet
specified.** Tracked in `WBS.md` §12.3.

### C-04 — CAN-FD frame budget forces MAC truncation (Medium, design decision required)

CAN-FD carries at most 64 byte of payload: [44] §8.27 p. 91, "Full support
for 64-byte CAN-FD frames", on a controller "compliant to ISO 11898-1:2015".
This is a protocol-level (ISO 11898-1, [6]) limit, not a silicon-specific
one. The governing ISO text [6] is cited for the protocol
itself but is paywalled and its clause content is `UNVERIFIED` in
`REFERENCES.md`.

A full 128-bit CMAC is 16 byte — 25% of a maximum-size frame, and it does not
fit at all alongside useful data in a classic 8-byte frame.

**Firmware truncates the tag; `AESADV` has no truncation option for CMAC**
(settled 2026-12-05 from the TRM, `WBS.md` 13.1.i (b)). The engine lists
CBC-MAC and CMAC as authentication-only modes ([39] §13.1 p. 831). The CTRL
register, which sets every mode, has no tag-length field for CBC-MAC or CMAC
([39] Table 13-52 pp. 900–902). Its only length field, CCMM, applies to CCM,
and even there "the engine always returns a 128-bit authentication field" and
the CPU selects the valid bytes ([39] p. 901; §13.2.4.8.1 step 7h p. 850).
The CMAC subkey XOR on the last block uses keys pre-calculated by software
and loaded into the GHASH_Hx and GCMCCM_TAGx registers ([39] Tables 13-36
and 13-32, pp. 884 and 880).

The security math is unchanged either way: truncating to 32 bit gives a 2⁻³²
per-attempt forgery probability. On a bus an attacker can hammer, that is
**not** sufficient on its own — pair it with a verification-failure rate limit or lockout, or the effective security degrades to the attacker's
attempt rate. **The chosen `MAC_LENGTH` and the failure-handling policy are not
yet decided.** Tracked in `WBS.md` §12.3.

### C-05 — MSPM0 clock/power-mode restrictions on `AESADV` execution (Medium; facts settled 2026-12-05, timing budget open)

[44] §8.20 p. 89 states that `AESADV` is "Supported in RUN and SLEEP (see
the Operating Modes section of the device technical reference manual)". The
TRM sends the per-peripheral answer back to the datasheet ([39] §2.1.2.6
p. 193), which gives it in Table 8-1 ([44] p. 76):

- `AESADV` is a PD1 peripheral. It is available (OPT) in RUN0–2 and
  SLEEP0–2, and **OFF in STOP0–2, STANDBY0–1 and SHUTDOWN**.
- OFF means "fully powered off … and no configuration information is
  retained" ([44] p. 75). A key written by software, the IV and any
  intermediate tag are lost on entry to STOP or STANDBY. The Keystore (PD0)
  stays available down to STANDBY1, so a Keystore key can be transferred
  again after wake; a software-loaded session key has to be written again
  from wherever firmware holds it (C-08).
- `AESADV` runs from MCLK ([39] §2.8.1 p. 426). MCLK to PD1 is 80 MHz in
  RUN0 and SLEEP0 and 32 kHz in RUN1–2 and SLEEP1–2 ([44] Table 8-1 p. 76).
  [39] Ch. 13 states no clock limit of its own. A 128-bit-key block takes
  76 cycles ([39] Table 13-1 p. 832): 0.95 µs at 80 MHz, but about 2.4 ms at
  32 kHz.

**The per-frame MAC budget shall assume RUN0 or SLEEP0.** Any low-power mode
used in flight shall be checked against the loss of `AESADV` state. The
control-loop timing budget that uses these figures is not yet written
(`WBS.md` §12.3).

### C-06 — Enable the Shielded Connection on the I²C link (High, OPEN)

The session key agreed by the Trust M must reach the MCU's crypto engine, and
the path between them is a 2-wire I²C bus on an exposed board. Plain I²C is
trivially probed. The Trust M supports an encrypted **Shielded Connection** and
holds a platform binding secret for exactly this purpose ([45] p.1 "Features";
p.10 Fig. 1). This requirement is on the Trust M side of the link and does not
depend on which MCU is the I²C controller; the physical link is
`U1` (MSPM0G3518-Q1) pins 8/9 (`SE_I2C_SCL`/`SE_I2C_SDA`) — see §6.

**The Shielded Connection shall be enabled and the platform binding secret provisioned**, or the asymmetric layer buys nothing against an attacker with
board access — they simply read the session key off SDA. Tracked in
`WBS.md` §12.3.

### C-07 — RSA-1024 is present in the device's capability set and shall not be used (Low, policy)

The Trust M supports RSA 1024 and 2048 ([45] pp. 8–9 Table 4). RSA-1024 is below
every current minimum. Device identity should use **ECC P-256 minimum, P-384
preferred**. The provisioning profile shall pin the curve explicitly rather than
accepting a device default. Tracked in `WBS.md` §12.3.

### C-08 — (added 2026-08-22) custody of the runtime session key is undesigned (High, OPEN)

**Settled 2026-12-05 from the TRM** (`WBS.md` 13.1.i (a)):

- **A runtime session key cannot enter a Keystore slot.** "Key configuration
  operations are permitted only while customer secure code is executing.
  Subsequently, the keystore configuration is locked", and the Keystore holds
  its keys "until a subsequent boot reset" ([39] §15.2 p. 941). This matches
  [40] p.2 Table 1-1, "Only CSC can configure keys into Keystore". Reading 2
  of the 2026-08-22 text (re-provisioning a slot at run time) is therefore
  excluded.
- **Software can load a key straight into `AESADV`** by writing KEY0–KEY7,
  32 bits at a time ([39] §13.2.1 p. 832). The KEY registers are write-only
  ([39] Table 13-40 p. 888). Once a Keystore transfer has completed, the
  engine sets STATUS.KEYWR and refuses software key writes until a module
  reset, which clears the key ([39] §13.2.1 p. 832). Reading 1 is the
  available path.
- **Nothing in hardware hides the key while it is in SRAM.** The [44] §8.18
  SRAM firewall is "SRAM write-execute mutual exclusion". The TRM describes
  it as RW-only and RX-only SRAM regions ([39] §2.5.26–2.5.27 pp. 278–279)
  and describes no SRAM read restriction. [39] §2.4.4 p. 241 refers SRAM
  write protection to a "Global Security Controller" chapter, which SLAU846E
  does not contain; any further SRAM protection there is UNVERIFIED — needs
  primary source (see TODO.md).

**Still open (design, not a source question):** the session key travels from
the Trust M over I²C (C-06), sits in SRAM, and is then written to KEY0–KEY7.
The design shall state how long the SRAM copy lives, when it is zeroed, how
debug access is locked (`WBS.md` 12.5.ag), and how the key is re-written
after STOP or STANDBY (C-05). Until that design exists, the "Session-key
custody during flight" row in §2 is a placeholder, not a verified design.
Tracked in `WBS.md` §12.3.

---

## 5. OT / ICS perspective (directive findings)

**Framing caveat, stated up front:** IEC 62443 and NIST SP 800-82 govern
*industrial* automation and control systems. A UAV propulsion bus is **not** in
their scope, and this design is not claiming IEC 62443 compliance. The framework
is used here only as a *structured lens* — it asks the right questions about a
command-and-control bus attached to a physical actuator. Airworthiness
obligations are governed by separate authority and are out of scope for this
document.

With that caveat, mapping the ESC bus to a Purdue-style hierarchy:

| Analogue level | This design |
| --- | --- |
| L0 — process | Motor, phase currents, position/temperature sensing |
| L1 — control | **ESC (MSPM0G3518-Q1 with DRV8353S on brushless builds, DRV8874-Q1 [63] on the 10 A brushed build) and servo controllers — this bus** |
| L2 — supervisory | Flight controller |
| L3+ — operations | Ground control station, telemetry link |

### O-01 — CAN is unauthenticated by design; the MCU's AES engine is the compensating control (accepted, by design)

CAN and RS-485 are broadcast media with no native authentication: any node
electrically on the bus can transmit any identifier. This is the normal ICS
condition, and it is precisely what the MCU's own AES-CMAC-class layer
compensates for (cf. IEC 62443-3-3 FR1 identification/authentication, FR3
system integrity). The design is *correct* here — this entry exists to record
that the compensating control is the only thing standing between bus access
and actuator control.
Relevant adversary behaviours: manipulation of control, modify parameter.

### O-02 — The bus is authenticated but not confidential (accepted, deliberate)

The MAC provides integrity and origin authentication, not secrecy (FR4, data
confidentiality). Throttle and position commands are observable to anyone on the
bus. **This is a deliberate and appropriate trade**: motor commands are not
secret, and adding encryption to the hot path would cost latency for no
meaningful gain. Recorded so it reads as a decision, not an oversight.

### O-03 — Availability attacks are unaddressed and unaddressable by crypto (accepted, residual)

Bus-off attacks, dominant-bit flooding, and physical shorting deny control
regardless of how strong the authentication is (FR7, resource availability). No
cryptographic control mitigates these. The galvanic isolation on the RS-485
(ADM2582E/ADM2587E) and CAN-FD (ADM3055E/ADM3057E) transceivers limits *fault
propagation* between segments, but it is a fault-containment measure, not a
security control. Residual risk; requires physical access.

### O-04 — Authentication failure shall not become a safety hazard (High, OPEN — most important item here)

This is where a security control can *create* a hazard. If a MAC verification
failure hard-stops a motor in flight, an attacker who can corrupt a single frame
— or a transient bus fault that flips a bit — can command a shutdown. The
security control becomes the attack. This risk is identical regardless of which
MCU computes the MAC.

**The fail-behaviour shall be explicitly designed and stated**: whether the ESC
fails operational (continue on last valid command, degrade gracefully, alarm) or
fails safe (stop), and over what window of consecutive failures. For an airborne
propulsion unit, silently choosing "reject the frame and stop" is the wrong
default.

**This is not yet specified and shall not be left to implementation.** Tracked in
`WBS.md` §12.3. It also interacts directly with C-04: the tighter the MAC
truncation, the higher the false-rejection rate.

### O-05 — No key revocation path (Medium, OPEN)

The Trust M holds 3 trust-anchor slots and 4 certificate slots ([45] p.10
Fig. 1). There is no defined process for what happens when a controller is
retired, lost, or compromised: how a peer learns not to trust it, and who
re-provisions the remaining nodes. A 4-slot store does not accommodate a
conventional CRL. Fleet key lifecycle is undesigned. Tracked in `WBS.md` §12.3.

---

## 6. Electrical integration (descriptive)

Reference circuit per [45] p.12 §3 Figure 2, with the MCU-side pins **VERIFIED**
against [44] (`symbols/specs/MSPM0G3518_Q1_PM.json`):

| Net | From | To | Notes |
| --- | --- | --- | --- |
| `SE_I2C_SDA` | `U1` pin 9 (MSPM0 pad `PA16`, `I2C1_SDA`) | `U2` pin 3 | 10 kΩ pull-up to +3V3 |
| `SE_I2C_SCL` | `U1` pin 8 (MSPM0 pad `PA15`, `I2C1_SCL`) | `U2` pin 8 | 10 kΩ pull-up to +3V3 |
| `SE_RST` | `U1` pin 7 (MSPM0 pad `PA14`, GPIO output) | `U2` pin 9 | Active-low reset input |
| `+3V3` | — | `U2` pin 10 (VCC) | 100 nF decoupling to GND |
| `GND` | — | `U2` pin 1 | — |

- Pull-up value 10 kΩ is the datasheet's own reference value; [45] p.12 notes
  that the correct value depends on the target circuit and I²C frequency, so it
  is a starting point to be confirmed against the final bus capacitance, not a
  fixed answer.
- I²C runs up to 1 MHz (FM+) on the Trust M side; default device address is
  0x30 ([45] p.7 §1.5, p.34 §A.2). The MSPM0's `I2C1` peripheral is confirmed
  present ([44] p.1 "3x I2C (FM+)"), matching the Trust M's own top speed —
  the specific configured bus frequency is a firmware setting, not yet fixed.
- The five NC contacts (2, 4, 5, 6, 7) **shall be left floating** — [45] p.17
  Table 6 states "Not connected/Do not connect externally. Shall be left
  floating." This is a datasheet requirement, not a layout preference.
- The exposed pad is internally `n.c.` and exists for thermal dissipation ([45]
  p.16 Figure 7); it carries no net. At I_CCAVG ≈ 14 mA ([45] p.20 Table 11) the
  device dissipates on the order of 50 mW, so no thermal vias are required.
- Reset may alternatively be the `IFX_I2C_SOFT_RESET` command rather than the
  hardware line ([45] p.12 §3 Note); the hardware line is wired anyway so the
  MCU can recover the SE unconditionally.
- Hibernation circuits ([45] p.12 §3.1 Fig. 3, p.13 Figs. 4–5) are **not** used
  by this design.

### 6.1 Pin assignment status

**VERIFIED, not a placeholder.** `U1`'s pin **numbers** for the SE link are
real, datasheet-confirmed MSPM0G3518-Q1 PM (LQFP-64) package pins:
`SE_I2C_SCL` = pin 8 (pad `PA15`), `SE_I2C_SDA` = pin 9 (pad `PA16`), `SE_RST`
= pin 7 (pad `PA14`). Method and cross-checks are recorded in
`symbols/specs/MSPM0G3518_Q1_PM.json`'s `"verification"` field: two independent
extractions of [44] (Figure 6-3 package diagram and Table 6-2 pin-attribute
table, both requiring `pdftotext -layout` rather than a bare `pdftotext`) were
cross-checked against each other and against the per-peripheral signal tables
in [44] §6.3, with zero discrepancies across all 64 PM pads.

---

## 7. Open items (directive)

Every `OPEN` finding above is carried into `WBS.md` §12.3 or §13. Summary:

| ID | Item | Severity |
| --- | --- | --- |
| C-08 | Runtime session-key custody (SRAM copy, zeroing, re-load after STOP/STANDBY) is undesigned; Keystore path excluded ([39] §15.2) | High |
| C-03 | Freshness/anti-replay scheme undefined | High |
| C-06 | Shielded Connection + platform binding secret not provisioned | High |
| O-04 | MAC-failure fail-behaviour undefined (safety-critical) | High |
| C-04 | `MAC_LENGTH` and failure rate-limit undecided; firmware truncates the tag ([39] Table 13-52) | Medium |
| C-05 | `AESADV` is OFF in STOP/STANDBY ([44] Table 8-1); timing budget at RUN0/SLEEP0 not yet written | Medium |
| O-05 | No key revocation / fleet lifecycle design | Medium |
| C-02 | No PQC path; identity key immutable (accepted limitation) | Medium |
| C-07 | Pin the ECC curve in the provisioning profile | Low |
| C-01 | **RESOLVED** — AES-256 available on the MSPM0G3518-Q1 | — |

---

## 8. References

Cited by tag; full IEEE entries in `REFERENCES.md`.

- **[2]** Infineon SLB9672 TPM 2.0 datasheet — dropped part, cited for history.
- **[6]** ISO 11898-1:2015, CAN data link layer and physical signalling.
- **[40]** Texas Instruments *Cybersecurity Enablers in MSPM0 MCUs*
  application note, SLAAE29A — Keystore access model, CSC/BIM, hardware
  monotonic counter, software-only ECDSA-P256/SHA-256.
- **[44]** Texas Instruments *MSPM0G351x-Q1* datasheet, SLASFA6B — the current
  project MCU's `AESADV`/Keystore feature summary, package, and pin map.
- **[63]** Texas Instruments *DRV8874-Q1* datasheet — the bridge of the 10 A brushed build (§5 Purdue table).
- **[45]** Infineon *OPTIGA™ Trust M Datasheet*, Rev. 3.70, 2024-10-09 — the
  secure element.

---

*Authored 2026-08-10 under human direction. §1–§8 revised 2026-08-22 during a
`WBS.md` §13 verification pass cross-checking this document against the
schematic, `symbols/specs/MSPM0G3518_Q1_PM.json`, `REFERENCES.md`, and the
locally available datasheet text for [44]/[40]. Cryptographic and OT/ICS
findings in §4–§5 are engineering analysis of cited primary sources, not a
certified security assessment; the `OPEN` items require human decision before
fabrication.*
