# Gate results on the final board

Numbers from the gate reports on the final board file (December 2026). Net names are left out or generic; limits are
the design's own rules unless a standard is named.

## Board

| Item | Value |
|---|---|
| Size | 95.9 x 90.2 mm |
| Copper layers | 14 (5 signal, 7 plane, 2 outer), 1.6 mm finished, IPC-6012 Class 2 for the first build |
| Vias | 3,586 through vias only: 1,797 at 0.35/0.15 mm, 1,788 at 0.45/0.20 mm, 1 at 0.60/0.30 mm; all filled and capped (IPC-4761 Type VII); 659 in SMD pads |
| Parts | 894 in the netlist; 902 footprints with fiducials and mounting holes, 344 on top and 558 on the bottom |
| Nets | 856 |
| Narrowest track and gap | 0.09 mm / 0.09 mm (BGA fields) |
| Main parts | PolarFire SoC MPFS095T in FCVG484 (484 balls, 0.8 mm pitch), DDR4 in FBGA-96, eMMC |

## Stage 0 to 3

| Gate | Result |
|---|---|
| Requirements | agreed |
| Deviation register | 48 open entries disposed of by the owner in one review (closed as implemented, or accepted with conditions); "No fabrication decision open" |
| Part register | 258 part numbers, each with ordering code decoded, datasheet on file with SHA-256, land pattern checked: 0 need attention |
| ERC | 0 errors, 3 warnings accepted |
| Pad coverage | 0 footprint pads without a symbol pin outside the allow list (each allow line cites its datasheet table) |
| FPGA pin-out | every ball in the pin map matches the vendor tool's I/O report |

## Stage 4: pre-layout analysis (selected results)

| Gate | Result |
|---|---|
| Power-up and inrush | pass in LTspice, cross-checked with ngspice within 0.4 % |
| Power-down sequencing | failed first on one path: with the DRAM in standby, DDR4 VPP fell 0.04 V below VDD - 0.5 V. One added transistor disables the core regulator on that path too; margin now +1.80 V on every path |
| Reset and brown-out | pass on the maker's measured capacitance-vs-voltage curve of the bulk capacitor (55 % of nominal left at the lowest input after tolerances, 49 % needed) |
| Power-sequencing firmware | host-side fault-injection tests: a new test found that after a regulator's thermal shutdown the firmware released its disable one loop step early; fixed |

## Stage 6: routing

| Gate | Result |
|---|---|
| DRC | 237 errors, every one matched to a waiver row under an accepted deviation; 0 unconnected. Types: differential-pair gap and uncoupled length at BGA and connector breakouts (most), small vias where no standard via site exists (drill and diameter rules), via count on one pair |
| Netlist match | 0 differences: parts, values, footprints and the net of every pad |
| Floating copper | 0 |
| Route audit (residual under an accepted deviation; counts may shrink, never grow) | tiny segments under 0.1 mm 669 (DDR4 and pair length-tuning steps, 516 of them), off-45 angles 317 (pad entries at the pad's own angle, BGA escapes), outer-layer runs over 5 mm 168, acute corners 133 (45-degree branch joints in fan-outs; 24 leave a notch under 0.09 mm, asked of the board house as possible acid traps), collinear splits 105, dangling ends 64 (ends overlapping their pad by width: KiCad connects them, the audit tests the end point), single-layer vias 25, zero-length 1 |
| DDR4 length and skew | 71 of 71 nets complete; no skew or length finding from the custom rules; worst byte-lane DQ-to-DQS skew 2.0, 3.6 and 2.1 mm on the three lanes nearest their limit |
| DDR4 clean-up | staircase tuning re-laid as clean 0/45-degree runs: 1,548 jogs down to 701 with DQ, DQS, DM and CK lengths unchanged to three decimals |

## Stage 7: post-layout simulation (each report names the board's SHA-256)

| Gate | Result |
|---|---|
| DDR4 SI (IBIS, typical, slow and fast corners) | 0 of 110 signals failing at any corner. Command/address eye 310 mV against 200 mV needed; DQ eye 539 mV against 136 mV; DQ skew 21 ps against 62.5 ps; CA to CK 84 ps against 125 ps (with C/A parity disabled, a recorded deviation) |
| Differential pairs and clocks | eyes within 0.8 % of ideal; HCSL reference clock crossing voltage 0.35 to 0.39 V |
| Crosstalk | pairs: 0 of 39 over 10 %; DQ 64 mV against 200 mV; CA 40 mV against 55 mV |
| Return paths | 228 of 355 fast-net vias have no ground via within 1 mm; all listed, none new since the deviation was accepted |
| PDN | core rail AC impedance 13 to 16 mΩ; load-step droop 8.4 mV against 10.1 mV. The 3.3 V rail first failed (120 mΩ) on a generic regulator model; with the regulator's own loop model it is 54 to 99 mΩ against 99 mΩ |
| Thermal (FEM on the board model, hot case) | FPGA junction 78.2 °C against 80 °C; DDR4 80.9 °C against 85 °C; regulators 86 to 89 °C against 105 °C |
| Copper and via current (IPC-2152, 10 K) | 20 elements over rating on the first routed board; 11 after copper fixes; each of the 11 has a computed temperature rise of 0.06 to 0.94 K above the surrounding board and an IR drop under 3 mV, accepted as a deviation |
| Fill order | 0 zone ties; same unconnected count and same current findings with the zone list reversed |
| DFM | pass on every line; aspect ratio 10.7:1 carried pending the board house's written confirmation. Full output: [stage_reports/dfm.md](stage_reports/dfm.md) |

## Stage 8: release

| Gate | Result |
|---|---|
| Late analyses (checklist items 9 to 16) | items that can change the board closed by analysis on the as-built board; the rest are entry criteria for test |
| Release review | recorded for the chosen manufacturer |
| Fab package | generated (Gerbers, drill, IPC-D-356, BOM, placement, stack-up, fabrication notes, assembly drawings) and sent for quotes; **not ordered**, so this gate still fails |
