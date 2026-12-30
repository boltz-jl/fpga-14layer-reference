# evidence/

What the gates reported on B-100, cleaned for publication (file paths, register IDs and net names replaced; numbers
unchanged).

| File | What it is |
|---|---|
| [stage_status.md](stage_status.md) | the ten stages and every gate's result on the final board |
| [gate_results.md](gate_results.md) | the numbers behind each gate: DRC, route audit, DDR4 length and SI, PDN, thermal, current, DFM |
| [stage_history.csv](stage_history.csv) | each regenerated stage status from the first full run (2026-12-01) to the final board |
| [routing_progress.csv](routing_progress.csv) | open connections on the final layout, from 305 on 2026-12-05 to 0 on 2026-12-12 |
| [findings_to_checks.md](findings_to_checks.md) | each finding, who or what found it, and the gate, tool fix or board-design-generator lesson that now catches it |
| [stage_reports/dfm.md](stage_reports/dfm.md) | the DFM gate's output on the final board |
| [violation_examples.md](violation_examples.md) | three gate outputs trimmed to their shape: DRC by register, route audit with an accepted residual, copper current, with their waiver rows |
| [repair_sequences.md](repair_sequences.md) | the clean-up passes with numbers: what the scripted fixers proposed, what the guard refused, what stayed and how it closed |
| [violation_counts.csv](violation_counts.csv) | rule-violation counts before and after each pass, by gate |
| [board_changes.md](board_changes.md) | the four board changes after stage 7 first passed, the stages each one re-entered, and how reports are bound to the board hash |
| [deviation_lifecycle.md](deviation_lifecycle.md) | four deviations from finding to owner decision to the condition a gate enforces |
| [checkpoint_excerpt.md](checkpoint_excerpt.md) | the opening of a stage review written during the work |

## Violations over time, in short

Every count the gates kept went down or was accepted item by item; none was waived by type
([violation_counts.csv](violation_counts.csv)). Open connections 305 to 0 in seven days; copper-current findings 20 to
11, each then given a computed temperature rise; DFM mask webs 38 to 0 and silk over copper 31 to 0; DDR4 tuning jogs
1,548 to 701 with lengths unchanged; visual-audit items a reviewer would call machine-made 584 to 286. What could not
be fixed without voiding the stage 7 simulations (DDR4 and pair tuning copper) was counted and accepted as a residual
that may shrink but never grow.

## Routing, in short

The final layout started on 2026-12-05 with the FPGA and DDR4 escape and fan-out carried over from an earlier layout
iteration, and 305 open connections. It reached 0 on 2026-12-12 after about 50 numbered rounds:

| Date | Open | |
|---|---|---|
| 2026-12-05 | 305 | scripted routes on the carried core |
| 2026-12-07 | 190 | via-in-pad routing under fine-pitch parts |
| 2026-12-08 | 118 to 28 | batch routes, then a power round |
| 2026-12-09 | 26 to 10 | last power opens closed; one net at a time |
| 2026-12-10 | 9 | an FPGA pin-swap study changed nothing |
| 2026-12-11 | 7 to 4 | |
| 2026-12-12 | 3 to 0 | the last net closed after six studies |

Earlier layout iterations (October and November) sat in the hundreds of opens, and a whole-board autorouter run did
not converge. What worked: script the critical nets first (DDR4, pairs, fan-out), use the smaller via where a pin has
no site for the standard one, revise the placement where pins were truly boxed in, then close the rest in small
targeted rounds with a study per stuck net (board-design-generator `knowledge/routing_completion.md`).
