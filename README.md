# B-100: a 14-layer FPGA board designed with board-design-generator

[![Status: awaiting fabrication](https://img.shields.io/badge/status-awaiting%20fabrication-orange.svg)](results/README.md) [![Stages 0-7 passed](https://img.shields.io/badge/stages%200--7-passed-brightgreen.svg)](evidence/stage_status.md) [![Release](https://img.shields.io/github/v/release/boltz-jl/fpga-14layer-reference?include_prereleases&sort=date)](CHANGELOG.md) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Images: CC BY 4.0](https://img.shields.io/badge/images-CC%20BY%204.0-lightgrey.svg)](images/LICENSE.md)

B-100 is a 14-layer PolarFire SoC board with DDR4: 1.6 mm, through vias only, 894 parts, 856 nets, a 484-ball BGA at
0.8 mm pitch, designed in KiCad 10. It was designed as a checkable artefact under a stage-gated process using
[board-design-generator](https://github.com/boltz-jl/board-design-generator), an open framework with ten fixed
design stages, each closed by gates that are scripts with an exit code or signed review records, never by someone
saying it looks fine.

This repository is a process case study, not a design release: the stage gates, the project checks written on top of
the framework, the evidence they produced, what they caught, and how the framework changed because of this board. The
design files are not published.

**Status: designed, awaiting fabrication.** Stages 0 to 7 pass; the fabrication package has gone out for quotes. Two
questions stay open with the board houses before the order: written confirmation of the 10.7:1 drill aspect ratio, and
the stack-up (making it symmetric, see below). Room for the results of the built boards is in
[results/](results/README.md).

![B-100, 3D render](images/render_angled.png)

## What the gates caught (and what they missed)

From [evidence/findings_to_checks.md](evidence/findings_to_checks.md), which has 20 entries:

- **Part numbers that did not exist.** Three BOM part numbers were not real parts; the assembler's alternate-part list
  found them at quotation. board-design-generator's `fab_stock.py` looks every part number up before release and fails on
  `not_found`; it reached the framework the day the package went out, after B-100's pinned copy, so it never ran on
  that BOM. The correction itself was small: part-number text on 14 of 894 parts (the same values, packages and
  land patterns, with commercial alternates named for the first build). No net or copper changed, the board diff
  was text-only, and the analyses already run stayed valid; the one worst-case figure that depended on a changed
  part was re-checked and still met its limit. The stage 7 reports were re-signed to the new board hash.
- **Asymmetric stack-up.** L7 had 35 µm copper and its mirror layer L8 15 µm. The DFM gate checked copper *area*
  balance, which passed; nothing compared copper *weight*. A board house found it at quotation. board-design-generator now has
  `stackup_check.py`, and this repo's stage file runs it before routing (on the current board that gate fails until
  the fix is made). The proposed fix: 35 µm on L8 as well, with the dielectrics beside it adjusted so its 50 Ω DDR4
  runs stay within ±10 %, then DDR4 SI run again on the board house's stack-up.
- **Drill aspect ratio.** 0.15 mm drills through 1.6 mm give 10.7:1, above the 10:1 most board houses publish. The DFM
  gate caught it; it is carried as a deviation that passes only while the board house's confirmation is pending, and
  it is a question on every quote.
- **DDR4 length matching.** The length gate (custom DRC rules for byte-lane and CA-to-CK skew) and DDR4 SI at three
  corners: CA-to-CK closed only with C/A parity disabled, which is recorded. Tuning staircases (1,548 jogs) were re-laid
  to 701 with every length unchanged.
- **A connection that flipped on refill**, twice, after a plain re-save re-ordered the zones. Now a gate refills with
  the zone order reversed and compares.
- **Simulation reports made on an earlier layout**. Now a report counts only if its pass line names the board's hash.
- **A DDR4 power-down path** where VPP dropped below VDD - 0.5 V; one transistor fixed it.

### The process, in four short examples

- **A repair, in numbers.** The DDR4 tuning staircases: 1,548 jogs re-laid as 701, with every data, strobe and clock
  length unchanged to three decimals, no via moved and DDR4 SI still 110 of 110 at three corners
  ([evidence/repair_sequences.md](evidence/repair_sequences.md), "At a glance").
- **A finding, as the agent reads it.** The rule engine's output is a record with a rule id, the nets and a
  machine-readable fix: `{"rule": "power.bulk_capacitance", ..., "fix": {"action": "add_bulk_cap", "value": "22uF"}}`.
  On a timer's hold node, that hint would have stretched a 1 s release to about 22 s, so it was rejected and the reason
  recorded ([evidence/violation_examples.md](evidence/violation_examples.md), section 0).
- **A deviation with a condition.** 10.7:1 drill aspect against 10:1: the gate found it, the owner accepted it on the
  condition of the board house's written confirmation, and the gate's pass line names that condition until it is met
  ([evidence/deviation_lifecycle.md](evidence/deviation_lifecycle.md), "In one table").
- **Re-checking that was forced.** Four board changes after stage 7 first passed: two copper changes re-ran all six
  simulation reports, two text-only changes had them re-signed after a board diff, and no report ever counted on a
  board it had not run on ([evidence/board_changes.md](evidence/board_changes.md), "Stage re-entries at a glance").

More of the same kind of evidence: what a gate finding looks like ([evidence/violation_examples.md](evidence/violation_examples.md)),
the clean-up passes with their numbers ([evidence/repair_sequences.md](evidence/repair_sequences.md)), how counts fell
([evidence/violation_counts.csv](evidence/violation_counts.csv)), the four board changes after stage 7 first passed and
the stages each re-entered ([evidence/board_changes.md](evidence/board_changes.md)), and which framework tools and
lessons came from B-100 ([evidence/findings_to_checks.md](evidence/findings_to_checks.md)).

## The board

| | |
|---|---|
| FPGA | Microchip PolarFire SoC MPFS095T, FCVG484 (484 balls, 0.8 mm pitch) |
| Memory | DDR4 (71 routed nets, fly-by), eMMC |
| Size | 95.9 x 90.2 mm |
| Stack-up | 14 copper layers, 1.6 mm: 5 signal, 7 plane, 2 outer; IPC-6012 Class 2 for the first build |
| Vias | 3,586, through only (no blind, buried or micro vias): 0.35/0.15 mm in the BGA fields, 0.45/0.20 mm elsewhere; all filled and capped, 659 in pads |
| Parts, nets | 894 parts (902 footprints with fiducials and mounting holes: 344 on top, 558 on the bottom), 856 nets |
| Narrowest track and gap | 0.09 mm |
| Tools | KiCad 10, board-design-generator, Python, ngspice and LTspice, Elmer FEM, IBIS models |

## Results: the predictions the hardware will test

When boards are built, [results/](results/README.md) becomes the main part of this repository. It will hold the board
house's DFM feedback and any surprises, bare-board and X-ray inspection, first power-up, and DDR4 bring-up, each set
against the number the gates predicted:

| Prediction | From the gates | Measured |
|---|---|---|
| Board house builds 0.15 mm drills through 1.6 mm (10.7:1) | carried as a deviation | pending fabrication |
| Power-down: DDR4 VPP stays above VDD - 0.5 V | +1.80 V margin on every path | pending fabrication |
| DDR4 trains and passes a memory test | DQ eye 539 mV, CA eye 310 mV (simulated) | pending fabrication |
| FPGA junction at the hot case | 78.2 °C against 80 °C | pending fabrication |

The full list is in [results/README.md](results/README.md). A prediction that turns out wrong goes there too, with
the gate or framework change it leads to.

## The ten stages and their gates

`board-design-generator/tools/stage_gate.py` walks the stages in order; the board's stage is the last one that passes with every stage
before it passing. The original stage file had **47 gates: 24 scripts and 23 signed records**. A cleaned, commented
version is [stages.toml](stages.toml).

| # | Stage | Gates | What they check |
|---|---|---|---|
| 0 | Requirements and interfaces | 3 | requirements agreed; no open fabrication decision in the deviation register; connector pin-out against its interface document |
| 1 | Part selection | 1 | every placed part number in the register, ordering code decoded |
| 2 | Part intake | 1 | every non-passive land pattern checked against its datasheet, datasheet on file with its SHA-256 (258 part numbers) |
| 3 | Schematic | 6 | pad coverage, ERC, BOM and FPGA-ball checks, no "TBD" wording, FPGA pin-out against the vendor tool, every page read by a person |
| 4 | Pre-layout analysis | 16 | power budget, thermal, regulator stability, power-up and power-down sequencing, worst-case circuit analysis, reset coverage, firmware fault-injection tests, pre-layout SI/PI, EMC, reliability, mechanical, design document |
| 5 | Placement | 1 | no courtyard overlaps |
| 6 | Routing | 5 | DRC with 0 unconnected and every error under an accepted waiver; board against netlist; no floating copper; route audit; DDR4 length and skew |
| 7 | Post-layout simulation | 9 | DDR4 SI at three corners, pairs and clocks, PDN, thermal FEM, return paths, crosstalk, copper and via current, fill-order stability, DFM; every report must name the board file's SHA-256 |
| 8 | Release | 3 | late analyses closed for the first build, release review, fab package from the approved board |
| 9 | Bring-up and test | 2 | test results (waiting for boards) |

Current state of every gate: [evidence/stage_status.md](evidence/stage_status.md). How the stages moved from the first
full run on 2026-12-01 to stage 7 on 2026-12-14: [evidence/stage_history.csv](evidence/stage_history.csv).

### Placement has one gate

Stage 5 is the thinnest stage: its only scripted gate is "no courtyard overlaps". On B-100 the rest of placement was
checked by review and by the stages after it:

- **Distance rules** (decoupling at its pin, ESD protection near its connector pin) were checked by review against the
  framework's placement notes, not by a script. One ESD part ended 10.8 mm from its connector pin against a 6 mm rule
  (a mounting hole and two parts filled the nearer area); it is a recorded deviation with an ESD-path check in stage 7.
- **Courtyards under the FPGA and DDR4** were reduced on this board to the package body + 0.35 mm (the library's BGA
  courtyard is 1.0 mm) to follow a proven reference layout; recorded as a deviation with a condition for the board
  house's and the assembler's reviews. The courtyard gate passes on the reduced courtyards.
- **Room for vias and escapes** was found by routing, not by a placement check: where pins were boxed in, placement
  was revised and the routing re-done.
- **Thermal spreading and decoupling effectiveness** were checked in stage 7 (thermal FEM, PDN) on the routed board.
- **Assembly clearances** beyond courtyards are left to the assembler's own review.

So a placement problem on B-100 was usually caught one or two stages later, and the cost was re-routing.

## Who decided what

| The owner decided | The checks decided |
|---|---|
| requirements, architecture and part choices | whether every part number has a datasheet on file and a checked land pattern |
| the build standard: IPC-6012 Class 2 for the first build, Class 3 as the aim | whether the schematic, the netlist and the board agree, pad by pad |
| through vias only, with 0.15 mm drills and filled, capped via-in-pad across the board | whether DRC is clean apart from findings listed one by one under an accepted deviation |
| carrying the 10.7:1 drill aspect ratio pending the board house's written confirmation | whether the drill aspect ratio, annular ring, mask webs and copper balance meet the board house's limits |
| placement: block positions, and moves when routing stalled | whether all 71 DDR4 nets are complete and inside their length and skew rules |
| 48 deviations disposed of in one review: each fixed or accepted with a condition | whether every simulation report was run on this exact board file |
| accepting the route-audit residual and 11 copper-current spots, each with a computed temperature rise | whether copper current, return paths, crosstalk, PDN and thermal results are inside their criteria |
| commercial alternates offered by the assembler for the first build | whether the board's copper changes if the zones are refilled in another order |

A deviation is never a silent waiver: it has a row in one register with its condition, and a gate counts it only while
the row reads "accepted" or "decided". The pattern is described in [checks/README.md](checks/README.md).

Four of these decisions followed from finding to condition in [evidence/deviation_lifecycle.md](evidence/deviation_lifecycle.md).

## Why board-design-generator

A 14-layer board with a 484-ball FPGA and DDR4 on through vias is near the edge of what a standard board house builds,
and there are thousands of ways to get it slightly wrong. board-design-generator's answer is to make every claim about the board
checkable and to refuse to advance a stage while any earlier stage fails. It is also built so that AI coding agents can
do most of the scripted work (schematic generation, fan-out, routing passes, clean-up, simulation set-up) under those
checks: on B-100 most scripts and board edits were written that way, the owner made the decisions listed below, and the
gates decided whether the work counted.

B-100 is a separate design that uses board-design-generator as a submodule, the way board-design-generator's `FRAMEWORK.md` asks a design repo to.

## What is in this repository

| Path | What |
|---|---|
| [stages.toml](stages.toml) | the stage gates, commented and made generic |
| [checks/](checks/README.md) | the project gates written on top of board-design-generator: DRC by register, route audit limits, DDR4 length, board-hash signoff, copper current, fill-order stability, DFM. Generic rewrites; they do not run here because the board is not published |
| [evidence/](evidence/README.md) | stage status, gate numbers, stage history, routing progress, violation counts, gate output examples, repair sequences, board changes and re-entries, deviation lifecycles, a stage checkpoint, findings-to-checks log, DFM report |
| [images/](images/) | 3D renders and low-resolution layer views |
| [results/](results/README.md) | after fabrication: board house feedback, inspection, power-up, DDR4, measurements against predictions (pending) |
| [CHANGELOG.md](CHANGELOG.md) | what each tagged snapshot contains; [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) and [CITATION.cff](CITATION.cff) |
| `board-design-generator/` | the framework, as a git submodule pinned to the version this repository was written against |

Not here, on purpose: schematics, the board file, netlists, BOM, Gerbers or any other fabrication data.

```
git clone --recurse-submodules <this repository>
```

## Images

| Top | Bottom |
|---|---|
| ![top](images/render_top.png) | ![bottom](images/render_bottom.png) |

Layer views, 800 px wide: [L1 top](images/layers/L1_TOP.png), [L3 signal](images/layers/L3_SIG.png),
[L7 power plane](images/layers/L7_PWR.png), [L8 signal](images/layers/L8_SIG.png),
[L14 bottom](images/layers/L14_BOT.png).

The two board-to-wire connectors, the right-angle 2x10 connector and the M.2 socket are the makers' own 3D models. The FPGA, DDR4 and eMMC BGAs, the stacking headers and a few small QFN, DFN and oscillator packages are stand-ins from KiCad's library, scaled to the real package size; the length of the stacking-header pins below the board is illustrative.

## License

Text and scripts: MIT ([LICENSE](LICENSE)). Images: CC BY 4.0 ([images/LICENSE.md](images/LICENSE.md)). board-design-generator is MIT, in its own repository.
