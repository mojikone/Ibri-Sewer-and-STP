"""W24: the 24 SewerGEMS runs of the single model against the engine, pipe by pipe, by name: flow at the design year and
at 2031, depth of flow against the limit, velocity, sizes and inverts as run. Reads D:\\VBOX\\bridge\\out\\w24\\runs_r3, writes
results/final_0.75pc_SC1-SC4/COMPARE_24_RUNS.md. Exit 1 if a run is missing, a pipe is missing or a flow is over 0.5 % off."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(os.path.dirname(HERE), "results", "final_0.75pc_SC1-SC4"); SG = os.environ.get("W24_RUNS", r"D:\VBOX\bridge\out\w24\runs_r3")
UNIT = float(os.environ.get("W24_FLOW_UNIT", 86.4))      # the run files give flow in the unit the model displays: L/s since R1's unit change (R1's own runs, made before it: 1)
rows, bad = [], 0
for s in (1, 2, 3, 4):
    for y in (2051, 2056, 2061):
        c = f"SC{s}-{y}"; K = pd.read_csv(os.path.join(R, c, "named", "links.csv")).set_index("old").new
        S = pd.read_csv(rf"D:\VBOX\bridge\in\w24\set_{c}_conduits.csv").set_index("label")
        J = pd.read_csv(os.path.join(R, c, "exports", f"joins_{c}.csv")); T = pd.read_csv(os.path.join(R, c, "exports", f"transfers_{c}.csv")); T["old"] = T.source + "->" + T.receiver_label
        cut = set(pd.read_csv(os.path.join(R, c, "split", f"cuts_{c}.csv"))["pipe"])
        for yy, f, tag in ((y, f"conduits_{c}a.csv", f"{c}_design"), (2031, f"conduits_{c}-at-2031.csv", f"{c}-2031_analysis")):
            p = os.path.join(SG, f"conduits_{tag}.csv")
            if not os.path.exists(p): print("missing", p); bad += 1; continue
            m = pd.read_csv(p); m["flow_m3d"] *= UNIT; m = m[m.active == True].set_index("label"); q = pd.read_csv(os.path.join(R, c, "exports", f)).set_index("label").flow_m3d
            q = q[~q.index.isin(cut)]; q = pd.concat([q, T[(T.year == yy) & T.source.isin(J.source)].set_index("old").flow_m3d]); q.index = q.index.map(K)
            miss = q.index.difference(m.index); j = m.join(q.rename("own"), how="inner"); dq = (j.flow_m3d - j.own) / j.own.where(j.own > 0) * 100
            z = S.reindex(m.index); lev = max((m.start_inv - z.start_inv).abs().max(), (m.stop_inv - z.stop_inv).abs().max()); sz = int((m.size_label != z["size"]).sum())
            lim = np.where(m.size_label.str.extract(r"(\d+)")[0].astype(int) <= 355, 0.65, 0.50); dD = m[["depth_in_m", "depth_out_m"]].max(axis=1) / (m.diameter_mm / 1000); pipe = ~m.index.str.endswith("-ST")
            rows.append(dict(run=tag.replace("_", " "), pipes=len(j), missing=len(miss), within_0_1pc=round((dq.abs() < 0.1).mean() * 100, 1), largest_pc=round(dq.abs().max(), 2), at=dq.abs().idxmax(),
                             no_flow=int(j.flow_m3d.isna().sum()), sizes_differ=sz, levels_differ_m=round(lev, 4), over_dD=int(((dD > lim + 0.005) & pipe).sum()), max_dD=round(dD[pipe].max(), 3), vmax=round(m.velocity_ms.max(), 2)))
            bad += int(len(miss) > 0 or dq.abs().max() > 0.5 or sz > 0 or lev > 0.001 or j.flow_m3d.isna().any())
t = pd.DataFrame(rows); print(t.to_string(index=False)); print("COMPARE", "FAILED" if bad else "PASSED", len(t), "runs")
open(os.path.join(R, "COMPARE_24_RUNS.md"), "w", encoding="utf-8").write("# The 24 SewerGEMS runs of the single model against the engine\n\n| " + " | ".join(t.columns) + " |\n|" + "---|" * len(t.columns) + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in t.values.tolist()) + "\n")
sys.exit(bool(bad))
