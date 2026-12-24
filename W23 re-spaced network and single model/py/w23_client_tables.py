"""W23: the client's workbook of one case, copied from the SewerGEMS tables (job 120: value and text as shown, per field).
Sheets named after the scenarios hold SewerGEMS columns only, with its column names, units and decimals. What SewerGEMS does not
report (limits, tractive stress at 1.5 L/s, drops, stations) is on the sheets called "Design checks" and "Pumping stations".
Usage: python w23_client_tables.py SC1-2056 [out folder] -> <case>_SewerGEMS_tables.xlsx; exit 1 when a cell would not show the SewerGEMS text"""
import os, sys, math
import numpy as np, pandas as pd, xlsxwriter
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.join(W, "results", "final_0.75pc_SC1-SC4")
T = os.environ.get("W23_TABLES", r"D:\VBOX\bridge\out\w23\tables_r2"); c = sys.argv[1]; Y = c[-4:]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(R, c, "client"); os.makedirs(OUT, exist_ok=True)
KEY = lambda s: s.str.replace(r"(\d+)", lambda m: m.group(1).zfill(6), regex=True)


def sheet(kind, scen):
    """columns [(header, decimals or None)], and per column the value to write: a number that Excel shows as SewerGEMS does, or text"""
    d = pd.read_csv(os.path.join(T, f"{c}{'-2031_analysis' if scen == '2031' else '_design'}_{kind}.tsv"), sep="\t", dtype=str, keep_default_na=False)
    d = d.iloc[KEY(d.label).argsort(kind="stable")].reset_index(drop=True); cols, data, full = [("ID", None), ("Label", None)], [d.id.astype(int).tolist(), d.label.tolist()], {}
    for a, b in zip(d.columns[2::2], d.columns[3::2]):
        lab, unit, dec, _ = a.split("~"); s = d[b]
        if dec == "": cols.append((lab, None)); data.append(s.tolist()); continue
        k = int(dec); v = pd.to_numeric(s.str.replace(",", ""), errors="coerce").to_numpy(float)      # the number as shown: the same in the cell, the formula bar and a filter
        cols.append((f"{lab} ({unit})" if unit else lab, k)); data.append([s_ if math.isnan(n) else n for n, s_ in zip(v.tolist(), s.tolist())]); full[lab] = v
    return cols, data, pd.DataFrame(full, index=d.label), d


old = pd.read_excel(os.path.join(R, c, "client", f"{c}_hydraulic_tables.xlsx"), sheet_name=None)      # the engine's tables: only what SewerGEMS does not report
S = {(k, y): sheet(k, y) for y in (Y, "2031") for k in ("conduits", "manholes")}
uh = [h for h, _ in S["conduits", Y][0]]; assert "Slope (Calculated) (%)" in uh and "Flow (L/s)" in uh, uh      # the units the engineer asked for, set in the model itself
P, P31, M = S["conduits", Y][2], S["conduits", "2031"][2], S["manholes", Y][2]
oc = old["Conduit FlexTable"].set_index("Label").reindex(P.index); om = old["Manhole FlexTable"].set_index("Label").reindex(M.index); 
LK = [x for x in P.index if x.endswith("-ST")]; LW = [x[:-3] for x in LK]      # the 1 m link and the wet well of each lift: in SewerGEMS, not in the engine's tables
assert set(oc.index[oc["Start Node"].isna()]) == set(LK) and set(om.index[om["Depth (m)"].isna()]) == set(LW), "SewerGEMS and the engine do not hold the same pipes"
sc, sm = S["conduits", Y][3].set_index("label"), S["manholes", Y][3].set_index("label"); col = lambda d, n: d[[x for x in d if x.startswith(n + "~") and x.endswith("shown")][0]]
nd = pd.DataFrame({"a": col(sc, "Start Node"), "b": col(sc, "Stop Node")}).reindex(P.index); gap = P["Invert (Stop)"] - nd.b.map(P["Invert (Start)"].groupby(nd.a).min())
dropin = gap.groupby(nd.b).max().reindex(M.index).fillna(0).clip(lower=0)      # drop into each manhole from the SewerGEMS levels, checked against the engine's
dq = (dropin - om["Largest Drop In (m)"].fillna(0)).drop(LW).abs().max(); assert dq < 0.025, f"drops differ by {dq:.3f} m"
size = S["conduits", Y][3].set_index("label"); size = size[[x for x in size.columns if x.startswith("Size (Display)") and x.endswith("shown")][0]].reindex(P.index)
dn = size.str.extract(r"([\d.]+)")[0].astype(float).fillna(P["Diameter"]); lim = np.where(dn <= 355, 65.0, 50.0)
tr = oc["Tractive Stress at max(Q2031, 1.5 L/s) (Pa)"]; dd = P["Depth (Normal) / Rise"]; drop = om["Largest Drop In (m)"].fillna(dropin); q31 = P31.Flow.loc[LK]; assert (q31 >= 1.5).all(); tr = tr.fillna(P31["Tractive Stress (Calculated)"])
kind = lambda x: "" if x <= 0.6 else "Backdrop" if x <= 2 else "Vortex drop shaft (> 2 m)"
DC = pd.DataFrame({"Label": P.index, "Size": size.values, f"Depth (Normal) / Rise {Y} (%)": dd.values, "Limit (%)": lim, f"Velocity {Y} (m/s)": P.Velocity.values, "Velocity 2031 (m/s)": P31.Velocity.values,
                   "Tractive stress at the 2031 flow, at least 1.5 L/s (Pa)": tr.values, "Laid to follow ground": oc["Laid to Follow Ground"].fillna("").values})
