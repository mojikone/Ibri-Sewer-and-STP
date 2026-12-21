"""W20 slope trials on SC1-2056 (DECISIONS D3-D6): runs split_deep_subnetworks.py over a grid of tractive tension,
minimum-discharge floor and maximum slope, all with the equal-share loads, the min-cover re-lay and a fresh station
search; collects every trial's metrics into results/trials/trials_SC1-2056.csv.
Usage: python slope_trials.py"""
import os, sys, json, subprocess, itertools
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W20 = os.path.dirname(HERE)
R = os.path.join(W20, "results"); EX = os.path.join(R, "W18_reference_SC1-2056", "exports"); TR = os.path.join(R, "trials")
TAG = "SC1-2056"
base = ["--w20loads", "--no-fixed"]
BATCH = sys.argv[1] if len(sys.argv) > 1 else "grid1"
if BATCH == "grid1":                 # 2026-12-14 first grid: the milder of velocity and tractive slope (inverted priority)
    runs = {"T01_w18rule_newloads": base, "T02_w18rule_newloads_mincover": base + ["--mincover"]}
    for tau, qf in itertools.product((1.0, 1.5, 2.0), (0.5, 1.0, 1.5, 2.0)):
        runs[f"R_tau{tau}_q{qf}_s4"] = base + ["--mincover", f"--rule={tau},{qf},0.04"]
    for qf, sm in itertools.product((1.0, 1.5), (0.015, 0.02, 0.03)):
        runs[f"R_tau1.5_q{qf}_s{sm*100:g}"] = base + ["--mincover", f"--rule=1.5,{qf},{sm}"]
elif BATCH.startswith("ladders"):        # ladders = 1.5 Pa; ladders1 = 1 Pa (engineer 2026-12-15)             # 2026-12-15: the engineer's ladders at 1.5 Pa, no floor (the top step is the floor)
    LAD = {"L4": "4,3,2.5,2,1.5,1,0.75", "L3": "3,2,1.5,1,0.75", "L2": "2,1.5,1,0.75", "L1.5": "1.5,1,0.75",
           "L1": "1,0.75", "L0.75": "0.75", "L0.5": "0.5"}
    TAUL = 1.0 if BATCH == "ladders1" else 1.5; P = "P1_" if TAUL == 1.0 else ""
    runs = {}
    for k, v in LAD.items():
        top = max(float(x) for x in v.split(",")) / 100
        runs[f"{P}M_{k}"] = base + ["--mincover", f"--rule={TAUL},0.001,{top},{top},1", f"--ladder={v}"]
    for k in ("L4", "L2", "L1"):     # extras: the same top, laid at 0.05 % steps instead of the ladder (rounding cost)
        top = max(float(x) for x in LAD[k].split(",")) / 100
        runs[f"{P}X_fine_{k}"] = base + ["--mincover", f"--rule={TAUL},0.001,{top},{top},0"]
    for k in ("L4", "L1.5"):         # extras: the ladder only where it creates no manhole deeper than 12 m
        top = max(float(x) for x in LAD[k].split(",")) / 100
        runs[f"{P}X_free_{k}"] = base + ["--mincover", f"--rule={TAUL},0.001,{top},{top},1", f"--ladder={LAD[k]}", "--free"]
else:                                # grid2: velocity first within vcap, else tractive; fine 0.05 % or the client's steps
    runs = {}
    for tau, qf, vcap, st in [(1.0, 1.5, 0.0075, 0), (1.5, 1.5, 0.0075, 0), (1.5, 2.0, 0.0075, 0), (1.5, 3.0, 0.0075, 0),
                              (1.5, 1.5, 0.0075, 1), (1.5, 1.5, 0.010, 0), (2.0, 3.0, 0.0075, 0)]:
        runs[f"V_tau{tau}_q{qf}_vcap{vcap*100:g}_{'steps' if st else 'fine'}"] = base + ["--mincover", f"--rule={tau},{qf},0.04,{vcap},{st}"]


def run(item):
    name, args = item; out = os.path.join(TR, name)
    with open(os.path.join(TR, name + ".log"), "w", encoding="utf-8") as f:
        r = subprocess.run([sys.executable, "split_deep_subnetworks.py", TAG, EX, out, "0.0075"] + args, cwd=HERE, stdout=f, stderr=subprocess.STDOUT)
    p = os.path.join(out, f"trial_{TAG}.json")
    return dict(trial=name, **json.load(open(p))) if r.returncode == 0 and os.path.exists(p) else dict(trial=name, error=r.returncode)


ONLY = [a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")]   # re-run only these trials
if ONLY: runs = {k: v for k, v in runs.items() if k in ONLY[0]}
with ThreadPoolExecutor(8) as ex: rows = list(ex.map(run, runs.items()))
if ONLY:                                                  # merge into the batch table
    old = pd.read_csv(os.path.join(TR, f"trials_{TAG}_{BATCH}.csv")); rows = [r for r in old.to_dict("records") if r["trial"] not in ONLY[0]] + rows
df = pd.json_normalize(rows) if not ONLY else pd.DataFrame(rows); df.to_csv(os.path.join(TR, f"trials_{TAG}_{BATCH}.csv"), index=False)
cols = ["trial", "stations", "new_stations", "joins", "mh_over12", "mh_deepest", "km_v075", "km_v075_or_tau", "km_big_v075", "km_big",
        "km_over3ms", "mean_depth_m", "trench_area_km2"] + [c for c in df.columns if c.startswith("km_by_slope")]
print(df[[c for c in cols if c in df.columns]].to_string(index=False))
