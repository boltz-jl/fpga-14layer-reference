"""drc_register_gate.py BOARD [--waivers drc_waivers.csv] [--register docs/deviations.md]

Routing-stage DRC gate that reads the deviation register (stage 6).

Runs KiCad's DRC with zones refilled and the board's own rules. Passes when there are 0 unconnected items and every
error is matched to a row of the waiver list (see _common.DrcWaivers) whose register entry is accepted or decided.
board-design-generator's tools/drc_gate.py can only ignore whole DRC types; this gate waives findings one by one, so the count can
shrink but never grow without someone adding a row and an accepted register entry.

Example (not runnable here: the board is not in this repository):
    python -I checks/drc_register_gate.py hw/board.kicad_pcb --waivers hw/drc_waivers.csv
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import ROOT, DrcWaivers, accepted, drc_json, load_register, read_csv  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("--waivers", default=os.path.join(ROOT, "hw/drc_waivers.csv"))
ap.add_argument("--register", default=None)
ap.add_argument("--drc", default="", help="an existing KiCad DRC JSON report (else one is made)")
a = ap.parse_args()

reg = load_register(a.register)
d = json.load(open(a.drc or drc_json(a.board)))
errs = [v for v in d["violations"] if v["severity"] == "error"]
entry = DrcWaivers(read_csv(a.waivers), reg).assign(errs)

by, bad = collections.Counter(), collections.Counter()
for v in errs:
    e = entry[id(v)]
    by[(v["type"], e)] += 1
    if not accepted(reg, e):
        bad[(v["type"], e or "no waiver")] += 1
unc = len(d.get("unconnected_items", []))
for (t, e), n in sorted(by.items(), key=str):
    print("%-40s %-8s %4d  register: %s" % (t, e, n, (reg.get(e or "", "-") or "-")[:40]))
print("unconnected", unc)
ok = unc == 0 and not bad
print("Result: %s, DRC%s" % ("pass" if ok else "fail",
                            "" if ok else ": " + ", ".join("%s (%s) %d" % (t, e, n) for (t, e), n in bad.items())))
sys.exit(0 if ok else 1)
