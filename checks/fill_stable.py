"""fill_stable.py BOARD --cases CASES.json [WORKDIR]

The board's copper must not depend on zone fill order (stage 7).

Why: a plain re-save in KiCad re-orders the zones. Where two zones of different nets share a priority, or a pour joins
its net only through a neck at the minimum fill width, the refill can come out differently and a connection flips.
On B-100 this happened twice during post-layout work: once on an input supply band and once on a core-supply block on
the power layer. Nothing in DRC flags the risk before it happens. This check:

  1. tie test: no two copper zones of different nets on one layer with the same priority whose outlines overlap or
     come within 0.5 mm (teardrops, priority >= 30000, are skipped);
  2. two refills: the board as saved, and a copy with the zone list reversed, each refilled; pcbnew's unconnected count
     must be the same after both (the DRC gate judges the absolute number);
  3. the copper-current result (current_gate.py) of the two copies must list the same findings.

The reversed copy gets the board's .kicad_dru beside it: pcbnew's Save writes only the .kicad_pro, and without the
custom rules a neck fills differently. That exact gap once produced a false finding in this check.
Exit 0 only when all three hold.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import capped, kicad_python  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
args = [x for x in sys.argv[1:]]
if "--cases" not in args or not args:
    sys.exit(__doc__)
cases = args[args.index("--cases") + 1]
del args[args.index("--cases"):args.index("--cases") + 2]
board = os.path.abspath(args[0])
W = os.path.abspath(args[1] if len(args) > 1 else tempfile.mkdtemp(prefix="fillstable_"))
os.makedirs(W, exist_ok=True)

KPY = r'''
import sys, pcbnew
src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
cu = [z for z in b.Zones() if not z.GetIsRuleArea()]
ties = []
for L in b.GetEnabledLayers().CuStack():
    zs = [z for z in cu if z.IsOnLayer(L) and z.GetAssignedPriority() < 30000]
    for i, a in enumerate(zs):
        ba = a.GetBoundingBox(); ba.Inflate(500000)
        for c in zs[i + 1:]:
            if a.GetNetCode() == c.GetNetCode() or a.GetAssignedPriority() != c.GetAssignedPriority(): continue
            if not ba.Intersects(c.GetBoundingBox()): continue
            if a.Outline().Collide(c.Outline(), 500000):
                ties.append((b.GetLayerName(L), a.GetNetname().split("/")[-1], c.GetNetname().split("/")[-1], a.GetAssignedPriority()))
for t in ties: print("TIE", *t)
print("ties", len(ties))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.BuildConnectivity()
print("unconnected_saved", b.GetConnectivity().GetUnconnectedCount(True))
b2 = pcbnew.LoadBoard(src)
zs = list(b2.Zones())
for z in zs: b2.Remove(z)
for z in reversed(zs): b2.Add(z)
pcbnew.ZONE_FILLER(b2).Fill(b2.Zones()); b2.BuildConnectivity()
print("unconnected_reversed", b2.GetConnectivity().GetUnconnectedCount(True))
b2.Save(dst)
'''
kp = os.path.join(W, "fs_k.py")
open(kp, "w").write(KPY)
rev = os.path.join(W, "reversed.kicad_pcb")
for f in ("reversed.kicad_dru", "saved_cu.json", "reversed_cu.json"):   # stale dumps would be reused by current_gate
    if os.path.exists(os.path.join(W, f)):
        os.remove(os.path.join(W, f))
dru = os.path.splitext(board)[0] + ".kicad_dru"
if not os.path.exists(os.path.splitext(board)[0] + ".kicad_pro") or not os.path.exists(dru):
    print("warning: no .kicad_pro/.kicad_dru beside the board; both fills use default rules")
out = subprocess.run(capped([kicad_python(), "-X", "utf8", kp, board, rev]), capture_output=True, text=True).stdout
print("\n".join(l for l in out.splitlines() if not re.search("swig", l, re.I)))
if os.path.exists(dru):
    shutil.copy(dru, os.path.join(W, "reversed.kicad_dru"))
ties = int(re.search(r"ties (\d+)", out).group(1))
us = int(re.search(r"unconnected_saved (\d+)", out).group(1))
ur = int(re.search(r"unconnected_reversed (\d+)", out).group(1))


def findings(b, tagname):
    o = subprocess.run([sys.executable, "-I", os.path.join(HERE, "current_gate.py"), b, "--cases", cases,
                        "--dump", os.path.join(W, tagname + "_cu.json")], capture_output=True, text=True).stdout
    res, net = [], ""
    for l in o.splitlines():
        m = re.match(r"=== (\S+):", l)
        if m:
            net = m.group(1)
            continue
        if "OVER" not in l:
            continue
        if "pour" in l:
            res.append(net + " pour " + l.split("pour ")[1].split(":")[0])          # net + layer
        elif " via " in l:
            res.append(net + " via " + l.split(" via ")[1].split()[0])            # net + position
        else:
            res.append(net + " track " + " ".join(l.split("rated")[1].split()[1:6]))   # net + layer, width, ends
    return res


a, c = findings(board, "saved"), findings(rev, "reversed")
diff = [l for l in a if l not in c] + [l for l in c if l not in a]
for l in diff[:20]:
    print("DIFF", l)
ok = ties == 0 and us == ur and not diff
print("Result: %s, fill order: zone ties %d, unconnected saved %d / reversed %d, current findings that differ %d"
      % ("pass" if ok else "fail", ties, us, ur, len(diff)))
sys.exit(0 if ok else 1)
