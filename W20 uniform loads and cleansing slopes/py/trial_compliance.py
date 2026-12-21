"""W20: cleansing compliance of each SC1-2056 trial, judged the way the rule is set (DECISIONS D3): a pipe passes if it
reaches 0.75 m/s at the 2031 peak, or if its laid gradient reaches the tractive-force gradient (G203 p27 4.2.2.1,
Smin = 2.33e-4 tau^1.23 Q^-0.461, Q in m3/s) at max(2031 peak, minimum-discharge floor).
Every trial is judged at the same yardstick, 1.5 Pa and a 1.5 L/s floor, so the rows compare.
Usage: python trial_compliance.py   -> results/trials/compliance_SC1-2056.csv"""
import os, glob
import numpy as np, pandas as pd
TR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "trials")
TAU, QFL = 1.5, 1.5
rows = []
for f in sorted(glob.glob(os.path.join(TR, "*", "trial_pipes_SC1-2056.csv"))):
    t = pd.read_csv(f); name = os.path.basename(os.path.dirname(f))
    q = np.maximum(t.q31_ls.fillna(0), QFL) / 1000.0
    s_tf = 2.33e-4 * TAU ** 1.23 * q ** -0.461
    ok_v = t.v31 >= 0.75; ok = ok_v | (t.s >= s_tf - 5e-5)      # 0.005 % tolerance for rounding to 0.05 % steps
    km = lambda m: round(float(t.L[m].sum()) / 1000, 1); big = t.nom > 200
    rows.append(dict(trial=name, km=km(t.L > 0), km_pass=km(ok), pct_pass=round(100 * t.L[ok].sum() / t.L.sum(), 1),
                     km_dn200_fail=km(~ok & ~big), km_big_fail=km(~ok & big), km_v075=km(ok_v),
                     km_over3ms=km(t.v56 > 3.0), pipes_q31_under_floor_pct=round(100 * (t.q31_ls < QFL).mean(), 1)))
df = pd.DataFrame(rows); df.to_csv(os.path.join(TR, "compliance_SC1-2056.csv"), index=False)
print(df.to_string(index=False))
