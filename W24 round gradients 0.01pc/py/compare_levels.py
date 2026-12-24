"""W24: what the 0.01 % gradient steps change against W23 (R2), case by case, from the two designs' split/links tables: sizes, gradients off
the grid, depths, deep manholes, flows. Usage: python compare_levels.py -> results/final_0.75pc_SC1-SC4/LEVELS_VS_R2.md"""
import os, glob
import numpy as np, pandas as pd
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = os.path.join(os.path.dirname(W), "W23 re-spaced network and single model"); P = os.path.join("results", "final_0.75pc_SC1-SC4"); rows = []
for s in (1, 2, 3, 4):
    for y in (2051, 2056, 2061):
        c = f"SC{s}-{y}"; g = lambda r, n: pd.read_csv(os.path.join(r, P, c, n))
        a, b = (g(r, f"split/pipes_{c}.csv").set_index("label") for r in (A, W)); ma, mb = (g(r, f"split/nodes_{c}.csv").dropna(subset=["depth_after"]).drop_duplicates("label").set_index("label").depth_after for r in (A, W))
        fa, fb = (g(r, f"exports/conduits_{c}a.csv").set_index("label") for r in (A, W)); assert a.index.sort_values().equals(b.index.sort_values()); b = b.reindex(a.index); mb = mb.reindex(ma.index); dz = mb - ma
        q = b.s_new_pc; off = ~(((q * 100).round(1) % 1 == 0) | ((q == 0.075) & (b.dn_mm >= 900))); L = b.length_m
        rows.append({"case": c, "pipes": len(b), "sizes changed": int((a.dn_mm != b.dn_mm).sum()), "flow changed": int(((fa.flow_m3d - fb.flow_m3d.reindex(fa.index)).abs() > 1e-6).sum()), "gradients off the step": int(off.sum()),
                     "different gradients R2": a.s_new_pc.nunique(), "now": q.nunique(), "least step up %": round((q - a.s_new_pc).min(), 4), "manholes deeper, median m": round(dz.median(), 3), "largest m": round(dz.max(), 2), "shallower, largest m": round(dz.min(), 2),
                     "over 12 m R2": int((ma > 12).sum()), "over 12 m now": int((mb > 12).sum()), "deepest R2": round(ma.max(), 2), "deepest now": round(mb.max(), 2),
                     "km >DN200 under 0.75 R2": round(a.length_m[(a.dn_mm > 200) & (a.v2031_ms < .7455)].sum() / 1000, 1), "under 0.75 now": round(L[(b.dn_mm > 200) & (b.v2031_ms < .7455)].sum() / 1000, 1), "v max now": b.v2056_ms.max()})
t = pd.DataFrame(rows); print(t.set_index("case").T.to_string())
open(os.path.join(W, P, "LEVELS_VS_R2.md"), "w", encoding="utf-8").write("# Gradients in 0.01 % steps: the designs against R2\n\n| " + " | ".join(t.columns) + " |\n|" + "---|" * len(t.columns) + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in t.values) + "\n\nDepths here are the design's own, at every node, outfalls and lift ends included; quote SewerGEMS's manhole depths instead (register M30).\n")
