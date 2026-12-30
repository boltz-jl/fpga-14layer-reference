# results/: after fabrication

**Status: pending fabrication.** B-100 is designed and its fabrication package has gone out for quotes; no board has
been built yet. This folder is the place for what the built boards show, set against what the gates predicted
(see [../evidence/gate_results.md](../evidence/gate_results.md)). Each subfolder fills in as its step is done.

| Folder | What will go in | Compared with | Status |
|---|---|---|---|
| [01-fab-dfm-feedback/](01-fab-dfm-feedback/) | the board house's DFM / engineering questions and our answers; its proposed stack-up and impedance report; the written answer on the 10.7:1 drill aspect ratio | DFM gate output, stack-up check | pending fabrication |
| [02-bare-board/](02-bare-board/) | bare-board inspection: electrical test result, impedance coupons, microsections of the 0.15 mm filled vias, bow and twist | IPC-6012 Class 2, impedance targets ±10 % | pending fabrication |
| [03-assembly-xray/](03-assembly-xray/) | assembly report, X-ray of the 484-ball FPGA and the DDR4 BGAs, any rework | BGA land and via-in-pad design | pending fabrication |
| [04-power-up/](04-power-up/) | first power-up: current at each step, rail voltages, sequencing captures, power-down captures | stage 4 sequencing and inrush analysis | pending fabrication |
| [05-ddr4/](05-ddr4/) | DDR4 training result and margins, memory test over temperature | stage 6 length and skew, stage 7 DDR4 SI | pending fabrication |
| [06-si-thermal/](06-si-thermal/) | eye captures on the pairs and clocks, PDN measurements, thermal images under load | stage 7 SI, PDN and thermal reports | pending fabrication |
| [07-photos/](07-photos/) | photos of the bare and assembled boards | the 3D renders in [../images/](../images/) | pending fabrication |
| [08-lessons/](08-lessons/) | what the hardware taught that the gates missed, and the gate or board-design-generator lesson each one became | [../evidence/findings_to_checks.md](../evidence/findings_to_checks.md) | pending fabrication |

## Predictions to check

The numbers the gates produced, so the measurements have something to be right or wrong against.

| Prediction (from the gates) | Predicted | Measured | Agrees? |
|---|---|---|---|
| Board house accepts 0.15 mm drills through 1.6 mm (10.7:1), filled and capped | carried as a deviation, pending | pending fabrication | |
| Impedance of 50 Ω single-ended and 100 Ω differential classes | within ±10 % | pending fabrication | |
| Power-up sequence and inrush | inside the analysed limits | pending fabrication | |
| Power-down: DDR4 VPP stays above VDD - 0.5 V on every path | +1.80 V margin | pending fabrication | |
| DDR4 trains and passes a memory test | DQ eye 539 mV, CA eye 310 mV (simulated) | pending fabrication | |
| Core-rail load-step droop | 8.4 mV (limit 10.1 mV) | pending fabrication | |
| FPGA junction at the hot case | 78.2 °C (limit 80 °C) | pending fabrication | |
| Hottest copper spot from current | at most 0.94 K above the surrounding board | pending fabrication | |

When a row is filled in, add the date, the board serial and the file that holds the measurement.
