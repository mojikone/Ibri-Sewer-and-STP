"""W22: design and split one case on the W22 layout, repeated until the lift stations no longer change (as W18's
final_run_all.py), then the audit. Usage: python w22_run_case.py SC1-2056"""
import os, sys, subprocess, filecmp, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); W22 = os.path.dirname(HERE)
R = os.path.join(W22, "results", "final_0.75pc_SC1-SC4"); c = sys.argv[1]; s, y = c.split("-")
FX = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fixed=")), os.path.join(R, "fixed_stations.json"))  # W22: other station sets
os.makedirs(os.path.join(R, c, "split"), exist_ok=True); log = os.path.join(R, c, "chain.log")
def run(a):
    with open(log, "a", encoding="utf-8") as f:
        if subprocess.run([sys.executable] + a, cwd=HERE, stdout=f, stderr=subprocess.STDOUT).returncode: sys.exit(f"{a} failed, see {log}")
cuts = os.path.join(R, c, "split", f"cuts_{c}.csv")
for it in range(1, 6):
    before = cuts + ".before"
    if os.path.exists(cuts): shutil.copy(cuts, before)
    run(["final_design.py", s, y, "--lifts"])
    run(["split_deep_subnetworks.py", c, os.path.join(R, c, "exports"), os.path.join(R, c, "split"), "0.0075",
         "--fixed=" + FX])
    same = os.path.exists(before) and filecmp.cmp(before, cuts, shallow=False)
    if os.path.exists(before): os.remove(before)
    print(f"pass {it}: lift stations {'unchanged' if same else 'changed'}", flush=True)
    if same: break
