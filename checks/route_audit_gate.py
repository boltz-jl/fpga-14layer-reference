"""route_audit_gate.py BOARD [--waivers route_audit_waivers.csv] [--outer L1,L14] [--register ...]

Routing-stage gate on routing tidiness (stage 6): the geometry a board house's reviewer or a person reading the layout
judges. Runs board-design-generator's tools/route_audit.py with KiCad's python and compares each category with its limit:

  zero-length 0, duplicate 0, dangling end 0, via joining <2 layers 0, acute corner 0, off-45 angle 0,
  tiny segment <0.1 0, collinear split 0, outer-layer run >5 mm 0          (right-angle corners are allowed)

An accepted residual is listed in a waiver CSV (category, count, entry, reason): it raises that category's limit by
its count while the register entry is accepted or decided. The count is the residual on the board the entry was
accepted on, so a category may shrink but never grow. Exit 1 when any count is over its limit.

On B-100 the residual was mostly DDR4 and pair length-tuning steps, pad entries at the pad's own angle and BGA escape
segments (evidence/gate_results.md).

Example (not runnable here: the board is not in this repository):
    python -I checks/route_audit_gate.py hw/board.kicad_pcb --outer L1_TOP,L14_BOT
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import ROOT, accepted, capped, kicad_python, load_register, read_csv  # noqa: E402

LIM = {"zero-length": 0, "duplicate": 0, "dangling end": 0, "via joining <2 layers": 0, "acute corner": 0,
       "off-45 angle": 0, "tiny segment <0.1": 0, "collinear split": 0, "outer-layer run >5 mm": 0}

ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("--waivers", default=os.path.join(ROOT, "hw/route_audit_waivers.csv"))
ap.add_argument("--register", default=None)
ap.add_argument("--outer", default="F.Cu,B.Cu", help="outer copper layers by their board names")
ap.add_argument("--framework", default=os.environ.get("BOARD_DESIGN_GENERATOR", os.path.join(ROOT, "board-design-generator")))
a, extra = ap.parse_known_args()

reg = load_register(a.register)
W = {}
for w in read_csv(a.waivers):
    if w["category"] not in LIM:
        sys.exit("waiver list: unknown category %r" % w["category"])
    ok = accepted(reg, w["entry"])
    W[w["category"]] = (int(w["count"]) if ok else 0, w["entry"], ok)

out = subprocess.run(capped([kicad_python(), "-X", "utf8", os.path.join(a.framework, "tools/route_audit.py"), a.board,
                             "--outer", a.outer] + extra), capture_output=True, text=True).stdout
cnt = {}
for line in out.splitlines():
    for k in LIM:
        if line.startswith(k) and line[len(k):].strip().isdigit():
            cnt[k] = int(line[len(k):].strip())
lim = {k: LIM[k] + W.get(k, (0,))[0] for k in LIM}
bad = {k: cnt.get(k, 0) for k in LIM if cnt.get(k, 0) > lim[k]}
print(out)
for k in LIM:
    n, e, ok = W.get(k, (0, "-", False))
    print("%-26s %4d  limit %4d  %s" % (k, cnt.get(k, 0), lim[k], "%s (%s)" % (e, reg.get(e, "-")[:40]) if e != "-" else ""))
waived = sorted({W[k][1] for k in W if W[k][2] and cnt.get(k, 0) > LIM[k]})
if bad:
    tail = ": " + ", ".join("%s %d over %d" % (k, v, lim[k]) for k, v in bad.items())
elif waived:
    tail = " (residual within accepted register entries %s)" % ", ".join(waived)
else:
    tail = ""
print("Result: %s, route audit%s" % ("fail" if bad else "pass", tail))
sys.exit(1 if bad else 0)
