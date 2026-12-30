# What a gate finding looks like

The rule engine's raw output on the schematic, then three gates trimmed from their output on the final board. Coordinates are replaced by `x/y`, supply names by
`SUPPLY_A` ..., register IDs by `D-nn`; counts, limits and the shape of each line are unchanged. The point is the
shape: every finding has a type, a count or a value, a limit, and either a fix or a named register entry that accepts
it. Nothing is waived by type, and nothing is waived by an entry that is still only proposed.

## 0. A rule finding, as the agent reads it (stage 3)

Before layout, the framework's rule engine runs on the schematic. Each finding is a record, not a sentence: a rule
id, a severity, the message, the nets or parts involved, and a `fix` that a program can act on. Two of B-100's
findings, as the engine returned them (supply names generalised):

```json
{"rule": "power.bulk_capacitance", "severity": "warning",
 "message": "rail SUPPLY_LS_IN has 0.0 uF of bulk capacitance; want >= 4.7 uF",
 "nets": ["SUPPLY_LS_IN"],
 "fix": {"action": "add_bulk_cap", "net": "SUPPLY_LS_IN", "value": "22uF"}}

{"rule": "power.bulk_capacitance", "severity": "warning",
 "message": "rail HOLD_NODE has 1.0 uF of bulk capacitance; want >= 4.7 uF",
 "nets": ["HOLD_NODE"],
 "fix": {"action": "add_bulk_cap", "net": "HOLD_NODE", "value": "22uF"}}
```

A hint is a proposal and needs checking before anyone applies it. Neither of these two was applied. Each was checked
against the part's data sheet and recorded with its reason in the project's reviewed list, so the next run reports it
as reviewed instead of raising it again:

| Rule | Finding | Kept as designed, because |
|---|---|---|
| power.bulk_capacitance | SUPPLY_LS_IN: 0.0 µF, want ≥ 4.7 µF | load-switch input: the data sheet asks for 0.1 µF; more input capacitance sits upstream, behind the current-sense shunt |
| power.bulk_capacitance | HOLD_NODE: 1.0 µF, want ≥ 4.7 µF | hold node of a timer: 1 µF with 1 MΩ sets the 1 s release; 22 µF would stretch it to about 22 s |

Run on the final schematic, the engine returns 14 findings: 13 warnings, all reviewed this way (11 bulk-capacitance,
1 test-point and 1 fiducial), and 1 information line: "187 of 187 BOM lines orderable (852 of 852 placements)". The
second hint shows why the loop has a review step: applied blindly, a generic rule would have broken a timing.

## 1. DRC by register (stage 6)

The gate runs KiCad's DRC, matches every error to one waiver row (by position first, then by type and net; each row
used once), and checks that the row's register entry reads `accepted` or `decided`.

```
diff_pair_gap_out_of_range               D-05      190  register: accepted
diff_pair_uncoupled_length_too_long      D-05       11  register: accepted
drill_out_of_range                       D-35       17  register: accepted
too_many_vias                            D-23        2  register: accepted
via_diameter                             D-35       17  register: accepted
unconnected 0
Result: pass, DRC
```

The waiver list behind it has 246 rows, one per finding, each with a reason:

```
type,net,x,y,entry,reason
drill_out_of_range,GND,x,y,D-35,carried 0.35/0.15 via with no 0.45/0.20 site
via_diameter,GND,x,y,D-35,same via as the row above
diff_pair_gap_out_of_range,PAIR_07_P,x,y,D-05,pair splits around a ball at the BGA breakout
```

237 errors matched 237 rows; 9 rows were left unused after a re-lay removed nine pair-gap findings. Unused rows cost
nothing; a new finding with no row fails the gate even if its type is already accepted elsewhere.

The same finding as it reads when the entry is not yet accepted (the state before the owner's review, 2026-12-14):

```
Result: fail, DRC: drill_out_of_range (D-35) 17, via_diameter (D-35) 17
```

## 2. Route audit with an accepted residual (stage 6)

The framework's `route_audit.py` counts geometry that a person would call untidy or risky. Every category's limit is
0; an accepted residual raises one category's limit by its count, so the count can fall but never rise.

```
tiny segment <0.1           669  limit  669  D-41 (accepted)
off-45 angle                317  limit  317  D-41 (accepted)
outer-layer run >5 mm       168  limit  168  D-41 (accepted)
acute corner                133  limit  133  D-41 (accepted)
collinear split             105  limit  105  D-41 (accepted)
dangling end                 64  limit   64  D-41 (accepted)
via joining <2 layers        25  limit   25  D-41 (accepted)
zero-length                   1  limit    1  D-41 (accepted)
duplicate                     0  limit    0
Result: pass, route audit (residual within accepted register entries D-41)
```

Its waiver file is one row per category, with the reason the residual was not fixed:

```
category,count,entry,reason
tiny segment <0.1,669,D-41,DDR4 and pair length-tuning steps (413 + 103) and jogs whose fix adds a 90-degree corner
acute corner,133,D-41,45-degree branch joints in fan-outs; 24 leave an open notch under 0.09 mm (asked of the board house)
dangling end,64,D-41,ends overlapping their pad or track by width (KiCad connects them; the audit tests the end point)
```

How the residual got there, and what was tried first: [repair_sequences.md](repair_sequences.md) section 2. The
dangling-end line was later fixed in the framework itself (the audit tested only the end point): re-run with the
fixed audit, 64 falls to 4.

## 3. Copper and via current (stage 7)

`current_gate.py` solves DC current on each supply's real copper, refilled with the board's own rules, and rates every
track, via and pour against IPC-2152 (10 K rise). One supply's block:

```
=== SUPPLY_A: 1.85 A in; drop source->sinks: 35.3 mV
  tracks carrying > 50 mA: 1; over the IPC-2152 10 K rating: 0
  vias carrying > 50 mA: 15
   WAIVED D-38 0.63 A  via x/y 0.45/0.20  (limit 0.50 A)
   WAIVED D-38 0.58 A  via x/y 0.45/0.20  (limit 0.50 A)
        0.47 A  via x/y 0.45/0.20  (limit 0.50 A)
        0.46 A  via x/y 0.45/0.20  (limit 0.50 A)
       pour L14_BOT: peak sheet current 0.77 A/mm at x/y (away from via/pad entries); 1 mm-wide rating 2.39 A
  WAIVED D-38 pour L7_PWR: peak sheet current 2.94 A/mm at x/y (away from via/pad entries); 1 mm-wide rating 2.39 A
...
Result: pass, copper and via current (IPC-2152, 10 K) on board <sha16>; passed under register entries: D-38 11
```

A listed spot passes only within 0.5 mm of its listed position and up to 110 % of its analysed value, and only while
D-38 is accepted. If copper work moves the current up or sideways, the line reads `OVER (D-38 not accepted)` or plain
`OVER` and the gate fails. How the 20 first findings became 11 accepted spots: [deviation_lifecycle.md](deviation_lifecycle.md).

## A trap found by comparing two fills

The same current gate reported **17** findings when the board was refilled without its project files beside it
(KiCad then uses default clearances: 24 unconnected items, one supply split in two) and **11** with them. The 11 are
the board that gets built. The copper dump now says to keep the project files beside the board, the fill-order gate
copies the rules file into its reversed copy, and the framework's KiCad notes say that analyses must read fills made
with the project rules.