DM = pd.DataFrame({"Label": M.index, "Elevation (Ground) (m)": M["Elevation (Ground)"].values, "Elevation (Invert) (m)": M["Elevation (Invert)"].values, "Depth (m)": (M["Elevation (Ground)"] - M["Elevation (Invert)"]).values,
                   "Largest drop into the manhole (m)": drop.values, "Drop structure": ["Lift wet well" if n in LW else kind(x) for n, x in drop.items()]})
St = old["Pumping Stations"].copy(); St["Type"] = St.Label.map(pd.read_csv(os.path.join(R, c, "named", "stations.csv")).set_index("name").kind).map({"plant inlet": "Plant inlet pumping station", "lift": "Lift station", "pump": "Pumping station"}); assert St.Type.notna().all(); cov = np.minimum(P["Cover (Start)"], P["Cover (Stop)"])
L = P["Length (User Defined)"]; slow = (dn > 200) & (P31.Velocity < 0.75)
deep = DM[DM["Depth (m)"] > 12].Label; CK = [("Conduits", len(P), f"including the 1 m link at each of the {len(LK)} lifts"), ("Manholes", len(M), f"including the {len(LW)} lift wet wells"), ("Cover below 1.3 m over the pipe crown", int((cov < 1.3).sum()), "PAM-GUD-203; design minimum 1.3 m"),
      (f"Depth (Normal) / Rise over its limit in {Y}", int((dd > lim).sum()), "65 % to DN355, 50 % above"), (f"Velocity over 3.0 m/s in {Y}", int((P.Velocity > 3).sum()), "PAM-GUD-203 p27"),
      ("Slope over 4 %", int((P["Slope (Calculated)"] > 4).sum()), "standard drawings"), ("Tractive stress under 1.0 Pa at the 2031 flow, at least 1.5 L/s", int((tr.round(2) < 1).sum()), "PAM-GUD-203 p27 (Mara, Sleigh & Tayler)"),
      ("Above DN200, velocity under 0.75 m/s in 2031 (km)", round(float(L[slow].sum()) / 1000, 1), "gradient steepened up to 0.75 %"), ("Manholes deeper than 12 m", len(deep), f"{int(deep.isin(LW).sum())} of them lift wet wells; PAM-GUD-203 p33, about 10-12 m cover"),
      ("Deepest manhole (m)", round(float(DM["Depth (m)"].max()), 2), ""), ("Backdrops (drop 0.6-2 m)", int((DM["Drop structure"] == "Backdrop").sum()), "PAM-GUD-203 p30"),
      ("Vortex drop shafts (drop over 2 m)", int((DM["Drop structure"] == "Vortex drop shaft (> 2 m)").sum()), "PAM-GUD-203 p30"), ("Pumping stations, plant inlets included", len(St), "")]
