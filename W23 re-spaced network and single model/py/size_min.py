"""W23: Table 12 against the designed sizes. The layout is shared by the 12 cases and its maximum spacing comes from the
smallest size a pipe has in any of them; after the 12 designs this lists the pipes over the limit and writes the
smallest size per old pipe (by chainage) for the next run of layout_fix.py. Usage: python size_min.py [--write]"""
import os, sys, glob
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(os.path.dirname(HERE), "results", "final_0.75pc_SC1-SC4"); I = os.path.join(R, "inputs_w22")
smax = lambda dn: 100.0 if dn <= 315 else 120.0 if dn <= 900 else 150.0 if dn <= 1400 else 200.0
c = pd.read_csv(os.path.join(I, "conduits_network.csv")).set_index("label"); m = None
fs = [f for f in glob.glob(os.path.join(R, "SC?-20??", "exports", "conduits_SC*a.csv"))]; assert len(fs) == 12, len(fs)
for f in fs:
    s = pd.read_csv(f, usecols=["label", "size_label"]).set_index("label").size_label.str.extract(r"(\d+)")[0].astype(int); assert set(s.index) == set(c.index)
    m = s if m is None else np.minimum(m, s.reindex(m.index))
c["dmin"] = m; over = c[c.length_m > c.dmin.map(smax) + 0.06]
short = c[(c.length_m.round(1).isin([100.0, 120.0])) & (c.dmin.map(smax) > c.length_m + 1)]
print(f"over Table 12: {len(over)} pipes, {over.length_m.sum()/1000:.2f} km; full pieces that could now be longer: {len(short)}")
if len(over): print(over[["length_m", "dmin"]].head(8).round(1).to_string())
if "--write" in sys.argv:
    ch = pd.read_csv(os.path.join(I, "chainage.csv")); n = ch[ch.b.notna()].copy(); o = ch[ch.b.isna()]
    key = {(a, b): d for a, b, d in zip(c.start, c.stop, c.dmin)}; n["d"] = [key[(int(a), int(b))] for a, b in zip(n.a, n.b)]
    g = {k: v[["s0", "s1", "d"]].values for k, v in n.groupby("chain")}; out = []
    for r in o.itertuples():
        v = g[r.chain]; k = (v[:, 0] < r.s1 - 0.5) & (v[:, 1] > r.s0 + 0.5); out.append((r.a, int(v[k, 2].min()) if k.any() else int(v[:, 2].min())))
    pd.DataFrame(out, columns=["label", "dmin"]).to_csv(os.path.join(I, "size_min_per_old_pipe.csv"), index=False)
