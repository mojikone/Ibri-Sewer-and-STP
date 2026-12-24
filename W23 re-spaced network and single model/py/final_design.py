"""W18 final design (engineer, 2026-11-18): every scenario (SC1 STP 1 only, SC2 STP 16 only, SC3 STP 1 + STP 5, SC4
STP 16 + STP 5) designed for 2051, 2056 and 2061 without SewerGEMS, by the rules py/own_design.py proved against
SewerGEMS's own SC1 design (flows to 0.004 %, every size, checked blind on 2051):
- flow in a pipe = PF ('Peltier100-Merriamck' on the cumulative unit load, L/s) x the unit load upstream + 720 L/km/day
  on the conduits upstream (its own length included) + the flows pumped in from upstream subnetworks (not re-peaked);
- gradient = the PAM-GUD-203 Table 11 minimum of the pipe's size;
- size = the smallest catalogue size whose Colebrook-White capacity (ks 1.5 mm) at the d/D limit (0.65 up to DN355,
  0.50 above) carries the flow at the gradient of the pipe's current size, pass after pass from the modeller's sizes.
The gravity network is the same in every scenario; the scenario sets which outfalls are plant inlets and where every
other outfall pumps to (py/routing.py). Writes, in SewerGEMS's export format so py/split_deep_subnetworks.py reads it
unchanged, results/final_0.75pc_SC1-SC4/<SC>-<year>/exports/: conduits_<tag>a.csv (design year), conduits_<tag>-at-2031
.csv and -at-2036.csv (the check years, velocity at normal depth), manholes_<tag>a.csv, transfers_<tag>.csv.
Usage: python final_design.py SC2 2056"""
import sys, os, math, shutil, json, collections
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W18 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from routing import transfers, node_maps, SCENARIOS

G, NU, KS = 9.81, 1.141e-6, 1.5e-3
NAME, YEAR = sys.argv[1], sys.argv[2]
CHECKS = ["2031", "2036"]
TAG = f"{NAME}-{YEAR}"
ROOT = os.path.join(W18, "results", "final_0.75pc_SC1-SC4"); INP = os.path.join(ROOT, "inputs_w22")   # W22 layout
INP0 = os.path.join(ROOT, "inputs")                    # the issued network: Table 11 gradients per size are read from it
EXP = os.path.join(ROOT, TAG, "exports"); os.makedirs(EXP, exist_ok=True)
TAB = [(0.1, 4.66), (0.15, 4.08), (0.2, 3.74), (0.3, 3.33), (0.5, 2.91), (0.75, 2.65), (1, 2.5), (1.001, 3.56), (1.5, 3.39),
       (2, 3.28), (3, 3.12), (5, 2.93), (7.5, 2.79), (10, 2.7), (15, 2.57), (20, 2.48), (30, 2.36), (50, 2.22), (75, 2.11),
       (100, 2.04), (150, 1.94), (200, 1.88), (300, 1.79), (500, 1.68), (750, 1.6), (1000, 1.54)]
pf = lambda q: float(np.interp(q, [t[0] for t in TAB], [t[1] for t in TAB]))
INF = 0.72                                             # m3/day per km of conduit
LIM = lambda nom: 0.65 if nom <= 355 else 0.50

# the network (SewerGEMS SC1-2056 design export, R5) and the modeller's starting sizes (R4 flow check), kept in inputs/
d = pd.read_csv(os.path.join(INP, "conduits_network.csv")); d = d[d.active == True].copy().reset_index(drop=True)
d["NOM"] = d.size_label.str.extract(r"(\d+)")[0].astype(int)
d["UP"] = np.where(d.start_inv >= d.stop_inv, d.start, d.stop); d["DN"] = np.where(d.start_inv >= d.stop_inv, d.stop, d.start)
cat = pd.read_csv(os.path.join(INP, "catalogue.csv")).sort_values("nominal_mm")          # nominal_mm, inside_mm
CAT = pd.Series(cat.inside_mm.values / 1000.0, index=cat.nominal_mm.values)
# Table 11 minimum gradient per size (PAM-GUD-203; the design sits on it): from SewerGEMS's design per size in use,
# 0.075 % for DN900 and above
_d0 = pd.read_csv(os.path.join(INP0, "conduits_network.csv")); _d0 = _d0[_d0.active == True].copy()
_d0["NOM"] = _d0.size_label.str.extract(r"(\d+)")[0].astype(int)
S_DES = _d0.assign(S=(_d0[["start_inv", "stop_inv"]].max(axis=1) - _d0[["start_inv", "stop_inv"]].min(axis=1)) / _d0.length_m)
SLOPE = S_DES.groupby("NOM").S.agg(lambda s: s.round(6).mode().iloc[0]).to_dict()
for n in CAT.index:
    if n not in SLOPE: SLOPE[n] = 0.00075 if n >= 900 else {400: 0.00205}.get(n, np.nan)   # Table 11, p29
assert not any(np.isnan(SLOPE[n]) for n in CAT.index), {n: SLOPE[n] for n in CAT.index if np.isnan(SLOPE[n])}
START = pd.read_csv(os.path.join(INP, "conduits_start_sizes.csv")).set_index("label").size_label \
    .reindex(d.label).str.extract(r"(\d+)")[0].astype(int).values
