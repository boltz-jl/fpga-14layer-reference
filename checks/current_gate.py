"""current_gate.py BOARD --cases CASES.json [--waivers current_waivers.csv] [--report OUT.md] [--dump D.json]
                  [--via-rating 0.20:0.5,0.15:0.35] [--plating 0.020] [--nets NET1,NET2]

Copper and via current on the board's own copper (stage 7, board-design-generator analysis checklist item 6). Plain Python with numpy
and scipy; the copper comes from cu_dump.py, run with KiCad's python (zones refilled with the board's own rules).

For each supply in the cases file it solves the DC current distribution on that net's copper: tracks, vias with one
node per layer, pads, and zone fills rasterised on a 0.1 mm grid, with the worst-case sources and sinks of the case.
Then it checks every element:

  tracks   current <= the IPC-2152 baseline rating for a 10 K rise (IPC-2221 external-curve fit), the layer's copper
           thickness taken from the board's stack-up
  vias     barrel current <= the design rule for that drill (--via-rating DRILL:AMPS,..., largest drill not above
           the via's drill)
  pours    sheet current <= the rating of a 1 mm wide track per mm of width, away from via and pad entries (0.6 mm)
  joins    every source and sink of a case on one copper island

A finding passes when the waiver CSV lists it (net, kind, layer, x, y within 0.5 mm, value at or under max, entry)
under an accepted register entry; each waiver row covers one finding. Exit 0 only when every case passes.

Cases file (see examples/current_cases.example.json):
    {"+1V0": {"src": {"U10": 6.0}, "snk": {"U1": 6.0}}, ...}
  a key is a reference (all pads of that part on the net share the current) or a single pad "U1.A3".

On B-100 the first run on the routed board found 20 elements over their rating; copper fixes brought it to 11, and a
temperature-rise calculation at each of those 11 (0.06 to 0.94 K above the surrounding board) let the owner accept
them as a deviation.
"""
import argparse
import collections
import json
import math
import os
import subprocess
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from matplotlib.path import Path
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import ROOT, accepted, capped, kicad_python, load_register, read_csv, sha16  # noqa: E402

H = 0.1          # raster cell, mm
RHO = 1.72e-5    # copper resistivity, ohm mm
GBIG = 1e4       # joint conductance, S


def ipc(w, t, dT=10.0):
    """IPC-2152 baseline (IPC-2221 external-curve fit): amps for width w and thickness t in mm."""
    a = w * t / 0.0254 ** 2
    return 0.048 * dT ** 0.44 * a ** 0.725


ap = argparse.ArgumentParser()
ap.add_argument("board")
ap.add_argument("--cases", required=True)
ap.add_argument("--waivers", default=os.path.join(ROOT, "hw/current_waivers.csv"))
ap.add_argument("--register", default=None)
ap.add_argument("--report", default="")
ap.add_argument("--dump", default="")
ap.add_argument("--nets", default="")
ap.add_argument("--via-rating", default="0.20:0.5,0.15:0.35")
ap.add_argument("--plating", type=float, default=0.020, help="via barrel plating, mm")
A = ap.parse_args()

VR = sorted((float(d), float(i)) for d, i in (x.split(":") for x in A.via_rating.split(",")))


def via_rating(drill):
    r = [i for d, i in VR if d <= drill + 1e-6]
    return r[-1] if r else VR[0][1]


REG = load_register(A.register)
WV = read_csv(A.waivers)
WUSED, WAIVED = set(), collections.Counter()


def waiver(net, kind, layer, x, y, val):
    for i, w in enumerate(WV):
        if i in WUSED or w["net"] != net or w["kind"] != kind or w["layer"] != layer:
            continue
        if math.hypot(float(w["x"]) - x, float(w["y"]) - y) > 0.5 or val > float(w["max"]) + 1e-9:
            continue
        WUSED.add(i)
        ok = accepted(REG, w["entry"])
        if ok:
            WAIVED[w["entry"]] += 1
        return w["entry"], ok
    return None, False


def tag(over, e, ok):
    if over and e:
        return "WAIVED %s" % e if ok else "OVER (%s not accepted)" % e
    return "OVER" if over else "    "


