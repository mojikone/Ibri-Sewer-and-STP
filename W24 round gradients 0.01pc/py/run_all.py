"""W23: the 12 cases end to end on the present layout (inputs_w22, py/layout_fix.py), in parallel: design and split,
self-cleansing table, names, model inputs, client tables; then the gates. Any failure stops it. Usage: python run_all.py"""
import os, re, sys, subprocess, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(os.path.dirname(HERE), "results", "final_0.75pc_SC1-SC4")
CASES = [f"SC{s}-{y}" for s in (1, 2, 3, 4) for y in (2051, 2056, 2061)]; t0 = time.time()
def run(a, log=None):
    p = subprocess.run([sys.executable] + a, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if log: open(log, "w", encoding="utf-8").write(p.stdout + p.stderr)
    if p.returncode: print("FAILED", a, (p.stdout + p.stderr)[-700:], flush=True)
    return p
def each(jobs, n=12):
    with ThreadPoolExecutor(n) as x: r = list(x.map(lambda j: run(*j), jobs))
    if any(p.returncode for p in r): sys.exit(1)
    return r
for p in each([(["w22_run_case.py", c],) for c in CASES]): print(p.stdout.strip())
print(f"[{time.time()-t0:.0f} s] designs", flush=True); each([(["final_selfcleansing.py"],), (["size_min.py"],)])
def rest(c):
    for a, l in ((["final_naming.py", c], "naming.log"), (["final_sg_inputs.py", c], "sg_inputs.log"), (["w22_sg_inputs.py", c], "w22_sg_inputs.log"), (["w22_client_tables.py", c], "tables.log")):
        if run(a, os.path.join(R, c, l)).returncode: return False
    return True
with ThreadPoolExecutor(12) as x: ok = list(x.map(rest, CASES))
if not all(ok): sys.exit(1)
print(f"[{time.time()-t0:.0f} s] names, model inputs, client tables", flush=True)
bad = n_chk = 0
for c in CASES:                                             # the hard checks of the client tables must be zero
    for l in open(os.path.join(R, c, "tables.log"), encoding="utf-8"):
        if any(k in l for k in ("d/D over", "Velocity over", "Slope over", "Cover below", "Tractive stress")):
            v = re.search(r"(?:crown|at \d{4}|4 %|1\.5 L/s\))\s+(\d+\.?\d*)\s", l); n_chk += 1      # the number after the check's name, however many decimals
            if v is None or float(v.group(1)) != 0: bad += 1; print("CHECK NOT ZERO", c, l.strip())
print("hard checks read:", n_chk, "not zero:", bad); bad += n_chk != 60
for a in (["size_min.py"], ["gate_single_file.py"], ["added_flows.py"], ["single_file_inputs.py"]):
    p = run(a); print(p.stdout.strip()); bad += p.returncode
print(f"[{time.time()-t0:.0f} s]", "CHAIN OK" if not bad else "CHAIN FAILED"); sys.exit(bool(bad))
