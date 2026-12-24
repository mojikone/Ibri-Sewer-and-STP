"""W22: write one case's engine result (split/pipes_<case>.csv, nodes) in the bridge export format, so
py/audit_model.py measures it exactly as it measured the delivered SewerGEMS model. Usage: python w22_to_bridge.py SC1-2056"""
import os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W22 = os.path.dirname(HERE)
R = os.path.join(W22, "results", "final_0.75pc_SC1-SC4"); c = sys.argv[1]; out = os.path.join(R, c, "bridge_format"); os.makedirs(out, exist_ok=True)
P = pd.read_csv(os.path.join(R, c, "split", f"pipes_{c}.csv")); N = pd.read_csv(os.path.join(R, c, "split", f"nodes_{c}.csv"))
M = pd.read_csv(os.path.join(R, "inputs_w22", "manholes_network.csv")).set_index("id")
P = P[P.kind == "pipe"].reset_index(drop=True)
P["id"] = range(1, len(P) + 1)
C = pd.DataFrame({"id": P.id, "label": P.label, "start": P.up_id, "stop": P.dn_id, "active": True, "length_m": P.length_m,
                  "diameter_mm": P.d_mm, "size_label": P.dn_mm.astype(int).astype(str) + " mm", "start_inv": P.up_inv, "stop_inv": P.dn_inv})
C.to_csv(os.path.join(out, "conduits_w22.csv"), index=False)
inv = pd.concat([P[["up_id", "up_inv"]].set_axis(["n", "i"], axis=1), P[["dn_id", "dn_inv"]].set_axis(["n", "i"], axis=1)]).groupby("n").i.min()
nodes = sorted(set(P.up_id) | set(P.dn_id)); g = N.set_index("id").ground
H = pd.DataFrame({"id": nodes}); H["label"] = H.id.map(N.set_index("id").label); H["active"] = True
H["x"] = H.id.map(M.x); H["y"] = H.id.map(M.y); H["ground"] = H.id.map(g); H["rim"] = H.ground; H["invert"] = H.id.map(inv)
H["diameter_m"] = 1.0; H["kind"] = ["manhole" if n in set(P.up_id) else "outfall" for n in H.id]
H.to_csv(os.path.join(out, "manholes_w22.csv"), index=False)
import geopandas as gpd
G = gpd.read_file(os.path.join(R, "inputs_w22", "pipes.gpkg")).set_index("label").geometry
pd.DataFrame({"id": P.id, "label": P.label, "wkt": [G[l].wkt if l in G.index else "" for l in P.label]}) \
    .to_csv(os.path.join(out, "geometry.tsv"), sep="\t", index=False)
print("written", out)