loads = pd.read_csv(os.path.join(W18, "results", "loads", "manhole_loads.csv"), index_col="manhole_id")
_, new2id = node_maps()


def section(D, y):
    th = 2 * math.acos(1 - 2 * y / D); A = D * D / 8 * (th - math.sin(th)); return A, A / (D * th / 2)


def v_cw(R, S):
    a = math.sqrt(8 * G * R * S); return -2 * a * math.log10(KS / (14.8 * R) + 2.51 * NU / (4 * R * a))


def qcap(D, S, r):
    A, R = section(D, r * D); return A * v_cw(R, S)


def normal(Q, D, S):
    if Q <= 0: return 0.0, 0.0
    lo, hi = 1e-6 * D, 0.999 * D
    for _ in range(50):
        y = (lo + hi) / 2; A, R = section(D, y)
        if A * v_cw(R, S) > Q: hi = y
        else: lo = y
    y = (lo + hi) / 2; A, R = section(D, y); return y / D, Q / A


def design(Q):
    nom = START.copy()
    for p in range(1, 21):
        new = np.array([next((s for s, D in CAT.items() if qcap(D, SLOPE[n], LIM(s)) >= q), CAT.index[-1]) for q, n in zip(Q, nom)])
        changed = int((new != nom).sum()); nom = new
        if changed == 0: return pd.Series(nom), p
    raise RuntimeError("design did not settle in 20 passes")


# W23 (engineer 2026-12-24): one pass from upstream to downstream over the whole network. Links: every pipe; the five
# gravity joins (fixed_joins.json) as pipes - the joined flow is peaked with the receiver's on the whole population
# upstream (M23); and every pumped connection. What leaves a subnetwork's last manhole (or a lift station) is exactly
# what enters the receiving manhole, not peaked again. Before W23 the pumped subnetworks brought the W18 outfall flows
# (sums of separate peaks, no lifts): P2 -> P1 14,385 m3/d against 12,713 leaving it, P4 -> P1 9,835 against 10,970.
NJ = len(d)
FJ = json.load(open(os.path.join(ROOT, "fixed_joins.json"), encoding="utf-8"))["joined_by_gravity"]
RM = pd.read_csv(os.path.join(W18, "results", "rising_mains.csv"))
_rows, _ = transfers(NAME, YEAR)                         # the case's routing: (year, source, receiver label, ...)
term = {l.split("-")[0]: n for l, n in zip(d.label, d.DN) if n not in set(d.UP)}      # subnetwork -> its outfall
X = []                                                   # further links: kind, source, up, dn, length, receiver label
for _, s_, mh, _, _ in _rows:
    j = s_ in FJ; L_ = RM[(RM.source == s_) & (RM.dest == mh)].length_m
    assert not j or len(L_), f"no length for the join {s_} -> {mh}"
    X.append(("join" if j else "pump", s_, int(term[s_]), int(new2id[mh]), float(L_.iloc[0]) if j else 0.0, mh))
assert set(FJ) <= {x[1] for x in X}, "a gravity join is missing from the routing"
UPS = list(d.UP) + [x[2] for x in X]; DNS = list(d.DN) + [x[3] for x in X]; LEN = list(d.length_m) + [x[4] for x in X]
# the lift stations: the pipe leaving each pinned station manhole (fixed_stations.json) is its rising main
_id = pd.read_csv(os.path.join(INP, "manholes_network.csv")).set_index("label").id
_st = [int(_id[l]) for v in json.load(open(os.path.join(ROOT, "fixed_stations.json"), encoding="utf-8"))[TAG].values() for l in v]
CUT = set(d.index[d.UP.isin(_st)]) if "--lifts" in sys.argv else set(); assert not CUT or len(CUT) == len(_st)
into = collections.defaultdict(list); lead = collections.defaultdict(list)
for k, (u, n) in enumerate(zip(UPS, DNS)): into[n].append(k); lead[u].append(k)
pending = collections.Counter(DNS); order = []
stack = [k for k, u in enumerate(UPS) if u not in pending]
while stack:
    k = stack.pop(); order.append(k); n = DNS[k]; pending[n] -= 1
    if pending[n] == 0: stack.extend(lead.get(n, []))
assert len(order) == len(UPS), "the links make a loop"
rows_out, LIFT_TR = [], {}                               # added flows (year, source, receiver) and the lifts' per year


