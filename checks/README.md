# checks/: project gates that extend board-design-generator

board-design-generator ships the general tools (`board-design-generator/tools/`: `stage_gate.py`, `drc_gate.py`, `route_audit.py`, `part_register.py`,
`pad_coverage.py`, `stackup_check.py`, `fab_ready.py`, `fab_stock.py` and others). These scripts are the extra gates
written for B-100 and called from [`../stages.toml`](../stages.toml). They are rewritten here as reusable examples:
paths, register IDs and net names are generic.

**They will not run in this repository as it stands**: the board, its rules and its waiver lists are not published.
Point them at your own board. Each script's docstring says what it checks, why it exists and how it was used on B-100.

| Script | Stage | What it adds to board-design-generator | Needs |
|---|---|---|---|
| [`drc_register_gate.py`](drc_register_gate.py) | 6 routing | DRC waived finding by finding (by position, one row per finding) under accepted register entries, instead of ignoring a whole DRC type | Python, kicad-cli |
| [`route_audit_gate.py`](route_audit_gate.py) | 6 routing | limits on board-design-generator's `route_audit.py` counts; an accepted residual may shrink but never grow | Python, KiCad Python |
| [`length_gate.py`](length_gate.py) | 6 routing | DDR4 nets all routed, the expected number of them, and no skew or length finding from the board's custom rules | KiCad Python |
| [`board_signoff.py`](board_signoff.py) | 7 post-layout | a simulation report counts only if its pass line names the board file's SHA-256 | Python |
| [`current_gate.py`](current_gate.py) + [`cu_dump.py`](cu_dump.py) | 7 post-layout | DC current solve on each supply's real copper; tracks, vias and pours against IPC-2152 | numpy, scipy, matplotlib; KiCad Python for the dump |
| [`fill_stable.py`](fill_stable.py) | 7 post-layout | the copper does not change when the zones are refilled in another order | KiCad Python |
| [`dfm_gate.py`](dfm_gate.py) | 7 post-layout | ring, drill aspect ratio, via in pad, mask webs, silk, fiducials, copper balance against the board house's limits | KiCad Python |
| [`_common.py`](_common.py) | | register reading, waiver matching, DRC report cache, memory-cap prefix | |

[`examples/`](examples/) has the file formats the gates read: a deviation register, the three waiver lists, a current
cases file and via-in-pad areas. The values in them are illustrative, not B-100's.

## The pattern behind all of them

1. **A gate is a script with an exit code**, or a signoff file with a `Result: pass` line. No gate is "looked at".
2. **Every exception has a home.** A finding that is accepted rather than fixed goes into the deviation register with
   its condition, and the gate counts the waiver only while that entry reads `accepted` or `decided`. A proposed
   deviation hides nothing.
3. **Waivers are counted, not typed.** Each waiver row covers one finding, so the count can go down but a new finding
   of the same kind still fails.
4. **Evidence names the board.** Reports carry the board file's hash; a report run on an earlier layout stops counting.

Run heavy gates (anything that loads the board in KiCad) one at a time, with a memory cap: set `CAP_CMD` (see
`_common.py`). On a 14-layer board with ~3,600 vias a KiCad Python process peaks at about 0.5 to 2 GB.
