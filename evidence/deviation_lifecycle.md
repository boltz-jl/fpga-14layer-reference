# Deviations: how a finding becomes an owner decision with a condition

A gate finds; the owner decides; the register records; the gate enforces. This file follows four real deviations
from B-100's register through that loop. IDs are renumbered (`D-nn`) and the condition text is neutralised; the
numbers and the order of events are as recorded.

## In one table

| Deviation | Finding (gate) | Condition (owner) | How the gate treats it now |
|---|---|---|---|
| D-01 drill aspect | 1.60 / 0.15 mm = 10.7:1 against 10.0:1 | the board house confirms in writing before production | passes, naming D-01 in its output line; if the board house refuses, D-01 is rejected and stage 7 fails again |
| D-41 route-audit residual | 9 categories over a limit of 0 | counts may fall, never rise | each category's limit = its accepted count; one more item fails the gate |
| D-38 copper current | 11 spots over the IPC-2152 10 K rating | a temperature rise computed at each spot | a spot passes only within 0.5 mm of its listed place and up to 110 % of its analysed current |
| D-02 DDR4 parity timing | parity net +24.8 mm against a ±15 mm window | parity stays off in the memory controller | DDR4 SI excludes parity under D-02; turning parity on means a re-route |

## The register and its states

One file, one row per case where the board does not do what a requirement, a rule or a board-house limit says. Each
row gets one disposition: **fix** (change the board, not a waiver), **change** (the requirement is wrong), **deviation**
(intent met another way, accepted with a condition), **waiver** (not met for this build, accepted with a limit) or
**open** (analysis needed first). Every row is *proposed* until the owner accepts it. Gates read only the status
column: a waiver counts while it reads `accepted` or `decided`, so a proposed row hides nothing.

Stage 0 has a gate that the register says "No fabrication decision open". On 2026-12-14 the owner disposed of 48 rows
in one review: each closed as implemented, accepted, accepted with a condition, or marked "not a fabrication decision"
with an open item for later. Rows like the four below are what that review decided.

## 1. Drill aspect ratio: carried, pending the board house

| Step | Date | What happened |
|---|---|---|
| Owner decision | 2026-11 | through vias only, 0.15 mm drills in the BGA fields; build standard IPC-6012 Class 2, Class 3 as the aim |
| Gate | 2026-12 | DFM gate, aspect line: 1.60 mm / 0.15 mm = **10.7:1 against 10.0:1**. FAIL. Stage 7 fails on this line alone |
| Owner decision | 2026-12-14 | "Let stage 7 be pending the board house check" |
| Register | 2026-12-14 | D-01, status `accepted pending board house written confirmation`. **Condition:** the board house confirms 10.7:1 in writing before production; the order waits for that answer |
| Gate | 2026-12-14 | `PASS aspect 1.60 mm / 0.15 mm drill = 10.7:1 against 10.0:1 (D-01: accepted pending board house written confirmation)` |
| Carried | now | the question is on every quote request; the answer will go in [../results/01-fab-dfm-feedback/](../results/README.md). If a board house says no, D-01 is rejected and stage 7 fails again |

The gate decided that 10.7:1 exceeds the published limit; it cannot decide whether a particular board house will
build it. The owner decided to go on to quotation with the question open, and the register makes that decision
visible in the gate's own output line.

## 2. Route-audit residual: accepted after it was checked

| Step | Date | What happened |
|---|---|---|
| Gate | 2026-12-14 | route audit, every category limit 0: 9 categories over, 1,593 items in all |
| Fix | 2026-12-14 | guarded clean-up: collinear split 174 to 105, dangling end 93 to 64, and smaller drops ([repair_sequences.md](repair_sequences.md) section 2). Gate still fails |
| Analysis | 2026-12-14 | residual broken down by net group: most is DDR4 and pair tuning copper, which every stage 7 report ran on. A pass needs a DDR4 and pair re-route, voiding stage 7 |
| Checked before acceptance | 2026-12-14 | dangling items on fast nets or over 1 mm removed (two in-pad via stubs on a reference clock, one dead via); each acute corner classified; 24 open notches under 0.09 mm sent to the board houses as a question; one dead-end branch on a chassis net left as an open item |
| Owner decision | 2026-12-14 | accept the residual |
| Register | 2026-12-14 | D-41, accepted. **Condition:** counts on the accepted board, per category; they may shrink, never grow. No performance impact (every stage 7 report passes on this copper); no board-house rule finding |
| Gate | 2026-12-14 | `Result: pass, route audit (residual within accepted register entries D-41)` |

## 3. Copper current at 11 spots: accepted with a computed temperature rise

| Step | Date | What happened |
|---|---|---|
| Gate | 2026-12-13 | current gate: 20 tracks, vias or pour necks over the IPC-2152 10 K rating |
| Fix | 2026-12-13 | copper changes; 11 left |
| Analysis | 2026-12-13 | temperature rise at each spot by hand and with a 3-D conduction model of all 14 layers: 0.06 to 0.94 K above the surrounding board; hottest copper 81.4 °C in the hot case against 110 °C (laminate limit less 20 K); IR drop under 3 mV per spot. The IPC-2152 rule assumes a lone conductor; these are short necks in large pours |
| Register | 2026-12-13 | D-38 proposed for the 11 spots: the gate still fails |
| Owner decision | 2026-12-13 | accepted |
| Register | | D-38, accepted. **Condition:** a temperature rise is computed at each listed spot; a spot passes only within 0.5 mm of its listed position and up to 110 % of its analysed current |
| Gate | 2026-12-14 | `passed under register entries: D-38 11`. Later copper passes were guarded so that no listed spot's current rose |

## 4. DDR4 command/address timing: valid only while a feature stays off

| Step | Date | What happened |
|---|---|---|
| Analysis | 2026-11 | DDR4 skew with both package models: every command/address net within ±15 mm of CK except **parity**, at +24.8 mm |
| Owner decision | 2026-11 | the FPGA memory controller runs with command/address parity disabled (data ECC stays on) |
| Register | 2026-12-14 | D-02, accepted. **Condition:** valid only while command/address parity stays off in the memory controller configuration; re-route the parity net if parity is ever enabled |
| Gate | 2026-12-14 | DDR4 SI at three corners: CA to CK 84 ps against 125 ps, with parity excluded under D-02; 0 of 110 signals failing |

The condition ties a layout deviation to a configuration setting. Anyone who later turns parity on finds D-02 in the
same register as the reason it must not be done without a re-route.

## Owner decision or gate decision

| Question | Decided by |
|---|---|
| Does 10.7:1 exceed the published limit? | gate |
| Do we go to quotation with it open? | owner, with a condition the gate then enforces |
| Is the route-audit residual what the audit says it is, and did it grow? | gate |
| Is it acceptable to keep it rather than re-route DDR4? | owner, after the residual was checked item by item |
| Are 11 spots over the IPC-2152 rating? | gate |
| Is a 0.94 K rise acceptable? | owner, on a computed temperature at each spot |
| Is the CA-to-CK window met? | gate (DDR4 SI) |
| Is parity worth a re-route? | owner, with the condition written where the next person will see it |
