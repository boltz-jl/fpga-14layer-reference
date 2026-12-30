# Stage gates: B-100, final state before fabrication

State on 2026-12-23, from `board-design-generator/tools/stage_gate.py status --all` on the final board, cleaned for publication (file
paths, register IDs and application-specific gate names replaced; the results are unchanged).

**Board stage: 7, post-layout simulation.** Stage 8 waits for the order; stage 9 needs built boards.

| # | Stage | Result | Gates (result) |
|---|---|---|---|
| 0 | Requirements and interfaces | pass | requirements agreed: pass; deviation register has no open fabrication decision: pass; connector pin-out matches the interface document: pass |
| 1 | Part selection | pass | register covers the placed parts: pass |
| 2 | Part intake | pass | datasheet register, every land pattern checked: pass (0 of 258 part numbers need attention) |
| 3 | Schematic | pass | pad coverage: pass; ERC: pass (3 warnings accepted); schematic end-to-end checks: pass; no open-item wording: pass; FPGA pin-out against the vendor tool report: pass; schematic readable, every page reviewed: pass |
| 4 | Pre-layout analysis | pass | 16 analysis gates: power budget and core set point, thermal budget, regulator stability, power-up and inrush, worst-case circuit analysis, power-down sequencing, reset and brown-out coverage, power-sequencing firmware fault-injection tests, protection response, pre-layout SI/PI, EMC plan, derating/FMECA/reliability (first pass), mechanical (first pass), design document coverage, and two application-specific analyses: all pass |
| 5 | Floorplan and placement | pass | no courtyard overlaps: pass |
| 6 | Routing | pass | DRC 0 unconnected, every error under an accepted waiver: pass; board matches the netlist: pass; no floating copper: pass; route audit: pass (residual under an accepted deviation); DDR4 length and skew, 71 of 71: pass |
| 7 | Post-layout simulation | pass | DDR4 SI: pass; differential pairs and clocks: pass; PDN: pass; thermal on the board: pass; return paths: pass (under an accepted deviation); crosstalk: pass; copper and via current: pass (11 spots under an accepted deviation); copper independent of fill order: pass; DFM: pass (aspect ratio pending the board house's written confirmation) |
| 8 | Release package | fail (2 of 3) | late analyses closed for the first build: pass; release review for the chosen manufacturer: pass; fab package regenerated from the approved board, "READY TO ORDER": **fail** (package ready for quotes, not ordered) |
| 9 | Bring-up and test | fail | late analyses closed with test evidence: fail; bring-up and test results: fail (no boards yet; see [../results/](../results/README.md)) |

Per-gate numbers: [gate_results.md](gate_results.md). How the stages moved over time: [stage_history.csv](stage_history.csv).

Note on 2026-12-22: the regenerated status read "board stage 1" for one day. The assembler's alternate-part list had
replaced a part, and the new part's datasheet could only be downloaded by hand, so the stage 2 register gate failed.
Filing the datasheet and checking its land pattern brought the board back to stage 7. The stage walk is strict on
purpose: a later stage does not count while an earlier one fails.
