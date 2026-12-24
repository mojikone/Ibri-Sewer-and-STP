"""W23: blocking gate before the single SewerGEMS file. One file shares its elements, names, connections and on/off state
among all scenarios, so these must be the same in the 12 cases; the 2031 added flows must be the same in a scenario's
three design years (they share one loading alternative). Usage: python gate_single_file.py   (exit 1 on any failure)"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(os.path.dirname(HERE), "results", "final_0.75pc_SC1-SC4")
CASES = [f"SC{s}-{y}" for s in (1, 2, 3, 4) for y in (2051, 2056, 2061)]
rd = lambda c, f: pd.read_csv(os.path.join(R, c, "sewergems", "inputs", f)); bad = 0
def same(what, f, key, cols):
    global bad
    ref = rd(CASES[0], f).set_index(key)[cols].sort_index()
    for c in CASES[1:]:
        x = rd(c, f).set_index(key)[cols].sort_index()
        d = -1 if not x.index.equals(ref.index) else int((x.fillna("") != ref.fillna("")).any(axis=1).sum())
        if d: bad += 1; print(f"  FAIL {what}: {c} differs from {CASES[0]} in {'the elements' if d < 0 else str(d) + ' rows'}")
    print(f"{what}: {len(ref)} checked")
same("pipe names and on/off", "conduits.csv", "id", ["active", "label"])
same("manhole names", "manholes.csv", "id", ["label"])
same("outfall names and on/off", "outfalls.csv", "id", ["active", "label"])
same("lift stations", "lifts.csv", "station_id", ["name", "x", "y", "ground", "cut_id"])
same("gravity joins", "joins.csv", "outfall_id", ["mh_label", "x", "y", "ground", "pipe_label", "receiver_id", "length"])
same("layout, pipes", "w22_conduits.csv", "id", ["new", "template", "start", "stop", "length"])
same("layout, manholes", "w22_manholes.csv", "id", ["new", "template", "x", "y", "ground"])
for f in ("conduits.csv", "manholes.csv"):
    l = rd(CASES[0], f).label
    if l.duplicated().any() or l.isna().any(): bad += 1; print("  FAIL repeated or empty names in", f, l[l.duplicated()].head().tolist())
for s in (1, 2, 3, 4):
    k = [rd(f"SC{s}-{y}", "transfers.csv").query("year==2031").groupby(["source", "receiver_id"]).flow_m3d.sum() for y in (2051, 2056, 2061)]
    d = max((k[0] - x).abs().max() if x.index.equals(k[0].index) else 9e9 for x in k[1:])
    if d > 0.05: bad += 1; print(f"  FAIL SC{s}: 2031 added flows differ between design years by {d}")
    print(f"SC{s}: {len(k[0])} added flows, 2031 the same in the three design years (largest difference {d:.4f} m3/d)")
print("GATE", "FAILED" if bad else "PASSED"); sys.exit(bool(bad))
