"""W23: what the single SewerGEMS file takes from the 12 cases (after gate_single_file.py). The layout and the stations
are built once from SC1-2056's inputs; then each case's sizes and levels are set by element name (the names are the
same in the 12). Writes to D:\\VBOX\\bridge\\in\\w23\\:
  superseded_manholes.csv   ids of the model's manholes the re-spacing removed
  joins_full.csv            the five gravity joins with the elements their inputs are copied from (file ids)
  set_<case>_conduits.csv   label,size,start_inv,stop_inv   (pipes, join sewers, lift stubs at 1 %)
  set_<case>_manholes.csv   label,invert                    (manholes and the five joined ones)
  set_<case>_outfalls.csv   label,invert                    (outfalls still in use and the lifts' outfalls)
  manhole_loads.csv         plot flows per manhole and year"""
import os, shutil, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE); R = os.path.join(W, "results", "final_0.75pc_SC1-SC4"); OUT = r"D:\VBOX\bridge\in\w23"
CASES = [f"SC{s}-{y}" for s in (1, 2, 3, 4) for y in (2051, 2056, 2061)]
M0 = pd.read_csv(os.path.join(R, "inputs", "manholes_network.csv")); M1 = pd.read_csv(os.path.join(R, "inputs_w22", "manholes_network.csv"))
C1 = pd.read_csv(os.path.join(R, "inputs_w22", "conduits_network.csv")); gone = sorted(set(M0.id) - set(M1.id))
pd.DataFrame({"id": gone}).to_csv(os.path.join(OUT, "superseded_manholes.csv"), index=False)
shutil.copy(os.path.join(W, "results", "loads", "manhole_loads.csv"), os.path.join(OUT, "manhole_loads.csv"))
b = os.path.join(R, "SC1-2056", "sewergems", "inputs"); j = pd.read_csv(os.path.join(b, "joins.csv"))
arr = C1.sort_values("length_m").drop_duplicates("stop").set_index("stop").id
j.assign(template_conduit=j.outfall_id.map(arr), template_manhole=j.receiver_id).to_csv(os.path.join(OUT, "joins_full.csv"), index=False)
open(os.path.join(OUT, "no_joins.csv"), "w").write(",".join(j.columns) + "\n")
n = set()
for c in CASES:
    d = os.path.join(R, c, "sewergems", "inputs"); C, M, O, L, J = (pd.read_csv(os.path.join(d, f + ".csv")) for f in ("conduits", "manholes", "outfalls", "lifts", "joins"))
    stub = pd.DataFrame(dict(label=L["name"] + "-ST", size=L.stub_size, start_inv=L.invert, stop_inv=(L.invert - 0.01).round(4)))
    A = pd.concat([C[["label", "size", "start_inv", "stop_inv"]], pd.DataFrame(dict(label=J.pipe_label, size=J["size"], start_inv=J.up_inv, stop_inv=J.dn_inv)), stub])
    B = pd.concat([M.loc[~M.id.isin(O.id), ["label", "invert"]], pd.DataFrame(dict(label=J.mh_label, invert=J.up_inv))]).drop_duplicates("label", keep="last")
    Z = pd.concat([O[O.active == 1][["label", "invert"]], pd.DataFrame(dict(label=L["name"] + "-OUT", invert=(L.invert - 0.01).round(4)))])
    for x, f in ((A, "conduits"), (B, "manholes"), (Z, "outfalls")):
        assert x.label.is_unique and x.notna().all().all(), (c, f, x[x.isna().any(axis=1)].head()); x.to_csv(os.path.join(OUT, f"set_{c}_{f}.csv"), index=False)
    n.add((len(A), len(B), len(Z)))
print("superseded manholes", len(gone), "| conduits, manholes, outfalls per case", n)
