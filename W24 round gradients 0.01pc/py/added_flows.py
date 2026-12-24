"""W23: the flows added at receiving manholes (pumped subnetworks and lift stations) for the single SewerGEMS file, one
row per (year, source, receiver) with a column per scenario, m3/d; blank = the scenario has no such connection. The
design years come from their own case, 2031 from SCx-2056 (the same in the three, py/gate_single_file.py).
Writes D:\\VBOX\\bridge\\in\\w24\\added_flows.csv"""
import os, pandas as pd
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "final_0.75pc_SC1-SC4"); P = []
for s in ("SC1", "SC2", "SC3", "SC4"):
    for y in (2031, 2051, 2056, 2061):
        t = pd.read_csv(os.path.join(R, f"{s}-{2056 if y == 2031 else y}", "sewergems", "inputs", "transfers.csv"))
        P.append(t[t.year == y].assign(scenario=s))
        m = pd.read_csv(os.path.join(R, f"{s}-{2056 if y == 2031 else y}", "sewergems", "inputs", "w22_manholes.csv")).set_index("id")
        assert (m.new[t.receiver_id] == 0).all(), "a receiver that is a new manhole: remap its id first"
A = pd.concat(P).pivot_table(index=["year", "source", "receiver_id"], columns="scenario", values="flow_m3d", aggfunc="sum").reset_index()
A = A.sort_values(["year", "receiver_id", "source"]); A.to_csv(r"D:\VBOX\bridge\in\w24\added_flows.csv", index=False, float_format="%.6f")
print(A.groupby("year")[["SC1", "SC2", "SC3", "SC4"]].agg(["count", "sum"]).round(1).to_string())
