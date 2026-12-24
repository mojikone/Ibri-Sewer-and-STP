"""W22 layout (register _BRAIN/MODEL_FIXES_12_MODELS.md, M4, M5, M7): one corrected layout shared by the 12 cases.

1. Every conduit is oriented downstream (by its inverts; 8,712 are stored upstream-first) and given its line from the
   modeller's geometry (W17 S1.gpkg, same labels).
2. CHAINS: runs of pipes from a fixed node to the next. A node is fixed if it is not a plain pass-through manhole
   (one pipe in, one out): a head, a junction, an outfall or a station, a manhole receiving pumped flow.
3. BREAKS: inside a chain, every vertex or pass-through manhole where the line turns more than BEND degrees is a
   break point and carries a manhole (a sharp bend is a manhole, not a bend; straight pipes between manholes).
4. SPACING: each stretch between breaks is divided into n equal pipes, n = max(pipes it has now, ceil(length / Table 12
   spacing)), PAM-GUD-203 p30 Table 12: DN200-315 100 m, 350-900 120 m, 1000-1400 150 m, over 1400 200 m, taken at the
   smallest size any of the 12 issued designs gives the pipe. Existing pass-through manholes are moved, in order, to
   the equal positions (they keep their id, label and load); the extra positions get new manholes (no load).
   A 230 m street becomes 3 x 76.7 m, not 100 + 100 + 30.
5. GROUND at every manhole from the 0.5 m terrain (rule 6, Data/Terrain/Sat_0p5m/IBRI_0p5_VRT2.vrt), median of 3 x 3
   cells; the modeller's ground differs from it by -0.75 to +1.3 m (5-95 %), so it is replaced throughout (M15).
Writes results/final_0.75pc_SC1-SC4/inputs_w22/: conduits_network.csv, conduits_start_sizes.csv, manholes_network.csv,
catalogue.csv (same formats; inverts carry only the direction), pipes.gpkg (straight lines, by label), layout.json.
Usage: python layout_fix.py"""
import os, math, json, glob, shutil
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from shapely.geometry import LineString

HERE = os.path.dirname(os.path.abspath(__file__)); W22 = os.path.dirname(HERE); CL = os.path.dirname(W22)
INP = os.path.join(W22, "results", "final_0.75pc_SC1-SC4", "inputs")
OUT = os.path.join(W22, "results", "final_0.75pc_SC1-SC4", "inputs_w22"); os.makedirs(OUT, exist_ok=True)
GEO = os.path.join(CL, "W17", "Options 2026-10", "11_Network_options", "S1.gpkg")
DEM = os.path.join(CL, "..", "..", "Data", "Terrain", "Sat_0p5m", "IBRI_0p5_VRT2.vrt")
ISSUED = os.path.join(CL, "W18 NWS scenarios 2056-2071", "results", "final_0.75pc_SC1-SC4")
MINGAP = 5.0                                 # m
BEND = 10.0                                  # degrees; a straighter vertex is a digitising wobble, laid straight


def smax(dn): return 100.0 if dn <= 315 else 120.0 if dn <= 900 else 150.0 if dn <= 1400 else 200.0


C = pd.read_csv(os.path.join(INP, "conduits_network.csv")); C = C[C.active == True].copy()
S0 = pd.read_csv(os.path.join(INP, "conduits_start_sizes.csv")).set_index("label").size_label
M = pd.read_csv(os.path.join(INP, "manholes_network.csv")).set_index("id")
# W22 M16 (2026-12-24): in the delivered model three street runs have their inner manholes in reverse order: the drawn
# lines run M303-M297-M298-...-M302-M296 while the pipes join M303-M302-...-M297-M296 (likewise O12-M347..M343 and
# O1-M2227..M2221), so the first and last pipe of each run are drawn 485-534 m away from the manhole they join. The
# pipes are right (lengths, loads, flow path); the inner manholes' positions are put back in the pipes' order
# (reversed), with their ground, and those runs are drawn straight between their manholes.
FLIP = [("O12-M303", "O12-M296"), ("O12-M347", "O12-M343"), ("O1-M2227", "O1-M2221")]
_id = {l_: i_ for i_, l_ in M.label.items()}
_dn = {(u_ if si_ >= ti_ else d_): (d_ if si_ >= ti_ else u_) for u_, d_, si_, ti_ in zip(C.start, C.stop, C.start_inv, C.stop_inv)}
FLIPPED = []
for h_, e_ in FLIP:
    seq = [_id[h_]]
    while seq[-1] != _id[e_]: seq.append(_dn[seq[-1]])
    inner = seq[1:-1]; vals = M.loc[inner, ["x", "y", "ground"]].values[::-1]
    M.loc[inner, ["x", "y", "ground"]] = vals; FLIPPED.append([M.at[i_, "label"] for i_ in inner])
