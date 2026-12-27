"""Prepare one design of the single SewerGEMS file for the sewer design app (sewer.omanfp.com).

Reads the .stsw.sqlite directly with the app's own reader (W19 sewerapp/io/sewergems_db.py, nothing written beside the model),
only the scenarios of the case given, and puts SewerGEMS's own flow, velocity and depth of the 24 runs (runs_r3) beside every
pipe, so the app shows and compares SewerGEMS's results. The folder's name ends in six
hex digits, as an uploaded model's does, so a signed-in page can open it and the project belongs to that account:
POST /api/g/projects/open_sewergems/<tag> from the signed-in page.
Usage: python py/load_in_design_app.py SC1-2056"""
import os, secrets, sys, sqlite3, time
import pandas as pd
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "W19 sewer design app"))
from sewerapp.io import sewergems_db as G

MODEL = os.environ.get("W24_MODEL", r"C:\Users\mojtaba\Desktop\Win10 shared folder\IBRI Sewer\19 IBRI single model SC1-SC4 R3\IBRI_Concept_SC1-SC4_R3.stsw.sqlite")
RUNS = os.environ.get("W24_RUNS", r"D:\VBOX\bridge\out\w24\runs_r3")
EXPORTS = os.environ.get("W19_SG_EXPORTS", r"D:\VBOX\bridge\out\w19\export")

if __name__ == "__main__":
    case = sys.argv[1]; want = [f"{case} design", f"{case}-2031 analysis"]; tag = f"IBRI_{case}_R3_{secrets.token_hex(3)}"; t0 = time.time()
    con = sqlite3.connect("file:" + MODEL.replace("\\", "/") + "?mode=ro&immutable=1", uri=True)
    ids = dict((l, i) for i, l in con.execute("select s.ScenarioID, m.Label from HMIScenario s join HMIModelingElement m on m.ElementID = s.ScenarioID where s.IsDeleted = 0"))
    con.close(); assert all(w in ids for w in want), (want, sorted(ids))
    out = os.path.join(EXPORTS, tag)
    G.export(MODEL, out, log=print, only={ids[w] for w in want})
    sc = pd.read_csv(os.path.join(out, "scenarios.csv")); print(sc.to_string(index=False))
    for r in sc.itertuples():
        f = os.path.join(out, f"conduits_{r.file}.csv"); c = pd.read_csv(f).set_index("label")
        s = pd.read_csv(os.path.join(RUNS, f"conduits_{r.label.replace(' ', '_')}.csv")).set_index("label")
        on = c.index[c.active.astype(str) == "True"]; assert set(on) == set(s.index[s.active.astype(str) == "True"]), "the pipes differ"
        for k in ("start_inv", "stop_inv", "diameter_mm", "length_m"): print(f"  {r.label}: largest difference in {k} {(c.loc[on, k] - s.loc[on, k]).abs().max():.5f}")
        c.loc[on, "flow_m3d"] = s.loc[on, "flow_m3d"] * 86.4                         # the run files hold L/s
        for k in ("velocity_ms", "depth_in_m", "depth_out_m"): c.loc[on, k] = s.loc[on, k]
        c.reset_index().to_csv(f, index=False)
    print(tag, f"ready, {time.time() - t0:.0f} s")
