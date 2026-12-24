"""W22 audit (register docs/MODEL_FIXES.md, M1-M7): measure every handover issue on a model export in the bridge format
(sewerapp.io.sewergems_db.export of a .stsw.sqlite, or the engine's own tables written the same way).
  M1 manhole invert vs the lowest invert of its pipes     M2 upstream end deeper than the cover needs (falling ground)
  M3 drops at manholes (> 0.6 m backdrop, > 2 m vortex)   M4 pipe longer than G203 Table 12 spacing (p30)
  M5 bends inside a conduit (vertex deflection)           M6 size smaller downstream      cover below the minimum
Usage: python audit_model.py <export dir> <scenario file tag, e.g. s021> <out.json>"""
import sys, os, json, math
import numpy as np, pandas as pd

COVER = 1.3                      # m over the soffit, the design's minimum (W18 engine, split_deep_subnetworks.py)
TOL = 0.01


def spacing(dn):                 # PAM-GUD-203 Table 12 (p30)
    return 100 if dn <= 315 else 120 if dn <= 900 else 150 if dn <= 1400 else 200


def audit(d, tag):
    C = pd.read_csv(os.path.join(d, f"conduits_{tag}.csv")); M = pd.read_csv(os.path.join(d, f"manholes_{tag}.csv"))
    C = C[C.active.astype(str) == "True"].copy(); M = M[M.active.astype(str) == "True"].copy()
    rev = C.start_inv < C.stop_inv                     # 8,712 of SC1-2056's conduits are stored downstream-first
    C.loc[rev, ["start", "stop", "start_inv", "stop_inv"]] = C.loc[rev, ["stop", "start", "stop_inv", "start_inv"]].values
    C["dn"] = C.size_label.str.extract(r"(\d+)").astype(float)[0]; C["D"] = C.diameter_mm / 1000
    G = pd.read_csv(os.path.join(d, "geometry.tsv"), sep="\t").set_index("id").wkt
    gr = M.set_index("id").ground.to_dict(); mi = M.set_index("id").invert.to_dict(); lab = M.set_index("id").label.to_dict()
    kind = M.set_index("id").kind.to_dict()
    r = {"pipes": len(C), "km": round(C.length_m.sum() / 1000, 1), "manholes": int((M.kind == "manhole").sum())}
    # ends: (node, invert, D, role)
    ends = pd.concat([pd.DataFrame({"node": C.start, "inv": C.start_inv, "D": C.D, "role": "out", "pipe": C.label, "dn": C.dn}),
                      pd.DataFrame({"node": C.stop, "inv": C.stop_inv, "D": C.D, "role": "in", "pipe": C.label, "dn": C.dn})])
    ends = ends[ends.node.isin(mi.keys()) & ends.node.map(kind).eq("manhole")]
    low = ends.groupby("node").inv.min()
    dif = (pd.Series(mi).reindex(low.index) - low)
    r["M1_manhole_below_lowest_pipe"] = int((dif < -TOL).sum()); r["M1_manhole_above_lowest_pipe"] = int((dif > TOL).sum())
    r["M1_worst_m"] = round(float(dif.abs().max()), 3)
    # cover at both ends
    for e, inv, n in (("up", C.start_inv, C.start), ("dn", C.stop_inv, C.stop)):
        C["cov_" + e] = n.map(gr) - (inv + C.D)
    low_cov = C[(C.cov_up < COVER - 0.05) | (C.cov_dn < COVER - 0.05)]
    r["cover_below_min_pipes"] = len(low_cov)
    # M2: excess depth at the upstream end over the shallowest the cover allows, where no arriving pipe forces it
    arr = ends[ends.role == "in"].groupby("node").inv.min()
    need = C.start.map(gr) - COVER - C.D
    forced = C.start.map(arr)
    free_up = need - C.start_inv                                   # how much higher the upstream end could sit
    excess = np.where(forced.isna(), free_up, np.minimum(free_up, forced - C.start_inv))
    C["excess_up"] = excess
    fall = (C.start.map(gr) - C.stop.map(gr)) / C.length_m
    C["s"] = (C.start_inv - C.stop_inv) / C.length_m
    m2 = C[(C.excess_up > 0.10) & (fall > C.s)]
    r["M2_pipes_deeper_than_needed"] = len(m2); r["M2_km"] = round(m2.length_m.sum() / 1000, 1)
    r["M2_excess_mean_m"] = round(float(m2.excess_up.mean()), 2) if len(m2) else 0
    # M3 drops: every arriving invert above the lowest leaving invert
    out_low = ends[ends.role == "out"].groupby("node").inv.min()
    out_crown = ends[ends.role == "out"].assign(c=lambda x: x.inv + x.D).groupby("node").c.min()
    inn = ends[ends.role == "in"].copy(); inn["drop"] = inn.inv - inn.node.map(out_low)
    inn["drop_crown"] = (inn.inv + inn.D) - inn.node.map(out_crown)   # above the crown-matched level
    for a, b, k in ((0.6, 2.0, "M3c_backdrop_0.6_2m_above_crown"), (2.0, 99, "M3c_vortex_over_2m_above_crown")):
        r[k] = int(((inn.drop_crown > a) & (inn.drop_crown <= b)).sum())
    for a, b, k in ((0.6, 2.0, "M3_backdrop_0.6_2m"), (2.0, 99, "M3_vortex_over_2m")):
        sel = inn[(inn["drop"] > a) & (inn["drop"] <= b)]; r[k] = len(sel)
    r["M3_drop_max_m"] = round(float(inn["drop"].max()), 2)
    # M4 spacing
    C["smax"] = C.dn.map(spacing); m4 = C[C.length_m > C.smax + 0.5]
    r["M4_pipes_over_spacing"] = len(m4); r["M4_max_over_m"] = round(float((m4.length_m - m4.smax).max()), 1) if len(m4) else 0
    # M5 bends within a conduit
    def defl(w):
        xy = [tuple(map(float, p.split())) for p in w[w.index("(") + 1:w.rindex(")")].split(",")]
        xy = [p for i, p in enumerate(xy) if i == 0 or math.hypot(p[0] - xy[i - 1][0], p[1] - xy[i - 1][1]) > 0.5]
        if len(xy) > 2 and max(math.hypot(xy[i][0]-xy[i-1][0], xy[i][1]-xy[i-1][1]) for i in range(1, len(xy))) < 1: return 0.0
        a = 0.0
        for i in range(1, len(xy) - 1):
            u = (xy[i][0] - xy[i - 1][0], xy[i][1] - xy[i - 1][1]); v = (xy[i + 1][0] - xy[i][0], xy[i + 1][1] - xy[i][1])
            nu, nv = math.hypot(*u), math.hypot(*v)
            if nu < 1e-6 or nv < 1e-6: continue
            a = max(a, math.degrees(math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / nu / nv)))))
        return a
    C["bend"] = C.id.map(lambda i: defl(G[i]) if i in G.index else 0.0)
    for t in (10, 30, 45):
        r[f"M5_conduits_bend_over_{t}deg"] = int((C.bend > t).sum())
    # M6 size smaller downstream
    big_in = ends[ends.role == "in"].groupby("node").dn.max()
    m6 = C[C.start.map(big_in) > C.dn]
    r["M6_size_decreases"] = len(m6)
    r["reversed_conduits_reoriented"] = int(rev.sum())
    r["deepest_manhole_m"] = round(float((M.ground - M.invert)[M.kind == "manhole"].max()), 2)
    lists = {"M1": dif[dif.abs() > TOL].rename(index=lab).round(3).head(30).to_dict(),
             "M3_vortex": inn[inn["drop"] > 2].assign(mh=lambda x: x.node.map(lab)).nlargest(30, "drop")[["mh", "pipe", "drop"]].round(2).values.tolist(),
             "M6": m6.label.head(30).tolist()}
    return r, lists, C


if __name__ == "__main__":
    r, lists, _ = audit(sys.argv[1], sys.argv[2])
    json.dump({"summary": r, "examples": lists}, open(sys.argv[3], "w"), indent=1, default=str)
    for k, v in r.items(): print(f"{k:34s} {v}")