STRAIGHT = set(C.label[C.start.isin(sum([[_id[h_]] for h_, _ in FLIP], [])) | True].iloc[:0])
_flipnodes = {i_ for h_, e_ in FLIP for i_ in [_id[h_], _id[e_]]} | {_id[l_] for g_ in FLIPPED for l_ in g_}
STRAIGHT = set(C.label[C.start.isin(_flipnodes) & C.stop.isin(_flipnodes)])
RECON = FLIPPED
print("runs put back in order:", FLIPPED)
rev = C.start_inv < C.stop_inv
C["up"] = np.where(rev, C.stop, C.start); C["dn"] = np.where(rev, C.start, C.stop)
# smallest size per pipe over the 12 issued designs
dmin = None
for f in glob.glob(os.path.join(ISSUED, "SC*-*", "exports", "conduits_SC*-*a.csv")):
    s = pd.read_csv(f, usecols=["label", "size_label"]).set_index("label").size_label.str.extract(r"(\d+)")[0].astype(int)
    dmin = s if dmin is None else np.minimum(dmin, s.reindex(dmin.index).fillna(9999))
C["dmin"] = C.label.map(dmin).fillna(C.size_label.str.extract(r"(\d+)")[0].astype(int)).astype(int)
import shapely.wkt as _w                     # the model's own pipe lines, by element id (exported from the .stsw.sqlite)
_g = pd.read_csv(os.path.join(INP, "geometry_issued_model.tsv"), sep="\t").set_index("id").wkt
G = {lb: _w.loads(_g[i]) for i, lb in zip(C.id, C.label) if i in _g.index}
P = gpd.read_file(GEO, layer="manholes").set_index("label").geometry


def xy(n): return (M.at[n, "x"], M.at[n, "y"])


def line(r):                                  # the pipe's vertices from up to down, ends snapped to its manholes
    g = None if r.label in STRAIGHT else G.get(r.label); pts = list(g.coords) if g is not None else [xy(r.up), xy(r.dn)]
    a, b = xy(r.up), xy(r.dn)
    if math.dist(pts[0], a) + math.dist(pts[-1], b) > math.dist(pts[0], b) + math.dist(pts[-1], a): pts = pts[::-1]
    pts = [a] + pts[1:-1] + [b]
    out = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, out[-1]) > 0.5: out.append(p)
    if len(out) == 1: out.append(b)
    return out


def turn(a, b, c):
    u = (b[0] - a[0], b[1] - a[1]); v = (c[0] - b[0], c[1] - b[1]); nu, nv = math.hypot(*u), math.hypot(*v)
    if nu < 1e-6 or nv < 1e-6: return 0.0
    return math.degrees(math.acos(max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / nu / nv))))


indeg = C.dn.value_counts(); outdeg = C.up.value_counts()
recv = set()
for f in glob.glob(os.path.join(ISSUED, "SC*-*", "exports", "transfers_SC*-*.csv")):
    t = pd.read_csv(f); recv |= set(t.iloc[:, 2].astype(int))   # receiver manhole id column
