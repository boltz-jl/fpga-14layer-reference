# Repair and clean-up sequences, with numbers

How a routed board went from "connected and DRC-clean" to "tidy enough to send to a board house", 2026-12-13 and 14.
Each pass worked on a copy of the board, put every proposed edit through a guard, then re-ran the stage 6 and stage 7
gates before the copy replaced the board. All numbers are from the pass records; only net names are generalised.

The guard refused an edit group if it: changed a net's connectivity; touched DDR4, differential-pair or protected
nets (other than a shape-identical merge); made power copper longer or narrower; cut a pour; made a corner sharper or
added a U-turn; moved current at a spot listed under a deviation; or broke a board-house clearance. Every pass ended
with the same gate set: DRC by register, 0 unconnected, board against netlist, DDR4 71 of 71, courtyards, floating
copper, copper current, fill-order stability, DFM.

## At a glance: one repair, before and after

The DDR4 length-tuning copper (section 3). Each step of tuning had left a staircase of short jogs: correct lengths,
but copper a reviewer would call machine-made. The repair re-laid those chains and had to leave everything the
simulations depended on unchanged.

| | Before | After |
|---|---|---|
| Jogs on the DDR4 nets | 1,548 | **701** |
| Route-audit items on the DDR4 nets | 170 | **105** |
| Data, strobe, mask and clock lengths | | unchanged to three decimals |
| Worst data-to-strobe skew, three tightest lanes | 2.000 / 3.562 / 2.125 mm | unchanged |
| Vias moved, layers changed, other copper touched | | none |
| Connections | 0 open | 0 open |
| DDR4 SI at three corners | 110 of 110 pass | 110 of 110 pass, eyes unchanged |

Why it is trusted: the planner could only propose. Each re-laid chain went through the guard below, and the board
copy replaced the real board only after DDR4 SI at all three corners had been re-run on it.

## 1. Guarded tidy pipeline

The framework's tidy tools (`tidy_routes` once, then two rounds of `redraw45`, `angle_fix` and `octi_reroute`), tuned
to this board's clearances.

