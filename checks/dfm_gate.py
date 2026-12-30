"""dfm_gate.py BOARD [DRC.json] [--report OUT.md] [--waivers drc_waivers.csv] [--register ...]
            [--aspect 10] [--ring 0.10] [--mask-dam 0.10] [--balance 0.25]
            [--bga U1] [--vippo-entry D-37] [--vippo-areas areas.json]          (KiCad python: needs pcbnew)

Manufacturability against the chosen board houses' published multilayer limits (stage 7, board-design-generator analysis checklist
item 8). Each check prints PASS or FAIL with its criterion; exit 1 when any check fails.

  drc       every KiCad DRC error matched to a waiver row under an accepted register entry (same matching as
            drc_register_gate.py); no hole-to-hole, co-located hole, copper-to-edge, hole clearance or solder-mask
            bridge finding at all; 0 unconnected
  ring      via annular ring (pad - drill) / 2 >= --ring
  aspect    board thickness / smallest via drill <= --aspect. A board above the limit passes only while the register
            entry named by --aspect-entry has a status containing "pending" (the board house's written confirmation
            is awaited) or "accepted"
  vippo     every via whose land touches an SMD pad of its own net (exposed thermal pads excluded) lies under the BGA
            (--bga), in an approved area (--vippo-areas: {"name": [x0, y0, x1, y1]}), or, while the --vippo-entry
            register entry is accepted, anywhere, provided its drill is in the fill window (0.15-0.50 mm) and its hole
            edge is >= 0.45 mm from any through hole
  sliver    solder-mask web between openings of different pads on one side >= --mask-dam, or none at all
  silk      no silkscreen over exposed copper
  fiducial  at least 3 global fiducials and 2 within 18 mm of the BGA's centre
  balance   copper area of mirror layer pairs (L1/Ln, L2/Ln-1, ...) within --balance (fraction of board area)

What it does not check: stack-up symmetry (copper weight and dielectric per mirror pair). That is board-design-generator's
tools/stackup_check.py, added after a board house found B-100's stack-up was not symmetric at quotation.

Example (not runnable here: the board is not in this repository):
    "<KiCad>/bin/python.exe" -X utf8 checks/dfm_gate.py hw/board.kicad_pcb --report docs/dfm.md --bga U1
"""
import argparse
import collections
import json
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import ROOT, DrcWaivers, accepted, drc_json, load_register, read_csv, sha16  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("drc", nargs="?", default="")
ap.add_argument("--report", default="")
ap.add_argument("--waivers", default=os.path.join(ROOT, "hw/drc_waivers.csv"))
ap.add_argument("--register", default=None)
ap.add_argument("--aspect", type=float, default=10.0)
ap.add_argument("--aspect-entry", default="", help="register entry that carries an aspect ratio above the limit")
ap.add_argument("--ring", type=float, default=0.10)
ap.add_argument("--mask-dam", type=float, default=0.10)
ap.add_argument("--balance", type=float, default=0.25)
ap.add_argument("--bga", default="U1")
ap.add_argument("--vippo-entry", default="")
ap.add_argument("--vippo-areas", default="")
A = ap.parse_args()

b = pcbnew.LoadBoard(A.board)
T = pcbnew.ToMM
REG = load_register(A.register)
OUT, FAIL = [], []


def res(name, ok, msg, items=()):
    OUT.append("%s %-9s %s" % ("PASS" if ok else "FAIL", name, msg))
    for i in list(items)[:12]:
        OUT.append("      " + str(i))
    if not ok:
        FAIL.append(name)


