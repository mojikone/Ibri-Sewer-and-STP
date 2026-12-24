"""W22: the layout part of the SewerGEMS inputs, next to final_sg_inputs.py's (run that first). File ids are the engine's
(inputs_w22); lib/W22Build.cs creates what is new and returns the model ids, then the other inputs are remapped.
  w22_manholes.csv  id, new, template, x, y, ground - every manhole; a new one copies the inputs of the manhole it was
                    split from, or of the first manhole of the pipe it is named after
  w22_conduits.csv  id, new, template, start, stop, length, size - every pipe, start = upstream; new = 0 re-uses model
                    conduit <template> (itself, or the split parent for its first piece when no piece kept its id)
Usage: python w22_sg_inputs.py SC1-2056  -> D:\\VBOX\\bridge\\in\\final\\<case>\\ and <case>/sewergems/inputs"""
import os, sys, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W22 = os.path.dirname(HERE)
CASE = sys.argv[1]; R = os.path.join(W22, "results", "final_0.75pc_SC1-SC4")
OUT = rf"D:\VBOX\bridge\in\w24\{CASE}"   # W23: its own input folder
C0 = pd.read_csv(os.path.join(R, "inputs", "conduits_network.csv")); M0 = pd.read_csv(os.path.join(R, "inputs", "manholes_network.csv"))
C1 = pd.read_csv(os.path.join(R, "inputs_w22", "conduits_network.csv")); M1 = pd.read_csv(os.path.join(R, "inputs_w22", "manholes_network.csv"))
import geopandas as gpd
par = gpd.read_file(os.path.join(R, "inputs_w22", "pipes.gpkg")).set_index("label").parent
size = pd.read_csv(os.path.join(OUT, "conduits.csv")).set_index("id")["size"]
old_c = set(C0.id); id_of_label = C0[C0.active].drop_duplicates("label").set_index("label").id; used = set(C1.id) & old_c
rows = []
for r in C1.itertuples():
    if r.id in old_c: rows.append((r.id, 0, r.id))
    else:
        pid = int(id_of_label[par[r.label]])
        if pid not in used: used.add(pid); rows.append((r.id, 0, pid))      # first piece re-uses the parent element
        else: rows.append((r.id, 1, pid))
W = pd.DataFrame(rows, columns=["id", "new", "template"]).assign(start=C1.start.values, stop=C1.stop.values,
                                                                     length=C1.length_m.round(3).values, size=size.reindex(C1.id).values)
assert W["size"].notna().all() and W.template.is_unique | (W.new == 1).any()
assert not W[W.new == 0].template.duplicated().any()
W.to_csv(os.path.join(OUT, "w22_conduits.csv"), index=False)
old_m = set(M0.id); mid = M0.set_index("label").id
pstart = C0.set_index("label").start      # a new manhole named after a pipe copies that pipe's first manhole
stem = M1.label.str.replace(r"_[mb]\d+$", "", regex=True)
M = pd.DataFrame(dict(id=M1.id, new=(~M1.id.isin(old_m)).astype(int), template=[n if n in old_m else int(mid[s]) if s in mid.index else int(pstart[s]) for n, s in zip(M1.id, stem)],
                      x=M1.x.round(4), y=M1.y.round(4), ground=M1.ground.round(4)))
M.to_csv(os.path.join(OUT, "w22_manholes.csv"), index=False)
dst = os.path.join(R, CASE, "sewergems", "inputs"); [shutil.copy(os.path.join(OUT, f), dst) for f in ("w22_conduits.csv", "w22_manholes.csv")]
print(dict(conduits=len(W), new_conduits=int(W.new.sum()), reused_parents=int(((W.new == 0) & (W.id != W.template)).sum()),
           old_left_over=len(set(C0[C0.active].id) - set(W[W.new == 0].template)), manholes=len(M), new_manholes=int(M.new.sum())))
