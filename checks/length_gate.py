"""length_gate.py BOARD --nets REGEX --expect N [--drc DRC.json]   (KiCad python: needs pcbnew)

Routing-stage length and skew gate for a DDR4 interface (stage 6).

Passes when
  1. every net whose name matches REGEX is fully routed (no unconnected item on it), and there are exactly N such
     nets (so a renamed or dropped net cannot make the gate pass by shrinking the set), and
  2. KiCad's DRC, run with the board's .kicad_dru, has no skew_out_of_range and no length_out_of_range finding.

The length and skew limits live in the custom rules file, not here: byte-lane DQ-to-DQS skew, pair skew, address and
command against CK, written from the memory controller's layout guide. On B-100 the interface had 71 nets.

Example (not runnable here: the board is not in this repository):
    "<KiCad>/bin/python.exe" checks/length_gate.py hw/board.kicad_pcb --nets "^/?DDR4_" --expect 71
"""
import argparse
import json
import os
import re
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import DrcWaivers, drc_json  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("--nets", required=True, help="regular expression for the interface's net names")
ap.add_argument("--expect", type=int, required=True, help="how many nets the interface has")
ap.add_argument("--drc", default="")
a = ap.parse_args()

b = pcbnew.LoadBoard(a.board)
rx = re.compile(a.nets)
nets = sorted(str(name).rsplit("/", 1)[-1] for name in b.GetNetsByName().keys() if rx.search(str(name)))

# Opens come from the DRC report's unconnected items. kicad-cli lists at most 499 of them, which is plenty for a gate
# run on a finished board; to track progress on a half-routed board, use KiCad's connectivity count instead.
d = json.load(open(a.drc or drc_json(a.board)))
open_nets = sorted({DrcWaivers.netof(it) for v in d.get("unconnected_items", []) for it in v["items"]} & set(nets))
complete = len(nets) - len(open_nets)
sk = [v for v in d["violations"] if v["type"] in ("skew_out_of_range", "length_out_of_range")]
ok = len(nets) == a.expect and not open_nets and not sk
print("%d of %d interface nets complete (expected %d nets)%s" % (complete, len(nets), a.expect,
      "; open: " + ", ".join(open_nets[:10]) if open_nets else ""))
print("DRC skew/length findings: %d" % len(sk))
print("Result: %s, length and skew" % ("pass" if ok else "fail"))
sys.exit(0 if ok else 1)
