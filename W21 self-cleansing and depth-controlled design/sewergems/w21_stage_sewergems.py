"""Prepare the SC1 2056 1 Pa native-model pilot from the checked regrade."""
from pathlib import Path
import json
import sys

import pandas as pd


work, output = (Path(p).resolve() for p in sys.argv[1:])
case = "SC1-2056"
pilot = work / "results/network_cases" / f"{case}_F_1Pa"
reference = work.parent / "W20 uniform loads and cleansing slopes/results/W18_reference_SC1-2056"
export = reference / "exports"
pipes = pd.read_csv(pilot / "pipes.csv").set_index("label")
nodes = pd.read_csv(pilot / "nodes.csv").set_index("id")
old_nodes = pd.read_csv(export / f"manholes_{case}a.csv").set_index("id")
base_pipes = pd.read_csv(export / f"conduits_{case}a.csv").query("active == True")
loads = pd.read_csv(work / "results/network_cases" / f"{case}_unit_loads.csv")
stations = pd.read_csv(reference / "named/stations.csv")
manifest = json.loads((pilot/"summary.json").read_text())
assert manifest["converged"]
assert manifest["ordinary_over_12"] == manifest["fixed_over_165"] == 0

output.mkdir(parents=True, exist_ok=True)
base_labels = set(base_pipes.label)
terminal_ids = set(base_pipes.start) | set(base_pipes.stop)
terminal_ids.difference_update(pipes.loc[pipes.index.isin(base_labels),"up"])
plant_ids = set(nodes[nodes.label.isin(stations.loc[stations.kind.eq("plant inlet"),"old"])].index)

conduits, transfers, lifts, joins = [], [], [], []
joined = {r.up for label,r in pipes.iterrows() if label not in base_labels and not r.is_pumped}
pumped_inlets = terminal_ids - joined - plant_ids
boundary_transfers = []
for line in base_pipes.itertuples():
    r = pipes.loc[line.label]
    assert {line.start, line.stop} == {r.up, r.dn}
    if r.is_pumped:
        u, d = nodes.at[r.up, "invert"], nodes.at[r.dn, "invert"]
    else:
        u, d = r.up_invert, r.dn_invert
    start, stop = (u,d) if line.start == r.up else (d,u)
    conduits.append([line.id,int(not r.is_pumped),f"{r.final_nominal} mm",start,stop,line.label])

for label,r in pipes.iterrows():
    if r.is_pumped:
        if r.dn in pumped_inlets:
            assert bool(pipes.loc[pipes.up.eq(r.dn), "is_pumped"].iloc[0])
            boundary_transfers.append(label)
        elif r.dn not in plant_ids:
            for year,flow in ((2031,r.q2031_ls),(2056,r.q_design_ls)):
                transfers.append([year,label,r.dn,nodes.at[r.dn,"label"],flow*86.4])
        if r.up not in terminal_ids:
            assert r.role != "fixed_main"
            link_diams = pipes.loc[(pipes.dn==r.up)&~pipes.is_pumped,"final_nominal"]
            dn = int(link_diams.max()) if len(link_diams) else 200
            lifts.append([r.up,f"W21-L{r.up}",old_nodes.at[r.up,"x"],old_nodes.at[r.up,"y"],
                          nodes.at[r.up,"ground"],nodes.at[r.up,"invert"],f"{dn} mm"])
    elif label not in base_labels:
        assert r.up in terminal_ids and r.dn not in terminal_ids,(label,r.up,r.dn)
        joins.append([r.up,f"{nodes.at[r.up,'label']}-J",old_nodes.at[r.up,"x"],old_nodes.at[r.up,"y"],
                      nodes.at[r.up,"ground"],nodes.at[r.up,"invert"],label.replace(" ", "_"),r.dn,
                      f"{r.final_nominal} mm",r.length_m,r.up_invert,r.dn_invert])

assert joined == {r[0] for r in joins}
assert {r[2] for r in transfers}.intersection(terminal_ids) <= joined
assert not (set(terminal_ids)&set(loads.loc[(loads.Q_2031>0)|(loads.Q_2056>0),"manhole_id"]))
assert len(lifts) + int((pipes.is_pumped & pipes.up.isin(terminal_ids)
                       & pipes.role.ne("fixed_main")).sum()) == manifest["lift_count"]
pd.DataFrame(conduits,columns=["id","active","size","start_inv","stop_inv","label"]).to_csv(output/"conduits.csv",index=False,float_format="%.7f")
pd.DataFrame([[n,r.invert,r.label] for n,r in nodes.iterrows() if n not in terminal_ids],
             columns=["id","invert","label"]).to_csv(output/"manholes.csv",index=False,float_format="%.7f")
pd.DataFrame([[n,int(n not in joined),nodes.at[n,"invert"],nodes.at[n,"label"]] for n in sorted(terminal_ids)],
             columns=["id","active","invert","label"]).to_csv(output/"outfalls.csv",index=False,float_format="%.7f")
pd.DataFrame(lifts,columns=["station_id","name","x","y","ground","invert","stub_size"]).to_csv(output/"lifts.csv",index=False,float_format="%.7f")
pd.DataFrame(joins,columns=["outfall_id","mh_label","x","y","ground","invert","pipe_label","receiver_id",
                           "size","length","up_inv","dn_inv"]).to_csv(output/"joins.csv",index=False,float_format="%.7f")
pd.DataFrame(transfers,columns=["year","source","receiver_id","receiver_label","flow_m3d"]).to_csv(output/"transfers.csv",index=False,float_format="%.8f")
loads.to_csv(output/"unit_loads.csv",index=False,float_format="%.9f")
(output/"manifest.json").write_text(json.dumps({"case":case,"tractive_tension_pa":1,"minimum_flow_ls":1.5,
    "conduits":len(conduits),"added_gravity_joins":len(joins),"manhole_lift_stubs":len(lifts),
    "transfer_load_rows":len(transfers),"pump_to_pump_inflows_carried_in_downstream_transfer":boundary_transfers,
    "source_model":"IBRI_W18_R4.stsw"},indent=2),encoding="utf-8")
print((output/"manifest.json").read_text())