def flows(year):
    base = loads[f"Q_{year}"].to_dict(); tr, cb, cl, ct, q = {}, {}, {}, {}, {}; LIFT_TR[year] = []
    for k in order:
        u, dn = UPS[k], DNS[k]; x = X[k - NJ] if k >= NJ else None
        ks = [j for j in into.get(u, []) if j not in CUT and not (j >= NJ and X[j - NJ][0] == "pump")]
        if x and x[0] == "pump":                         # what the subnetwork's last pipes bring to its outfall
            q[k] = sum(q[j] for j in ks); tr[dn] = tr.get(dn, 0.0) + q[k]
            rows_out.append([int(year), x[1], dn, x[5], q[k]]); continue
        cb[k] = base.get(u, 0.0) + sum(cb[j] for j in ks)
        cl[k] = LEN[k] + sum(cl[j] for j in ks)
        ct[k] = tr.get(u, 0.0) + sum(ct[j] for j in ks)
        q[k] = cb[k] * pf(cb[k] / 86.4) + cl[k] / 1000 * INF + ct[k]
        if x: rows_out.append([int(year), x[1], dn, x[5], q[k]])
        if k in CUT:                                     # the lift's peak lands on the next manhole
            tr[dn] = tr.get(dn, 0.0) + q[k]; LIFT_TR[year].append((d.at[k, "label"], int(dn), q[k]))
    return pd.Series({k: v for k, v in q.items() if k < NJ}).sort_index()


Q = {y: flows(y) / 86400.0 for y in [YEAR] + CHECKS}
nom, passes = design(Q[YEAR].values)
over = Q[YEAR].values > np.array([qcap(CAT[n], SLOPE[n], LIM(n)) for n in nom]) * 1.0001
e2 = d[["id", "label", "start", "stop", "active", "length_m"]].copy()
e2["diameter_mm"] = nom.map(CAT).values * 1000; e2["size_label"] = nom.astype(str) + " mm"
s_new = nom.map(SLOPE).values; drop = s_new * d.length_m.values
up_is_start = (d.UP == d.start).values                     # inverts only carry the direction and the gradient: the
e2["start_inv"] = np.where(up_is_start, 1000.0, 1000.0 - drop)  # split re-lays them from the ground and the cover
e2["stop_inv"] = np.where(up_is_start, 1000.0 - drop, 1000.0)
for f, y in ((f"conduits_{TAG}a.csv", YEAR),) + tuple((f"conduits_{TAG}-at-{c}.csv", c) for c in CHECKS):
    x = e2.copy(); x["flow_m3d"] = Q[y].values * 86400.0
    nv = [normal(q, D / 1000, s) for q, D, s in zip(Q[y].values, x.diameter_mm, s_new)]
    x["velocity_ms"] = [v for _, v in nv]; x["depth_in_m"] = x["depth_out_m"] = [r * D / 1000 for (r, _), D in zip(nv, x.diameter_mm)]
    x.to_csv(os.path.join(EXP, f), index=False)
shutil.copy(os.path.join(INP, "manholes_network.csv"), os.path.join(EXP, f"manholes_{TAG}a.csv"))
pd.DataFrame(rows_out, columns=["year", "source", "receiver_id", "receiver_label", "flow_m3d"]).to_csv(
    os.path.join(EXP, f"transfers_{TAG}.csv"), index=False)
pd.DataFrame([(int(y), p, r, q) for y in LIFT_TR for p, r, q in LIFT_TR[y]], columns=["year", "cut_pipe", "receiver_id", "flow_m3d"]).to_csv(
    os.path.join(EXP, f"lift_transfers_{TAG}.csv"), index=False)   # for the SewerGEMS model
# W23: the five join sewers sized on the flow they carry (both arriving pipes together), by the rule of every other pipe,
# never smaller than the largest pipe arriving (they used to copy one arriving pipe: O3 -> O2 DN355 for 200 L/s in SC3/SC4)
_t = pd.DataFrame(rows_out, columns=["year", "source", "rid", "rl", "q"]).drop_duplicates(["year", "source"]).set_index(["year", "source"]).q
_J = []
for x in (x for x in X if x[0] == "join"):
    q_ = _t[(int(YEAR), x[1])] / 86400.0; arr = int(nom[d.DN.values == x[2]].max()); n_ = arr
    for _ in range(20):
        w = max(arr, next((s for s, D in CAT.items() if qcap(D, SLOPE[n_], LIM(s)) >= q_), CAT.index[-1]))
        if w == n_: break
        n_ = w
    dn_ = nom[d.UP.values == x[3]]; assert len(dn_) == 1 and int(dn_.iloc[0]) >= n_, f"{x[1]}: join DN{n_} into a smaller pipe DN{dn_.tolist()}"
    _J.append((x[1], int(n_), CAT[n_], SLOPE[n_], q_ * 86400, _t[(2031, x[1])]))
pd.DataFrame(_J, columns=["source", "nom", "D", "s_table11", "flow_m3d", "flow31_m3d"]).to_csv(os.path.join(EXP, f"joins_{TAG}.csv"), index=False)
S = dict(tag=TAG, scenario=SCENARIOS[NAME]["text"], passes=passes, pipes=len(d), over_largest_size=int(over.sum()),
         sizes={int(k): int(v) for k, v in nom.value_counts().sort_index().items()},
         km_above_dn200=round(float(d.length_m[nom.values > 200].sum()) / 1000, 2),
         largest=int(nom.max()), q_design_max_ls=round(float(Q[YEAR].max()) * 1000, 1))
json.dump(S, open(os.path.join(ROOT, TAG, "design.json"), "w"), indent=1)
print(json.dumps(S))