sha = sha16(A.board)
dump = A.dump or os.path.join(os.environ.get("TEMP", "/tmp"), "cu_dump_%s.json" % sha)
if not os.path.exists(dump):
    subprocess.run(capped([kicad_python(), "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "cu_dump.py"),
                           A.board, dump, "fill"]), check=True, stdout=subprocess.DEVNULL)
d = json.load(open(dump))
TH = dict(d["layers"])
ORD = [l for l, _ in d["layers"]]
DZ = d["thickness"] / (len(ORD) - 1)
cfg = {k: v for k, v in json.load(open(A.cases)).items() if not k.startswith("_")}
nets = A.nets.split(",") if A.nets else list(cfg)
OUT, FAILS = [], []


def say(s):
    OUT.append(s)
    print(s)


for N in nets:
    C = cfg[N]
    idx, E = {}, []          # nodes; edges (i, j, conductance, kind, ref)

    def node(k):
        if k not in idx:
            idx[k] = len(idx)
        return idx[k]

    cells = collections.defaultdict(dict)        # layer -> {(i, j): node}
    for z in d["z"]:
        if z[0] != N or z[1] not in TH:
            continue
        L, pts = z[1], np.array(z[3])
        P = Path(pts)
        i0, j0 = math.floor(pts[:, 0].min() / H), math.floor(pts[:, 1].min() / H)
        i1, j1 = math.ceil(pts[:, 0].max() / H), math.ceil(pts[:, 1].max() / H)
        I, J = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1), indexing="ij")
        c = np.stack([(I.ravel() + .5) * H, (J.ravel() + .5) * H], 1)
        m = P.contains_points(c)
        for h in z[4]:
            if len(h) > 2:
                m &= ~Path(np.array(h)).contains_points(c)
        for ii, jj in zip(I.ravel()[m], J.ravel()[m]):
            cells[L][(ii, jj)] = node(("c", L, ii, jj))
    gs = {L: TH[L] / RHO for L in TH}            # sheet conductance of a square cell
    for L, cs in cells.items():
        for (i, j), n in cs.items():
            for di, dj in ((1, 0), (0, 1)):
                m2 = cs.get((i + di, j + dj))
                if m2 is not None:
                    E.append((n, m2, gs[L], "z", L))

    def cells_near(L, x, y, r):
        cs = cells.get(L)
        if not cs:
            return []
        return [cs[(i, j)] for i in range(math.floor((x - r) / H), math.floor((x + r) / H) + 1)
                for j in range(math.floor((y - r) / H), math.floor((y + r) / H) + 1)
                if (i, j) in cs and math.hypot((i + .5) * H - x, (j + .5) * H - y) <= r + H * .71]

    def cells_box(L, x0, y0, x1, y1):
        cs = cells.get(L)
        if not cs:
            return []
        return [cs[(i, j)] for i in range(math.floor(x0 / H), math.floor(x1 / H) + 1)
                for j in range(math.floor(y0 / H), math.floor(y1 / H) + 1)
                if (i, j) in cs and x0 <= (i + .5) * H <= x1 and y0 <= (j + .5) * H <= y1]

    pads = [p for p in d["p"] if p[0] == N]
    padn = {}
    for p in pads:
        n = node(("p", p[1]))
        padn[p[1]] = (n, p)
        for L in p[6]:
            if L in TH:
                for c in cells_box(L, p[2] - .06, p[3] - .06, p[4] + .06, p[5] + .06):
                    E.append((n, c, GBIG, "pz", p[1]))
    vias = [v for v in d["v"] if v[0] == N]
    for k, v in enumerate(vias):
        g = math.pi * A.plating * (v[4] + A.plating) / (RHO * DZ)    # barrel segment between adjacent layers
        for li, L in enumerate(ORD):
            n = node(("v", k, L))
            if li:
                E.append((node(("v", k, ORD[li - 1])), n, g, "vb", (k, ORD[li - 1], L)))
            for c in cells_near(L, v[1], v[2], v[3] / 2 + .06):
                E.append((n, c, GBIG, "vz", k))
        for nm, (pn, p) in padn.items():
            if p[2] <= v[1] <= p[4] and p[3] <= v[2] <= p[5]:
                for L in p[6]:
                    if L in TH:
                        E.append((pn, node(("v", k, L)), GBIG, "vp", k))
    trs = [t for t in d["t"] if t[0] == N and t[1] in TH]
    ends = collections.defaultdict(list)
    for k, t in enumerate(trs):
        L, w = t[1], t[6]
        a, b = node(("t", k, 0)), node(("t", k, 1))
        E.append((a, b, (w * TH[L] / RHO) / max(math.dist(t[2:4], t[4:6]), 1e-4), "t", k))
        for e, (x, y) in ((a, t[2:4]), (b, t[4:6])):
            ends[L].append((e, x, y, w, k))
            for c in cells_near(L, x, y, w / 2):
                E.append((e, c, GBIG, "tz", k))
            for kv, v in enumerate(vias):
                if math.hypot(v[1] - x, v[2] - y) <= v[3] / 2 + 1e-3:
                    E.append((e, node(("v", kv, L)), GBIG, "tv", k))
            for nm, (pn, p) in padn.items():
                if L in p[6] and p[2] - 1e-3 <= x <= p[4] + 1e-3 and p[3] - 1e-3 <= y <= p[5] + 1e-3:
                    E.append((e, pn, GBIG, "tp", k))
    for L, es in ends.items():
        for i in range(len(es)):                 # end to end
            for j in range(i + 1, len(es)):
                if es[i][4] != es[j][4] and math.hypot(es[i][1] - es[j][1], es[i][2] - es[j][2]) <= (es[i][3] + es[j][3]) / 2:
                    E.append((es[i][0], es[j][0], GBIG, "tt", 0))
        for (e, x, y, w, k) in es:               # T-junction: an end on another segment's body
            for k2, t2 in enumerate(trs):
                if k2 == k or t2[1] != L:
                    continue
                ax, ay, bx, by = t2[2:6]
                dx, dy = bx - ax, by - ay
                l2 = dx * dx + dy * dy
                if l2 < 1e-9:
                    continue
                u = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / l2))
                if math.hypot(ax + u * dx - x, ay + u * dy - y) <= (t2[6] + w) / 2:
                    E.append((e, node(("t", k2, 0 if u < .5 else 1)), GBIG, "tT", 0))

    n = len(idx)
    E2 = np.array([(a, b, g) for a, b, g, *_ in E])
    Am = sp.coo_matrix((E2[:, 2], (E2[:, 0].astype(int), E2[:, 1].astype(int))), shape=(n, n)).tocsr()
    Am = Am + Am.T
    Gm = sp.diags(np.asarray(Am.sum(1)).ravel()) - Am
    inj = np.zeros(n)

    def keys(key):
        return [nm for nm in padn if nm == key or nm.split(".")[0] == key]

    def put(spec, sign):
        for key, amp in spec.items():
            ks = keys(key)
            if not ks:
                say("  !! no pad %s" % key)
                FAILS.append((N, "no pad " + key))
                continue
            for nm in ks:
                inj[padn[nm][0]] += sign * amp / len(ks)

    put(C["src"], +1)
    put(C["snk"], -1)
    _, lab = connected_components(Am, directed=False)
    s0 = padn[keys(list(C["src"])[0])[0]][0]
    keep = np.where(lab == lab[s0])[0]
    lost = [k for k in list(C["src"]) + list(C["snk"]) if all(lab[padn[nm][0]] != lab[s0] for nm in keys(k))]
    if lost:
        say("  FAIL not on the source island: %s" % lost)
        FAILS.append((N, "split"))
    inj[np.setdiff1d(np.arange(n), keep)] = 0
    Gk = Gm[keep][:, keep].tocsc()
    ik = inj[keep]
    ref = len(keep) - 1                          # last node as the voltage reference
    V = np.zeros(len(keep))
    V[:ref] = sla.spsolve(Gk[:ref, :ref], ik[:ref])
    Vf = np.zeros(n)
    Vf[keep] = V
    vsrc = Vf[padn[keys(list(C["src"])[0])[0]][0]]
    say("=== %s: %.2f A in; drop source->sinks: %s" % (N, sum(C["src"].values()), ", ".join(
        "%s %.1f mV" % (k, 1e3 * (vsrc - np.mean([Vf[padn[nm][0]] for nm in keys(k)]))) for k in C["snk"])))

    bad = []
    for a, b, g, kind, r_ in E:
        if kind == "t":
            t = trs[r_]
            I = abs(Vf[a] - Vf[b]) * g
            if I > 0.05:
                bad.append((I / ipc(t[6], TH[t[1]]), I, ipc(t[6], TH[t[1]]), t))
    bad.sort(key=lambda x: -x[0])
    say("  tracks carrying > 50 mA: %d; over the IPC-2152 10 K rating: %d" % (len(bad), sum(1 for x in bad if x[0] > 1)))
    tw = {}
    for q, I, r, t in bad:
        if q > 1:
            e, ok = waiver(N, "track", t[1], (t[2] + t[4]) / 2, (t[3] + t[5]) / 2, I)
            tw[id(t)] = (e, ok)
            if not ok:
                FAILS.append((N, "track"))
    for q, I, r, t in bad[:12]:
        if q > 0.8:
            say("   %s %.2f A / %.2f A rated (%.0f%%)  %s w %.2f  %.2f/%.2f-%.2f/%.2f"
                % (tag(q > 1, *tw.get(id(t), (None, False))), I, r, 100 * q, t[1], t[6], *t[2:6]))

    vb = collections.defaultdict(float)
    for a, b, g, kind, r_ in E:
        if kind == "vb":
            vb[r_[0]] = max(vb[r_[0]], abs(Vf[a] - Vf[b]) * g)
    vl = sorted(((I, vias[k]) for k, I in vb.items() if I > 0.05), key=lambda x: -x[0])
    say("  vias carrying > 50 mA: %d" % len(vl))
    vw = {}
    for I, v in vl:
        if I > via_rating(v[4]):
            e, ok = waiver(N, "via", "-", v[1], v[2], I)
            vw[id(v)] = (e, ok)
            if not ok:
                FAILS.append((N, "via"))
    for I, v in vl[:12]:
        rr = via_rating(v[4])
        if I > 0.8 * rr:
            say("   %s %.2f A  via %.2f/%.2f %.2f/%.2f  (rule %.2f A)" % (tag(I > rr, *vw.get(id(v), (None, False))), I, *v[1:5], rr))

    att = [(v[1], v[2]) for v in vias] + [(p[7], p[8]) for p in pads]
    for L, cs in cells.items():
        jx, jy = collections.defaultdict(float), collections.defaultdict(float)
        for (i, j), nn in cs.items():
            m2 = cs.get((i + 1, j))
            if m2 is not None:
                I = (Vf[nn] - Vf[m2]) * gs[L]
                jx[(i, j)] += I / 2
                jx[(i + 1, j)] += I / 2
            m2 = cs.get((i, j + 1))
            if m2 is not None:
                I = (Vf[nn] - Vf[m2]) * gs[L]
                jy[(i, j)] += I / 2
                jy[(i, j + 1)] += I / 2
        lim = ipc(1.0, TH[L])
        js = sorted(((math.hypot(jx[c], jy[c]) / H, c) for c in cs), reverse=True)
        far = [(j, c) for j, c in js[:4000]
               if min(math.hypot((c[0] + .5) * H - x, (c[1] + .5) * H - y) for x, y in att) > 0.6]
        if far and far[0][0] > 0.05:
            j, c = far[0]
            px, py = (c[0] + .5) * H, (c[1] + .5) * H
            e, ok = waiver(N, "pour", L, px, py, j) if j > lim else (None, False)
            say("  %s pour %s: peak sheet current %.2f A/mm at %.2f/%.2f (away from via/pad entries); 1 mm rating %.2f A"
                % (tag(j > lim, e, ok), L, j, px, py, lim))
            if j > lim and not ok:
                FAILS.append((N, "pour " + L))

bynet = collections.Counter(n for n, _ in FAILS)
wv = "; passed under register entries: %s" % ", ".join("%s %d" % kv for kv in sorted(WAIVED.items())) if WAIVED else ""
if FAILS:
    res = "Result: fail, copper and via current on board %s: %d findings on %s%s" % (
        sha, len(FAILS), ", ".join("%s %d" % kv for kv in bynet.items()), wv)
else:
    res = "Result: pass, copper and via current (IPC-2152, 10 K) on board %s%s" % (sha, wv)
say(res)
if A.report:
    with open(A.report, "w", encoding="utf-8") as f:
        f.write("# Copper and via current (IPC-2152), generated by checks/current_gate.py\n\nBoard SHA-256 %s.\n\n```\n" % sha)
        f.write("\n".join(OUT[:-1]) + "\n```\n\n" + res + "\n")
sys.exit(1 if FAILS else 0)