# drc
A.drc = A.drc or drc_json(A.board)
d = json.load(open(A.drc))
errs = [v for v in d["violations"] if v["severity"] == "error"]
E = DrcWaivers(read_csv(A.waivers), REG).assign(errs)
unw = [(v["type"], v["items"][0]["description"][:60], v["items"][0]["pos"]) for v in errs if not accepted(REG, E[id(v)])]
hard = ("hole_to_hole", "holes_co_located", "copper_edge_clearance", "solder_mask_bridge", "hole_clearance")
bad_w = [(v["type"], v["items"][0]["description"][:60], v["items"][0]["pos"]) for v in d["violations"] if v["type"] in hard]
unc = len(d.get("unconnected_items", []))
res("drc", not unw and not bad_w and unc == 0, "errors %d (%d waived), hole/edge/mask findings %d, unconnected %d"
    % (len(errs), len(errs) - len(unw), len(bad_w), unc), unw + bad_w)

# vias: ring, aspect
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
thick = T(b.GetDesignSettings().GetBoardThickness())
sizes = collections.Counter((round(T(v.GetWidth(pcbnew.F_Cu)), 2), round(T(v.GetDrillValue()), 2)) for v in vias)
small = [(dd, h) for (dd, h) in sizes if (dd - h) / 2 < A.ring - 1e-6]
res("ring", not small, "via sizes %s; ring >= %.2f mm" % (dict(sizes), A.ring), small)
mind = min(h for _, h in sizes)
asp_ok = thick / mind <= A.aspect + 1e-6
st = REG.get(A.aspect_entry, "")
asp_carried = (not asp_ok) and ("pending" in st or "accepted" in st)
res("aspect", asp_ok or asp_carried, "%.2f mm / %.2f mm drill = %.1f:1 against %.1f:1%s"
    % (thick, mind, thick / mind, A.aspect, " (%s: %s)" % (A.aspect_entry, st[:50]) if asp_carried else ""))