| Step | Count |
|---|---|
| Edit groups planned | 741 |
| Passed the guard | 402 |
| Reverted after applying (the net's connectivity changed on reload) | 4 |
| Kept | 398 |

Refused groups, by reason: power copper would get longer 104, teardrop in the way 63, sharper corner 44, protected net
37, would cut a pour 28, DDR4 net 15, spot listed under the current deviation 13, clearance 13, differential pair 11,
U-turn 8, power edit left out by an earlier pass 3.

What changed, from the visual audit (items a reviewer would call clearly machine-made, before and after):

| Pattern | Before | After |
|---|---|---|
| detour | 33 | 32 |
| U-turn | 12 | 12 |
| 90-degree corner | 146 | 137 |
| off-angle diagonal | 295 | 273 |
| staircase | 235 | 207 |
| acute angle | 37 | 33 |
| overlap joint | 76 | 70 |

The four reverted groups were the reason for a framework lesson: check connectivity per edit group, after reloading
the saved board, not once per pass.

The same day, three more passes cleared the DFM gate's other lines: mask webs under 0.10 mm 38 to 0 (pad mask
expansion reduced on the parts concerned), silk over exposed copper 31 to 0 (references moved or hidden), and copper
balance FAIL to pass (ground fill on the inner signal layers, 133 stitching vias placed, 6 removed again because they
raised a supply's DC drop: 127 kept).

## 2. Route-audit clean-up, and the residual that stayed

Scripted fixes for the route-audit categories: zero-length and duplicate tracks deleted, collinear splits merged
(same copper shape), dead-end stubs and one-layer vias deleted, dangling ends extended into their pad along their own
direction, tiny segments collapsed into one 135-degree corner. DDR4, pairs and fast nets were excluded by the owner's
rule (every stage 7 run was on that copper). Two supplies were left out after the first try because their current
findings grew; one plane stub was kept because removing it moved a listed current spot.

| route_audit (limit 0) | Before | After |
|---|---|---|
| zero-length | 2 | 1 |
| duplicate | 1 | 0 |
| collinear split | 174 | 105 |
| dangling end | 93 | 64 |
| via joining < 2 layers | 27 | 28 |
| acute corner | 135 | 134 |
| off-45 angle | 317 | 317 |
| tiny segment < 0.1 mm | 676 | 669 |
| outer-layer run > 5 mm | 168 | 168 |

**Still a blocker after the pass:** the gate failed on every category but `duplicate`. The residual by net group:

| Category | DDR4, fast | pairs | protected | power, GND | other | Why it stayed |
|---|---|---|---|---|---|---|
| tiny segment | 413 | 103 | 18 | 109 | 26 | DDR4 and pair tuning steps (not to be touched); the rest would add a 90-degree corner or longer power copper |
| off-45 angle | 76 | 31 | 52 | 123 | 35 | pad entries at the pad's own angle, BGA escapes; a fix is a re-route |
| outer-layer run > 5 mm | 24 | 14 | 45 | 2 | 83 | moving them inside is a re-route through full inner layers |
| acute corner | 13 | 8 | 31 | 55 | 27 | 45-degree branch joints in fan-outs; a fix is a re-route |
| collinear split | 75 | 3 | 3 | 16 | 8 | DDR4 untouched; the others end in teardrops or locked copper |
| dangling end | 1 | 17 | 41 | 4 | 2 | ends that overlap their pad by width (KiCad connects them) |

**How it closed:** a pass needed a re-route of the DDR4 and pair copper, which would void every stage 7 report. The
owner's choice was between that and accepting the residual. Before accepting, every dangling item on a fast net or
over 1 mm was checked and removed where it was a real stub (two in-pad via stubs on a reference clock, one dead via
with its 1.2 mm track), and each acute corner was classified: 78 have their notch filled by same-net copper, 29 have a
leg too short to form one, 2 are zero-angle folds, **24 leave an open notch under 0.09 mm** and went to the board houses
as a question. The residual was then accepted as D-41, and the gate counts it from a waiver file
([violation_examples.md](violation_examples.md) section 2).

## 3. DDR4 tuning staircases

The length-tuning copper on the DDR4 nets was a staircase of short jogs. A planner re-laid each chain as clean 0- and
45-degree runs with the same length.

| | Before | After |
|---|---|---|
| Jogs on DDR4 nets | 1,548 | 701 |
| Route-audit items on DDR4 nets | 170 | 105 |
| Chains re-laid | | 135 on 49 nets |
| DQ, DQS, DM and CK lengths | | unchanged to three decimals |
| Command/address nets | | six 0.03 to 0.15 mm shorter, toward CK |
| Worst DQ-to-DQS skew, three tightest lanes | 2.000 / 3.562 / 2.125 mm | unchanged |
| Vias moved, layers changed, non-DDR copper touched | | none |
| DDR4 SI, three corners | 110 of 110 pass | 110 of 110 pass, eyes and skews unchanged |

Coupled DQS and CK sections were not re-laid. Four uncoupled pair-net re-lays were held back because KiCad then
reported pair-gap findings on a nearby clock pair that the board did not otherwise show; the cause was a rule (the
clock pair, routed only on an outer layer, had been given the inner-layer gap), fixed in the rules generator, after
which the four re-lays went in and nine accepted pair-gap findings disappeared.

## 4. Copper current: 20 findings to 11 accepted spots

| Step | Findings |
|---|---|
| First routed board | 20 elements over the IPC-2152 10 K rating |
| Copper fixes: a second via pair at a supply input, a wider plane corridor, vias in pads where nothing else fitted | 11 |
| Temperature rise at each of the 11 (hand estimate and a 3-D conduction model of all 14 layers) | 0.06 to 0.94 K above the surrounding board; hottest copper 81.4 °C in the hot case against a 110 °C limit; IR drop under 3 mV per spot |
| Owner | accepted as D-38, each spot listed |

The deviation's history is in [deviation_lifecycle.md](deviation_lifecycle.md).

## 5. The last open connections

Covered in [README.md](README.md) ("Routing, in short") and [routing_progress.csv](routing_progress.csv): 305 to 0 in
seven days and about 50 rounds; the last net closed after six studies (band re-lay, pin swap, oscillator move,
via-field re-plan).

## Before and after, whole board

From the visual audit before and after the first clean-up passes (2026-12-13): items a reviewer would call clearly
machine-made fell from 584 to 286, minor items from 1,007 to 903. The largest drops: overlap joints 133 to 48,
off-angle diagonals 127 to 44, silkscreen 128 to 0, doubled tracks 61 to 38, stubs to nothing 36 to 9.