ND = pd.read_csv(os.path.join(R, "not_designed.csv")); np_, nm_ = (ND.type == "pipe"), (ND.type == "manhole")      # job 123: switched off in the model, with the same words in its Notes
CK.append(("Pipes laid out, not designed because of the terrain", int(np_.sum()), f"{ND.length_m.sum() / 1000:.1f} km, with {int(nm_.sum())} manholes; in the model, switched off, no flow; sheet Not designed"))
ND = pd.DataFrame({"Element": ND.type.str.capitalize(), "ID": ND.id.astype(str), "Label": ND.label, "Start Node": ND.start, "Stop Node": ND.stop, "Length (m)": ND.length_m, "X (m)": ND.x, "Y (m)": ND.y, "Status": "Laid out, not designed because of the terrain"})
f = os.path.join(OUT, f"{c}_SewerGEMS_tables.xlsx"); X = xlsxwriter.Workbook(f, {"constant_memory": False, "strings_to_numbers": False})
H = X.add_format({"bold": True, "text_wrap": True, "valign": "vcenter", "bg_color": "#DDEBF7", "border": 1}); FM = {k: X.add_format({"num_format": "#,##0" + ("." + "0" * k if k else "")}) for k in range(8)}


def write(name, cols, data):
    w = X.add_worksheet(name); w.freeze_panes(1, 2); w.set_row(0, 48)
    for j, ((h, k), v) in enumerate(zip(cols, data)):
        long = max((len(x) if isinstance(x, str) else len(f"{x:,.{k or 0}f}") for x in v), default=0); w.set_column(j, j, max(10, min(26, len(h) * 0.75), long + 3))      # wide enough: a narrow column shows ####
        w.write_string(0, j, h, H)
        fm = FM[k] if k is not None else None
        for i, x in enumerate(v, 1):
            if isinstance(x, str): w.write_string(i, j, x)
            else: w.write_number(i, j, x, fm)
    w.autofilter(0, 0, len(data[0]), len(cols) - 1)


def frame(name, df, dec): write(name, [(h, dec.get(h, None) if df[h].dtype.kind in "fiu" else None) for h in df], [df[h].fillna("").tolist() if df[h].dtype.kind not in "fiu" else [("" if x != x else round(x, dec.get(h, 2))) for x in df[h].tolist()] for h in df])


w = X.add_worksheet("Checks"); w.set_column(0, 0, 62); w.set_column(1, 1, 12); w.set_column(2, 2, 46)
for j, h in enumerate(("Check", "Result", "Reference")): w.write_string(0, j, h, H)
for i, r in enumerate(CK, 1): w.write_string(i, 0, r[0]); w.write_number(i, 1, r[1]); w.write_string(i, 2, r[2])
n = len(CK) + 2; w.write_string(n, 0, f"Scenario sheets: SewerGEMS results of '{c} design' and '{c}-2031 analysis', with its column names, units and decimals.")
w.write_string(n + 1, 0, "Limits are judged on the values as shown, for example a velocity shown as 0.75 m/s meets 0.75 m/s."); w.write_string(n + 2, 0, "Design checks, Pumping stations and Not designed: information that SewerGEMS does not report.")
for y, nm in ((Y, f"{Y} design"), ("2031", "2031 analysis")):
    for k, lab in (("conduits", "Conduits"), ("manholes", "Manholes")): write(f"{lab} {nm}", *S[k, y][:2])
frame("Design checks conduits", DC, {h: (1 if "%" in h else 2 if "m/s" in h else 2) for h in DC}); frame("Design checks manholes", DM, {h: 2 for h in DM}); frame("Pumping stations", St, {h: 2 for h in St}); frame("Not designed", ND, {"Length (m)": 1, "X (m)": 2, "Y (m)": 2})
X.close(); hard = sum(r[1] for r in CK[2:7]); print(c, "written; hard checks not zero:", hard, "|", "; ".join(f"{r[0]} {r[1]}" for r in CK[7:12])); sys.exit(1 if hard else 0)