plain = lambda n: n in M.index and indeg.get(n, 0) == 1 and outdeg.get(n, 0) == 1 and n not in recv
nxt = C.set_index("up")                       # one outgoing pipe per node in a tree
by_up = {u: r for u, r in zip(C.up, C.itertuples())}
GZ = {}                                       # node -> ground interpolated along its chain
new_c, new_m, moved, added, stats = [], [], {}, 0, {"chains": 0, "stretches": 0, "bend_manholes": 0}
nid = int(max(M.index.max(), C.id.max())) + 1
for r0 in [r for r in C.itertuples() if not plain(r.up)]:
    if True:                                  # one chain: from a fixed node through plain manholes to the next fixed node
        r = r0; chain = [r]; n = r.dn
        while plain(n): r = by_up[n]; chain.append(r); n = r.dn
        stats["chains"] += 1
        pts, mh_at = [], {}                   # polyline and the existing manholes on it (vertex index)
        for i, c in enumerate(chain):
            L = line(c); pts.extend(L if i == 0 else L[1:])
            if i < len(chain) - 1: mh_at[len(pts) - 1] = c.dn
        # breaks: start, end, every vertex turning more than BEND
        cum = np.concatenate([[0], np.cumsum([math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)])])
        cand = sorted([i for i in range(1, len(pts) - 1) if turn(pts[i - 1], pts[i], pts[i + 1]) > BEND],
                      key=lambda i: (i not in mh_at, -turn(pts[i - 1], pts[i], pts[i + 1])))
        brk = [0, len(pts) - 1]               # a bend closer than MINGAP to a manhole or a stronger bend is absorbed
        for i in cand:
            if all(abs(cum[i] - cum[j]) >= MINGAP for j in brk): brk.append(i)
        brk.sort()
        dmn = min(c.dmin for c in chain); size0 = chain[0].size_label; lab0 = chain[0].label
        inner = [mh_at[i] for i in sorted(mh_at)]   # pass-through manholes, in order
        kp = [0.0] + [cum[i] for i in sorted(mh_at)] + [cum[-1]]          # the modeller's ground at the old positions
        kg = [M.at[chain[0].up, "ground"]] + [M.at[mh_at[i], "ground"] for i in sorted(mh_at)] + \
             [M.at[chain[-1].dn, "ground"] if chain[-1].dn in M.index else np.nan]
        if np.isnan(kg[-1]): kp, kg = kp[:-1], kg[:-1]
        gz = lambda s_: float(np.interp(s_, kp, kg))
        nodes = [chain[0].up]
        for a, b in zip(brk[:-1], brk[1:]):
            stats["stretches"] += 1
            have = [mh_at[i] for i in sorted(mh_at) if a < i < b]
            Ls = cum[b] - cum[a]; n_p = max(len(have) + 1, math.ceil(Ls / smax(dmn) - 1e-6))
            pos = [cum[a] + Ls * k / n_p for k in range(1, n_p)]
            for k, s in enumerate(pos):
                j = int(np.searchsorted(cum, s) - 1); j = min(max(j, 0), len(pts) - 2); t = (s - cum[j]) / max(cum[j + 1] - cum[j], 1e-9)
                p = (pts[j][0] + t * (pts[j + 1][0] - pts[j][0]), pts[j][1] + t * (pts[j + 1][1] - pts[j][1]))
                if k < len(have): moved[have[k]] = p; nodes.append(have[k]); GZ[have[k]] = gz(s)
                else:
                    new_m.append({"id": nid, "label": f"{lab0}_m{k}", "x": p[0], "y": p[1]}); GZ[nid] = gz(s); nodes.append(nid); nid += 1; added += 1
            if b < len(pts) - 1:              # the break itself: an existing manhole or a new one
                if b in mh_at: nodes.append(mh_at[b]); moved.setdefault(mh_at[b], pts[b])
                else:
                    new_m.append({"id": nid, "label": f"{lab0}_b{b}", "x": pts[b][0], "y": pts[b][1]}); GZ[nid] = gz(cum[b]); nodes.append(nid); nid += 1
                    added += 1; stats["bend_manholes"] += 1
        nodes.append(chain[-1].dn)
        for k, (u, v) in enumerate(zip(nodes[:-1], nodes[1:])):
            src = chain[min(int(cum_frac := k * len(chain) / (len(nodes) - 1)), len(chain) - 1)]
            new_c.append({"parent": src.label, "start": u, "stop": v, "size": src.size_label})

