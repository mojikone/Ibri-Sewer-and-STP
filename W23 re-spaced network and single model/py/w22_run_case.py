"""W23: design and split one case on the re-spaced layout. The five lifts (fixed_stations.json) and the five gravity
joins (fixed_joins.json) are the same in every case, so one design and one split are enough; the case folder starts
empty (nothing is read from an earlier layout). Usage: python w22_run_case.py SC1-2056"""
import os, sys, json, subprocess, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W22 = os.path.dirname(HERE)
R = os.path.join(W22, "results", "final_0.75pc_SC1-SC4"); c = sys.argv[1]; s, y = c.split("-"); FX = os.path.join(R, "fixed_stations.json")
D = os.path.join(R, c)
for f in ("exports", "split", "named", "sewergems", "client"): shutil.rmtree(os.path.join(D, f), ignore_errors=True)
os.makedirs(os.path.join(D, "split")); log = os.path.join(D, "chain.log"); open(log, "w").close()
def run(a):
    with open(log, "a", encoding="utf-8") as f:
        if subprocess.run([sys.executable] + a, cwd=HERE, stdout=f, stderr=subprocess.STDOUT).returncode: sys.exit(f"{a} failed, see {log}")
run(["final_design.py", s, y, "--lifts"])
run(["split_deep_subnetworks.py", c, os.path.join(D, "exports"), os.path.join(D, "split"), "0.0075", "--fixed=" + FX])
got = sorted(pd.read_csv(os.path.join(D, "split", f"cuts_{c}.csv")).station); want = sorted(l for v in json.load(open(FX))[c].values() for l in v)
j = pd.read_csv(os.path.join(D, "split", f"joins_{c}.csv")); j = sorted(j[j.result == "joined by gravity"].source)
assert got == want, (got, want); assert j == sorted(json.load(open(os.path.join(R, "fixed_joins.json")))["joined_by_gravity"]), j
S = json.load(open(os.path.join(D, "split", f"summary_{c}.json")))
print(c, {k: (round(S[k], 2) if isinstance(S[k], float) else S[k]) for k in ("stations", "stations_new", "mh_over12", "mh_deepest", "km_big_under075", "v2056_max") if k in S}, flush=True)
