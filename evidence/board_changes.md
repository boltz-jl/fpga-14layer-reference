# Late changes, stage re-entries and reports bound to the board

Stage 7 first passed in full on 2026-12-14. After that the board file changed four more times. Every change sent the
board back through the stages it touched, and every simulation report had to name the new file before it counted
again. Board hashes are shown here as letters A to E; in the design they are the first 16 hex digits of the board
file's SHA-256.

## How a report is bound to a board

Every simulation script writes its verdict as one line that names the board file it ran on:

```
Result: pass, DDR4 SI on board <sha16>: 0 of 110 results failing at each corner (typ, slow, fast) ...
Result: pass, thermal on board <sha16> ...
Result: pass, copper and via current (IPC-2152, 10 K) on board <sha16>; passed under register entries: D-38 11
```

`checks/board_signoff.py REPORT BOARD` hashes the board and passes only if the report has a `Result: pass` line with
that hash. Stage 7 runs it once per report. Change one via and all six reports stop counting.

**The re-sign rule.** A report may be moved to a new hash without re-running only when a diff of the two board files
shows no track, via, zone, pad or net line changed (text, fabrication notes, part-number fields). The re-signed line
says so, names the old hash and the reason, and keeps the original result below it:

```
Result: pass, PDN on board <sha16 E>: re-signed 2026-12-22 from board <sha16 D>; text-only change (part-number field of
14 footprints and the value text of 5; no copper, zone, pad, via or net line changed, git diff), so the <sha16 D>
result below stands unchanged.
```

Anything else is a re-run.

## The changes after the first full stage 7 pass

| Board | Date | What changed | Why | Stages re-entered | Stage 7 reports |
|---|---|---|---|---|---|
| A | 2026-12-14 | (first full stage 7 pass) | | | six reports run, all pass |
| A to B | 2026-12-14 | one transistor added on a power-down path (894 parts); guarded route-audit clean-up | stage 4 power-down analysis failed by 0.04 V on one path | 3 schematic, 4 (power-down re-run: margin +1.80 V on every path), 6 routing, 7 | re-run on B |
| B to C | 2026-12-14 | one polymer capacitor moved to the maker's recommended land; three vias moved; three dangling via stubs removed | stage 2 land-pattern check against the datasheet | 2, 3, 6, 7 | all six re-run on C: DDR4, pairs, clocks and crosstalk identical; PDN within 0.01 mV DC and 0.15 % AC; thermal within 0.01 K |
| C to D | 2026-12-14 | an ID text removed from the back silkscreen, fabrication-note text reworded | fabrication package preparation | none (board diff: two text items, no copper) | re-signed to D |
| D to E | 2026-12-22 | part-number and value fields of 14 parts | three BOM part numbers did not exist; alternates from the assembler | 1 and 2: the stage 2 gate failed on one new part with no datasheet on file, so the board read **stage 1** for a day (2026-12-22 to 23); 3 (netlist compare: 14 parts' fields only, 856 nets the same) | re-signed to E |
| open | 2026-12-16 | stack-up: copper weight of one inner layer to match its mirror | a board house found the asymmetry at quotation | 4 (new stack-up symmetry gate fails until the fix), then 7 (DDR4 SI on the board house's stack-up) | will be re-run |

In the ten days before A, the same rule applied to every board edit: the DDR4 staircase re-lay re-ran DDR4 SI at three
corners, and each clean-up pass re-ran the stage 6 and stage 7 gates before its copy replaced the board
([repair_sequences.md](repair_sequences.md)).

## Stage re-entries at a glance

Which stages each change after the first full stage 7 pass sent the board back through (✔ = gates re-run, R = report
re-signed after a text-only board diff, blank = not touched).

| Change | 1 parts | 2 lands | 3 schematic | 4 analysis | 5 placement | 6 routing | 7 simulation | Reports |
|---|---|---|---|---|---|---|---|---|
| A to B: transistor added on a power-down path | | | ✔ | ✔ | | ✔ | ✔ | 6 re-run |
| B to C: capacitor moved to the maker's land | | ✔ | ✔ | | | ✔ | ✔ | 6 re-run |
| C to D: back-silkscreen text, fab notes | | | | | | | R | 6 re-signed |
| D to E: part-number fields of 14 parts | ✔ | ✔ | ✔ | | | | R | 6 re-signed |
| open: stack-up copper weight | | | | ✔ | | | ✔ | to re-run |

In total: four board files after the first pass, two of them copper changes with every report re-run, two text-only
changes with reports re-signed. Not one stage 7 report counted on a board it had not been run on.

## Counts

| | |
|---|---|
| Board files after the first full stage 7 pass | 4 (B to E), one more expected for the stack-up |
| Copper changes, all stage 7 reports re-run | 2 (B, C) |
| Text-only changes, reports re-signed after a board diff | 2 (D, E) |
| Times the board stage dropped | 1 (stage 7 to stage 1 for a day, a part without a datasheet) |
| Stage 7 reports that counted on a board they were not run on | 0 |

## Why it matters

Before the hash rule, reports made on an earlier layout were still being counted (finding 9 in
[findings_to_checks.md](findings_to_checks.md)). With it, "the board passed stage 7" is a statement about one file. The
price is visible above: a capacitor land change on the last day re-ran six simulations, and a part-number fix needed a
board diff before the reports could follow it.
