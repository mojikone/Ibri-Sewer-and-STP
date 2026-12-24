"""W22 layout (register _BRAIN/MODEL_FIXES_12_MODELS.md, M4, M5, M7): one corrected layout shared by the 12 cases.

1. Every conduit is oriented downstream (by its inverts; 8,712 are stored upstream-first) and given its line from the
   modeller's geometry (W17 S1.gpkg, same labels).
2. CHAINS: runs of pipes from a fixed node to the next. A node is fixed if it is not a plain pass-through manhole
   (one pipe in, one out): a head, a junction, an outfall or a station, a manhole receiving pumped flow.
3. BREAKS: inside a chain, every vertex or pass-through manhole where the line turns more than BEND degrees is a
   break point and carries a manhole (a sharp bend is a manhole, not a bend; straight pipes between manholes).
4. SPACING (W23, engineer 2026-12-24: "in long runs, keep the distance max space, only the two or three last ... for all
   [pipes] including existing ones"): between breaks, full pieces at the Table 12 maximum (PAM-GUD-203 p30: DN200-315
   100 m, 350-900 120 m, 1000-1400 150 m, over 1400 200 m, at the smallest size any of the 12 designs gives the pipe),
   the last two or three sharing the rest in round 5 m lengths (py/spacing.py): 230 m -> 80 + 80 + 70, 430 m -> 100 +
   100 + 80 + 80 + 70. Surplus manholes are removed; the kept ones (those with a load row first) move to the nearest
   new position; every plot on the street goes to the nearest manhole of that street (results/loads/manhole_loads.csv
   rewritten, yearly totals unchanged). The five lift stations keep their SC1-2056 (R3) position (M21).
5. GROUND at every manhole from the 0.5 m terrain (rule 6, Data/Terrain/Sat_0p5m/IBRI_0p5_VRT2.vrt), median of 3 x 3
   cells; the modeller's ground differs from it by -0.75 to +1.3 m (5-95 %), so it is replaced throughout (M15).
Writes results/final_0.75pc_SC1-SC4/inputs_w22/: conduits_network.csv, conduits_start_sizes.csv, manholes_network.csv,
catalogue.csv (same formats; inverts carry only the direction), pipes.gpkg (straight lines, by label), layout.json.
Usage: python layout_fix.py"""
import os, math, json, glob, shutil
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from shapely.geometry import LineString, Point
from scipy.optimize import linear_sum_assignment
from spacing import Line, place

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
_dm = os.path.join(OUT, "size_min_per_old_pipe.csv")   # W23: written by py/size_min.py from this folder's 12 designs
if os.path.exists(_dm): _w = pd.read_csv(_dm).set_index("label").dmin; dmin = np.minimum(dmin, _w.reindex(dmin.index).fillna(9999)) if "--issued" in os.sys.argv else _w.reindex(dmin.index).fillna(dmin)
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
# W23: the lift stations at their SC1-2056 R3 position; plots and the manholes that carry a load row
REF = pd.read_csv(os.path.join(os.path.dirname(OUT), "inputs_w22_R3_reference", "manholes_network.csv")).set_index("label")
PINS = {"O3-P1446_m4": "O3-P1446", "O9-M166": None, "O9-M72": None, "O9-M763": None, "O9-M89": None}   # new manhole: its old pipe
PINS = {l_: (REF.at[l_, "x"], REF.at[l_, "y"], REF.at[l_, "ground"], par) for l_, par in PINS.items()}
LOADS = os.path.join(W22, "results", "loads")
PL = pd.read_csv(os.path.join(LOADS, "w22_plot_manhole_check.csv")); QC = [c_ for c_ in PL.columns if c_.startswith("Q_")]
HAS = set(pd.read_csv(os.path.join(os.path.dirname(W22), "W22 SewerGEMS model corrections", "results", "loads", "manhole_loads.csv"), usecols=["manhole_id"]).manhole_id)
plots_of = {k_: g_ for k_, g_ in PL.groupby("MH_W18")}; plot_to = {}; dropped = []; chainage = []; pinned = {}; far_plots = []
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
        ends_up, ends_dn = chain[0].up, chain[-1].dn; lab0 = chain[0].label
        kp = [0.0]; ln0 = Line(pts)               # the modeller's ground at the old positions, along the street
        kp += [ln0.cum[i] for i in sorted(mh_at)] + [ln0.cum[-1]]
        kg = [M.at[ends_up, "ground"]] + [M.at[mh_at[i], "ground"] for i in sorted(mh_at)] + \
             [M.at[ends_dn, "ground"] if ends_dn in M.index else np.nan]
        old_s = [(c.label, a_, b_, c.dmin, c.size_label) for c, a_, b_ in zip(chain, kp[:-1], kp[1:])]   # old pipes by chainage
        if np.isnan(kg[-1]): kp, kg = kp[:-1], kg[:-1]
        gz = lambda s_: float(np.interp(s_, kp, kg))
        old_pos = {mh_at[i]: float(ln0.cum[i]) for i in mh_at}
        at_old = {i: mh_at[i] for i in mh_at}
        # a pinned lift station: a vertex of its own at the R3 position, always a break
        pin_s = {}
        for l_, (px, py, pg, par) in PINS.items():
            hit = [n_ for n_ in old_pos if M.at[n_, "label"] == l_] if par is None else ([None] if any(c.label == par for c in chain) else [])
            if not hit: continue
            sp = LineString(pts).project(Point(px, py)); off = LineString(pts).distance(Point(px, py))
            assert off < 6.0, (l_, off)           # R3 laid the pipes straight between manholes: up to a few metres off the line
            pin_s[round(sp, 4)] = (l_, hit[0], pg)
        if pin_s:
            cum0 = list(ln0.cum); P2, A2 = [], {}
            marks = sorted([(c_, 0, i) for i, c_ in enumerate(cum0)] + [(c_, 1, None) for c_ in pin_s])
            pinv = {}
            for c_, kind, i in marks:
                if kind == 0:
                    P2.append(pts[i])
                    if i in mh_at and mh_at[i] not in [v[1] for v in pin_s.values()]: A2[len(P2) - 1] = mh_at[i]
                else: P2.append(ln0.at(c_)); pinv[len(P2) - 1] = pin_s[c_]
            pts, at_old = P2, A2
        else: pinv = {}
        ln = Line(pts); cum = ln.cum
        def s_of(s_):                             # Table 12 maximum at the smallest size of the old pipe the piece starts in
            for l_, a_, b_, d_, z_ in old_s:
                if a_ - 0.01 <= s_ < b_ - 0.01: return smax(d_)
            return smax(old_s[-1][3])
        # breaks: start, end, the pinned stations, every vertex turning more than BEND
        cand = sorted([i for i in range(1, len(pts) - 1) if turn(pts[i - 1], pts[i], pts[i + 1]) > BEND and i not in pinv],
                      key=lambda i: (i not in at_old, -turn(pts[i - 1], pts[i], pts[i + 1])))
        brk = [0, len(pts) - 1] + list(pinv)      # a bend closer than MINGAP to a manhole or a stronger bend is absorbed
        for i in cand:
            if all(abs(cum[i] - cum[j]) >= MINGAP for j in brk): brk.append(i)
        brk.sort()
        # positions along the street: [chainage, node id or None, kind]
        P = [[0.0, ends_up, "end"]]
        for a, b in zip(brk[:-1], brk[1:]):
            stats["stretches"] += 1
            P += [[s_, None, "space"] for s_ in place(ln, cum[a], cum[b], s_of)]
            if b == len(pts) - 1: P.append([float(cum[b]), ends_dn, "end"])
            elif b in pinv: P.append([float(cum[b]), pinv[b][1], "pin"])
            else: P.append([float(cum[b]), at_old.get(b), "bend"])
        # the street's own manholes take the open positions, those with a load row first, nearest first; the rest go
        used_ = {q[1] for q in P if q[1] is not None}
        free = [n_ for n_ in old_pos if n_ not in used_]; openp = [q for q in P if q[1] is None]
        if free and openp:
            cost = np.array([[abs(q[0] - old_pos[n_]) + (0.0 if n_ in HAS else 1e5) for n_ in free] for q in openp])
            for i_, j_ in zip(*linear_sum_assignment(cost)): openp[i_][1] = free[j_]
        for q in P[1:-1]:
            xy_ = ln.at(q[0]); g_ = gz(q[0])
            if q[2] == "pin":
                l_ = next(v for v in pinv.values() if abs(ln.at(q[0])[0] - ln.at(LineString(pts).project(Point(*PINS[v[0]][:2])))[0]) < 0.5)
                g_ = l_[2]
            if q[1] is None:
                name = l_[0] if q[2] == "pin" else f"{lab0}_{'b' if q[2] == 'bend' else 'm'}{int(round(q[0]))}"
                new_m.append({"id": nid, "label": name, "x": xy_[0], "y": xy_[1]}); q[1] = nid; nid += 1; added += 1
            else: moved[q[1]] = xy_
            if q[2] == "pin": pinned[l_[0]] = q[1]
            if q[2] == "bend": stats["bend_manholes"] += 1
            GZ[q[1]] = g_
        keep_ = {q[1] for q in P}; dropped += [n_ for n_ in old_pos if n_ not in keep_]
        # plots of the street's inner manholes: the nearest manhole of the street that carries a load row
        rows_ = [plots_of[n_] for n_ in old_pos if n_ in plots_of]
        if rows_:
            pp = pd.concat(rows_); tgt = [(q[1], ln.at(q[0])) for q in P if q[1] in HAS]
            if not tgt: far_plots += list(pp.FID); rows_ = None   # settled after the loop: nearest manhole with a load row
            if rows_: tx = np.array([t[1] for t in tgt]); dd = np.hypot(pp.x.values[:, None] - tx[:, 0], pp.y.values[:, None] - tx[:, 1])
            if rows_: plot_to.update({f_: tgt[j_][0] for f_, j_ in zip(pp.FID, dd.argmin(axis=1))})
        ls_ = LineString(pts)
        for q0, q1 in zip(P[:-1], P[1:]):
            src = next((o_ for o_ in old_s if o_[1] - 0.01 <= q0[0] < o_[2] - 0.01), old_s[-1])
            new_c.append({"parent": src[0], "start": q0[1], "stop": q1[1], "size": src[4]})
            A_, B_ = ln.at(q0[0]), ln.at(q1[0]); seg = LineString([A_, B_])
            dev = max([seg.distance(Point(pts[i])) for i in range(len(pts)) if q0[0] < cum[i] < q1[0]] or [0.0])
            chainage.append((stats["chains"], q0[1], q1[1], q0[0], q1[0], round(dev, 2), smax(src[3])))
        for o_ in old_s: chainage.append((stats["chains"], o_[0], None, o_[1], o_[2], None, None))