# via in pad
areas = json.load(open(A.vippo_areas)) if A.vippo_areas else {}
fps = list(b.GetFootprints())
bga, by_net, thermal = None, collections.defaultdict(list), set()
for f in fps:
    if f.GetReference() == A.bga:
        bga = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    pl = list(f.Pads())
    big = max(pl, key=lambda q: q.GetSizeX() * q.GetSizeY()) if len(pl) >= 3 else None
    for p in pl:
        if p is big and T(p.GetSizeX()) * T(p.GetSizeY()) >= 1.5:
            thermal.add(p.m_Uuid.AsString())
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            by_net[p.GetNetCode()].append((f.GetReference(), p))
outside = []
for v in vias:
    pos = v.GetPosition()
    hit = next(((ref, p) for ref, p in by_net.get(v.GetNetCode(), []) if p.HitTest(pos, v.GetWidth(pcbnew.F_Cu) // 2)), None)
    if not hit or hit[1].m_Uuid.AsString() in thermal:
        continue
    x, y = T(pos.x), T(pos.y)
    if (bga is not None and bga.Contains(pos)) or any(a[0] <= x <= a[2] and a[1] <= y <= a[3] for a in areas.values()):
        continue
    outside.append(("%s.%s" % (hit[0], hit[1].GetNumber()), round(x, 3), round(y, 3), round(T(v.GetDrillValue()), 2)))
holes = [(T(p.GetPosition().x), T(p.GetPosition().y), T(min(p.GetDrillSize().x, p.GetDrillSize().y)))
         for f in fps for p in f.Pads() if p.GetDrillSize().x > 0]


def pth_gap(x, y, dr):
    return min(math.hypot(x - hx, y - hy) - dr / 2 - hd / 2 for hx, hy, hd in holes) if holes else 99


if A.vippo_entry and accepted(REG, A.vippo_entry):
    cond = [o for o in outside if not (0.15 - 1e-6 <= o[3] <= 0.50 + 1e-6) or pth_gap(o[1], o[2], o[3]) < 0.45 - 1e-6]
    res("vippo", not cond, "in-pad vias outside the BGA and approved areas: %d, carried under %s; failing its conditions "
        "(drill 0.15-0.50 mm, >= 0.45 mm to a through hole): %d" % (len(outside), A.vippo_entry, len(cond)), cond)
else:
    res("vippo", not outside, "in-pad vias outside the BGA and approved areas: %d" % len(outside), outside)

# solder-mask slivers
sl = []
for lay in (pcbnew.F_Mask, pcbnew.B_Mask):
    ps = []
    for f in fps:
        for p in f.Pads():
            if not p.IsOnLayer(lay):
                continue
            e = T(p.GetSolderMaskExpansion(lay)) if hasattr(p, "GetSolderMaskExpansion") else 0
            bb = p.GetBoundingBox()
            ps.append((T(bb.GetLeft()) - e, T(bb.GetTop()) - e, T(bb.GetRight()) + e, T(bb.GetBottom()) + e,
                       f.GetReference() + "." + p.GetNumber()))
    ps.sort()
    for i, a in enumerate(ps):
        for c in ps[i + 1:]:
            if c[0] > a[2] + A.mask_dam:
                break
            gx, gy = max(c[0] - a[2], a[0] - c[2], 0), max(c[1] - a[3], a[1] - c[3], 0)
            g = math.hypot(gx, gy) if gx and gy else max(gx, gy)
            if 0 < g < A.mask_dam - 1e-6:
                sl.append((a[4], c[4], round(g, 3)))
res("sliver", not sl, "mask webs under %.2f mm between pad openings: %d" % (A.mask_dam, len(sl)), sl)

# silk over copper
so = [v for v in d["violations"] if v["type"] == "silk_over_copper"]
res("silk", not so, "silk over exposed copper: %d" % len(so), [v["items"][0]["description"][:50] for v in so])

# fiducials
fid = [f for f in fps if "fiducial" in f.GetFPIDAsString().lower() or f.GetReference().startswith("FID")]
loc = [f for f in fid if bga is not None and
       math.hypot(T(f.GetPosition().x - bga.GetCenter().x), T(f.GetPosition().y - bga.GetCenter().y)) <= 18]
res("fiducial", len(fid) >= 3 and len(loc) >= 2, "fiducials %d (>= 3), near %s %d (>= 2)" % (len(fid), A.bga, len(loc)))

# copper balance: zone fill + track + pad area per layer over the board area
bb = b.GetBoardEdgesBoundingBox()
area = T(bb.GetWidth()) * T(bb.GetHeight())
cu = collections.defaultdict(float)
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for l in z.GetLayerSet().CuStack():
        if z.HasFilledPolysForLayer(l):
            cu[b.GetLayerName(l)] += z.GetFilledPolysList(l).Area() / 1e12
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T:
        cu[b.GetLayerName(t.GetLayer())] += T(t.GetLength()) * T(t.GetWidth())
for f in fps:
    for p in f.Pads():
        for l in p.GetLayerSet().CuStack():
            cu[b.GetLayerName(l)] += T(p.GetSizeX()) * T(p.GetSizeY()) * (0.785 if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else 1)
names = [b.GetLayerName(l) for l in b.GetEnabledLayers().CuStack()]
frac = {n: min(1.0, cu[n] / area) for n in names}
pairs = [(names[i], names[-1 - i]) for i in range(len(names) // 2)]
bal = [(a, round(frac[a], 2), c, round(frac[c], 2)) for a, c in pairs if abs(frac[a] - frac[c]) > A.balance]
res("balance", not bal, "copper fraction per layer %s; mirror pairs within %.2f" % ({n: round(frac[n], 2) for n in names}, A.balance), bal)

h = sha16(A.board)
line = ("Result: pass, DFM on board %s" % h) if not FAIL else ("Result: fail, DFM on board %s: %s" % (h, ", ".join(FAIL)))
print("\n".join(OUT))
print(line)
if A.report:
    with open(A.report, "w", encoding="utf-8") as f:
        f.write("# DFM check, generated by checks/dfm_gate.py\n\nBoard SHA-256 %s. Limits: aspect %.1f:1, ring %.2f mm, "
                "mask web %.2f mm, copper balance %.2f.\n\n```\n%s\n```\n\n%s\n"
                % (h, A.aspect, A.ring, A.mask_dam, A.balance, "\n".join(OUT), line))
sys.exit(1 if FAIL else 0)
