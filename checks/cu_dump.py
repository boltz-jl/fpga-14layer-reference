"""cu_dump.py BOARD OUT.json [fill]   (KiCad python: needs pcbnew)

Dump a board's copper for the post-layout checks that run in plain Python (current_gate.py): tracks, vias, pads,
filled zone outlines with their holes, and the copper layers in stack order with their thickness from the board's
stack-up. With "fill" the zones are refilled first; keep the .kicad_pro and .kicad_dru beside the board, or the fill
uses default rules and gives different copper.
"""
import json
import re
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
if len(sys.argv) > 3:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
T = pcbnew.ToMM


def sh(n):
    return str(n).split("/")[-1]


o = {"layers": [], "t": [], "v": [], "p": [], "z": []}
# copper thickness per layer from the board file's stack-up (the stack-up descriptor is not exposed to Python)
th = {}
txt = open(sys.argv[1], encoding="utf-8").read()
for m in re.finditer(r'\(layer "([^"]+)"\s*\(type "copper"\)\s*\(thickness ([0-9.]+)\)', txt):
    th[b.GetLayerID(m.group(1))] = float(m.group(2))
for l in b.GetEnabledLayers().CuStack():
    o["layers"].append([b.GetLayerName(l), th.get(l, 0.035)])
o["thickness"] = T(b.GetDesignSettings().GetBoardThickness())
for t in b.GetTracks():
    n = sh(t.GetNetname())
    if t.Type() == pcbnew.PCB_VIA_T:
        o["v"].append([n, T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetWidth(pcbnew.F_Cu)), T(t.GetDrillValue())])
    elif t.Type() == pcbnew.PCB_TRACE_T:
        o["t"].append([n, b.GetLayerName(t.GetLayer()), T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x),
                       T(t.GetEnd().y), T(t.GetWidth())])
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox()
        c = p.GetPosition()
        o["p"].append([sh(p.GetNetname()), f.GetReference() + "." + p.GetNumber(), T(bb.GetLeft()), T(bb.GetTop()),
                       T(bb.GetRight()), T(bb.GetBottom()), [b.GetLayerName(l) for l in p.GetLayerSet().CuStack()],
                       T(c.x), T(c.y), T(p.GetDrillSize().x), f.GetValue(), f.GetFPIDAsString()])
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for l in z.GetLayerSet().CuStack():
        if not z.HasFilledPolysForLayer(l):
            continue
        fp = z.GetFilledPolysList(l)
        for k in range(fp.OutlineCount()):
            ol = fp.Outline(k)
            holes = [fp.Hole(k, j) for j in range(fp.HoleCount(k))]
            o["z"].append([sh(z.GetNetname()), b.GetLayerName(l), z.GetZoneName(),
                           [[T(ol.CPoint(i).x), T(ol.CPoint(i).y)] for i in range(ol.PointCount())],
                           [[[T(h.CPoint(i).x), T(h.CPoint(i).y)] for i in range(h.PointCount())] for h in holes]])
json.dump(o, open(sys.argv[2], "w"))
print(len(o["layers"]), "layers;", len(o["t"]), "tracks;", len(o["v"]), "vias;", len(o["p"]), "pads;", len(o["z"]), "fills")