# assemble
for m in new_m: M.loc[m["id"]] = {"label": m["label"], "active": True, "x": m["x"], "y": m["y"], "ground": np.nan,
                                    "rim": np.nan, "invert": np.nan, "diameter_m": M.diameter_m.iloc[0]}
for k, p in moved.items(): M.at[k, "x"], M.at[k, "y"] = p
M = M.drop(index=dropped)                     # W23: the surplus manholes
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
# W23: the loads on the new manholes, yearly totals unchanged
H_ = M[M.index.isin(HAS)]                    # 4 short streets keep no manhole with a load row (SewerGEMS takes no new ones)
for r_ in PL[PL.FID.isin(far_plots)].itertuples(): plot_to[r_.FID] = int(np.hypot(H_.x - r_.x, H_.y - r_.y).idxmin())
stats["plots_to_next_street"] = [len(far_plots), round(float(PL[PL.FID.isin(far_plots)].Q_2056.sum()), 2)]
PL["MH_W23"] = PL.FID.map(plot_to).fillna(PL.MH_W18).astype(int)
assert set(PL.MH_W23[PL[QC].sum(axis=1) > 0]) <= set(M.index) & HAS, "a plot on a removed manhole or one without a load row"
ML = PL.groupby("MH_W23")[QC].sum(); ML = ML.reindex(sorted((HAS & set(M.index)) | set(ML.index))).fillna(0.0)
old_ = pd.read_csv(os.path.join(os.path.dirname(W22), "W22 SewerGEMS model corrections", "results", "loads", "manhole_loads.csv"), index_col=0)
assert (ML.sum() - old_[QC].sum()).abs().max() < 0.05, "yearly totals changed"
ML.to_csv(os.path.join(LOADS, "manhole_loads.csv"), index_label="manhole_id", float_format="%.6f")
xy2 = M[["x", "y"]].reindex(PL.MH_W23).values; PL["DIST_W23"] = np.hypot(PL.x - xy2[:, 0], PL.y - xy2[:, 1]).round(1)
PL.to_csv(os.path.join(LOADS, "plot_manhole_w23.csv"), index=False)
CH = pd.DataFrame(chainage, columns=["chain", "a", "b", "s0", "s1", "dev_m", "smax"]); CH.to_csv(os.path.join(OUT, "chainage.csv"), index=False)
stats.update(manholes_removed=len(dropped), pinned=pinned, off_street_over_5m=int((CH.dev_m > 5).sum()), off_street_max_m=float(CH.dev_m.max()),
             plot_distance_m_p50_p90_p99=np.percentile(PL.DIST_W23[PL.Q_2056 > 0], [50, 90, 99]).round(0).tolist(),
             totals={c_: round(float(ML[c_].sum()), 2) for c_ in ("Q_2031", "Q_2051", "Q_2056", "Q_2061")})
res = {"reconnected": RECON, "pipes_before": len(C), "pipes_after": len(CC), "manholes_added": added, "manholes_moved": len(moved),
       "km_before": round(L0, 2), "km_after": round(L1, 2), "pipes_over_spacing_after_by_start_size": int(over),
       "longest_m": round(CC.length_m.max(), 1), "shortest_m": round(CC.length_m.min(), 1), **stats,
       "ground_change_m_p5_p50_p95": np.percentile((gnew - pd.read_csv(os.path.join(INP, "manholes_network.csv")).set_index("id").ground)
                                                   .dropna(), [5, 50, 95]).round(2).tolist()}
json.dump(res, open(os.path.join(OUT, "layout.json"), "w"), indent=1, default=int)
print(json.dumps(res, indent=1, default=int))