# assemble
for m in new_m: M.loc[m["id"]] = {"label": m["label"], "active": True, "x": m["x"], "y": m["y"], "ground": np.nan,
                                    "rim": np.nan, "invert": np.nan, "diameter_m": M.diameter_m.iloc[0]}
for k, p in moved.items(): M.at[k, "x"], M.at[k, "y"] = p
# W22 M15 (2026-12-24): the 0.5 m terrain was tried and rejected here - local highs up to 8 m (embankments,
# structures) pushed whole branches deeper (manholes over 12 m 335 -> 466); the modeller's ground is kept and moved or
# new manholes take it interpolated along their street
gnew = M.ground.copy()
for k_, g_ in GZ.items(): gnew[k_] = g_
M["ground"] = M["rim"] = gnew.values; M["invert"] = M.ground - 2.0
CC = pd.DataFrame(new_c)
orig = {(u, d): i for u, d, i in zip(C.up, C.dn, C.id)}
ids = []
for u, v in zip(CC.start, CC.stop):
    if (u, v) in orig: ids.append(int(orig.pop((u, v))))
    else: ids.append(nid); nid += 1
CC["id"] = ids
cnt = CC.groupby("parent").cumcount(); multi = CC.parent.map(CC.parent.value_counts()) > 1
CC["label"] = np.where(multi, CC.parent + "_" + (cnt + 1).astype(str), CC.parent)
XY = M[["x", "y"]]
CC["length_m"] = [math.dist(XY.loc[a], XY.loc[b]) for a, b in zip(CC.start, CC.stop)]
cat = pd.read_csv(os.path.join(INP, "catalogue.csv")).set_index("nominal_mm").inside_mm
CC["diameter_mm"] = CC["size"].str.extract(r"(\d+)")[0].astype(int).map(cat)
CC["size_label"] = CC["size"]; CC["active"] = True; CC["start_inv"] = 1000.0; CC["stop_inv"] = 999.0
for f in ("flow_m3d", "velocity_ms", "depth_in_m", "depth_out_m"): CC[f] = 0.0
cols = ["id", "label", "start", "stop", "active", "length_m", "diameter_mm", "size_label", "start_inv", "stop_inv",
        "flow_m3d", "velocity_ms", "depth_in_m", "depth_out_m"]
CC[cols].to_csv(os.path.join(OUT, "conduits_network.csv"), index=False)
SS = CC[cols].copy(); SS["size_label"] = CC.parent.map(S0).fillna(CC.size_label)
SS.to_csv(os.path.join(OUT, "conduits_start_sizes.csv"), index=False)
M.reset_index().rename(columns={"index": "id"}).to_csv(os.path.join(OUT, "manholes_network.csv"), index=False)
shutil.copy(os.path.join(INP, "catalogue.csv"), OUT)
gpd.GeoDataFrame(CC[["label", "parent", "start", "stop", "length_m"]],
                 geometry=[LineString([XY.loc[a], XY.loc[b]]) for a, b in zip(CC.start, CC.stop)], crs="EPSG:32640") \
    .to_file(os.path.join(OUT, "pipes.gpkg"), layer="pipes", driver="GPKG")
L0, L1 = C.length_m.sum() / 1000, CC.length_m.sum() / 1000
over = (CC.length_m > CC.size_label.str.extract(r"(\d+)")[0].astype(int).map(smax) + 0.5).sum()
res = {"reconnected": RECON, "pipes_before": len(C), "pipes_after": len(CC), "manholes_added": added, "manholes_moved": len(moved),
       "km_before": round(L0, 2), "km_after": round(L1, 2), "pipes_over_spacing_after_by_start_size": int(over),
       "longest_m": round(CC.length_m.max(), 1), "shortest_m": round(CC.length_m.min(), 1), **stats,
       "ground_change_m_p5_p50_p95": np.percentile((gnew - pd.read_csv(os.path.join(INP, "manholes_network.csv")).set_index("id").ground)
                                                   .dropna(), [5, 50, 95]).round(2).tolist()}
json.dump(res, open(os.path.join(OUT, "layout.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
