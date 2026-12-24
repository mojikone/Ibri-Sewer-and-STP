"""W22 M12: the hydraulic tables the client checks, laid out as SewerGEMS's FlexTables (headers with units), for every
conduit, manhole and pumping station of one case, plus a sheet of the checks against the design limits.
Values: the W22 engine (Colebrook-White ks 1.5 mm, normal depth), design-year flow and the 2031 check flow.
Usage: python w22_client_tables.py SC1-2056 -> results/final_0.75pc_SC1-SC4/<case>/client/<case>_hydraulic_tables.xlsx"""
import os, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W22 = os.path.dirname(HERE)
R = os.path.join(W22, "results", "final_0.75pc_SC1-SC4"); c = sys.argv[1]; NAME, YEAR = c.split("-")
OUT = os.path.join(R, c, "client"); os.makedirs(OUT, exist_ok=True)
G, NU, KS, COVER = 9.81, 1.141e-6, 1.5e-3, 1.3
LIM = lambda nom: 0.65 if nom <= 355 else 0.50


def section(D, y):
    th = 2 * math.acos(1 - 2 * y / D); A = D * D / 8 * (th - math.sin(th)); return A, A / (D * th / 2)


def v_cw(R_, S):
    a = math.sqrt(8 * G * R_ * S); return -2 * a * math.log10(KS / (14.8 * R_) + 2.51 * NU / (4 * R_ * a))


def normal(Q, D, S):
    if Q <= 0: return 0.0, 0.0, 0.0
    lo, hi = 1e-6 * D, 0.999 * D
    for _ in range(60):
        y = (lo + hi) / 2; A, R_ = section(D, y)
        if A * v_cw(R_, S) > Q: hi = y
        else: lo = y
    y = (lo + hi) / 2; A, R_ = section(D, y); return y / D, Q / A, 1000 * G * R_ * S


P = pd.read_csv(os.path.join(R, c, "split", f"pipes_{c}.csv")); P = P[P.kind.isin(["pipe", "join"])].copy()   # W23: the five join sewers are pipes too
P["length_m"] = P.label.map(pd.read_csv(os.path.join(R, "inputs_w22", "conduits_network.csv")).set_index("label").length_m).fillna(P.length_m)   # unrounded
K = pd.read_csv(os.path.join(R, c, "named", "links.csv")).set_index("old")
N = pd.read_csv(os.path.join(R, c, "named", "nodes.csv")).set_index("id")
S = pd.read_csv(os.path.join(R, c, "named", "stations.csv"))
qd = pd.read_csv(os.path.join(R, c, "exports", f"conduits_{c}a.csv")).set_index("label").flow_m3d / 86.4      # L/s
q31 = pd.read_csv(os.path.join(R, c, "exports", f"conduits_{c}-at-2031.csv")).set_index("label").flow_m3d / 86.4
tj = pd.read_csv(os.path.join(R, c, "exports", f"transfers_{c}.csv"))                                          # W23: flow of the join sewers
tj = tj.assign(label=tj.source + "->" + tj.receiver_label, q=tj.flow_m3d / 86.4)
qd = pd.concat([qd, tj[tj.year == int(YEAR)].set_index("label").q]); q31 = pd.concat([q31, tj[tj.year == 2031].set_index("label").q])
assert set(P.label) <= set(qd.index) & set(q31.index), sorted(set(P.label) - set(qd.index))[:5]
rows = []
for r in P.itertuples():
    D = r.d_mm / 1000; s = (r.up_inv - r.dn_inv) / r.length_m; Qd, Q3 = qd.get(r.label, 0.0), q31.get(r.label, 0.0)
    cap = section(D, 0.999 * D)[0] * v_cw(D / 4, s) * 1000
    dd, vd, _ = normal(Qd / 1000, D, s); d3, v3, _ = normal(Q3 / 1000, D, s); _, _, tf = normal(max(Q3, 1.5) / 1000, D, s)
    gu, gdn = N.ground.get(r.up_id), N.ground.get(r.dn_id)
    rows.append({"Label": K.new.get(r.label, r.label), "Start Node": N.new.get(r.up_id), "Stop Node": N.new.get(r.dn_id),
                 "Length (m)": r.length_m, "Diameter (mm)": int(r.dn_mm), "Internal Diameter (mm)": r.d_mm,
                 "Roughness, Colebrook-White ks (mm)": 1.5,
                 "Elevation Ground (Start) (m)": gu, "Elevation Ground (Stop) (m)": gdn,
                 "Invert (Start) (m)": r.up_inv, "Invert (Stop) (m)": r.dn_inv, "Slope (%)": s * 100,
                 "Cover (Start) (m)": gu - r.up_inv - D, "Cover (Stop) (m)": gdn - r.dn_inv - D,
                 "Depth to Invert (Start) (m)": gu - r.up_inv, "Depth to Invert (Stop) (m)": gdn - r.dn_inv,
                 f"Flow {YEAR} (L/s)": Qd, "Capacity (Full Flow) (L/s)": cap, f"Flow / Capacity {YEAR} (%)": Qd / cap * 100,
                 f"Normal Depth/Rise {YEAR} (d/D)": dd, "d/D Limit": LIM(r.dn_mm), f"Velocity {YEAR} (m/s)": vd,
                 "Flow 2031 (L/s)": Q3, "Normal Depth/Rise 2031 (d/D)": d3, "Velocity 2031 (m/s)": v3,
                 "Tractive Stress at max(Q2031, 1.5 L/s) (Pa)": tf,
                 "Laid to Follow Ground": "Yes" if r.follows_ground else ""})
C = pd.DataFrame(rows).sort_values("Label", key=lambda x: x.str.replace(r"(\d+)", lambda m: m.group(1).zfill(6), regex=True))
# velocities as SewerGEMS reports them (its own differ from normal depth by up to 0.1 m/s on DN200 under about 1.2 L/s), only when
# the run is of this very design: same pipes, flows, sizes and inverts
RUNS = os.environ.get("W23_RUNS", r"D:\VBOX\bridge\out\w23\runs"); src = "engine"
fr = {YEAR: os.path.join(RUNS, f"conduits_{c}_design.csv"), "2031": os.path.join(RUNS, f"conduits_{c}-2031_analysis.csv")}
if all(os.path.exists(x) for x in fr.values()):
    m = {y: pd.read_csv(x).set_index("label").reindex(C.Label) for y, x in fr.items()}
    same = all((abs(m[y].flow_m3d.values / 86.4 - C[f"Flow {y} (L/s)"].values) <= 0.001 * C[f"Flow {y} (L/s)"].values + 1e-3).all()
               and (abs(m[y].diameter_mm.values - C["Internal Diameter (mm)"].values) < 0.1).all()
               and (abs(m[y].start_inv.values - C["Invert (Start) (m)"].values) < 0.001).all() for y in m)
    if same:
        for y in m: C[f"Velocity {y} (m/s)"] = m[y].velocity_ms.values
        src = "SewerGEMS"
print("velocities from", src)
# manholes: invert = lowest pipe invert; incoming invert above it = drop
ins = P.groupby("dn_id").dn_inv.apply(list); outs = P.groupby("up_id").up_inv.min()
mrows = []
for n, r in N.iterrows():
    if r.kind not in ("manhole",) and n not in outs.index: continue
    inv = min([outs.get(n, np.inf)] + ins.get(n, [])) if n in outs.index or n in ins.index else np.nan
    drop = max([0.0] + [i - inv for i in ins.get(n, [])])
    qo = C.loc[C["Start Node"] == r.new, f"Flow {YEAR} (L/s)"]
    mrows.append({"Label": r.new, "X (m)": r.x, "Y (m)": r.y, "Elevation (Ground) (m)": r.ground, "Elevation (Invert) (m)": inv,
                  "Depth (m)": r.ground - inv, "Structure": "Pumping station" if r.kind in ("lift", "pump") else "Manhole",
                  "Largest Drop In (m)": drop,
                  "Drop Structure": "" if drop <= 0.6 else "Backdrop" if drop <= 2.0 else "Vortex drop shaft (> 2 m)",
                  f"Flow Out {YEAR} (L/s)": float(qo.iloc[0]) if len(qo) else np.nan})
Mh = pd.DataFrame(mrows)
Mh = Mh.sort_values("Label", key=lambda x: x.str.replace(r"(\d+)", lambda m: m.group(1).zfill(6), regex=True))
St = S.rename(columns={"name": "Label", "kind": "Type", "system": "System", "depth_m": "Wet Well Invert Depth (m)",
                       "ground_m": "Elevation (Ground) (m)", "q_design_ls": f"Design Flow {YEAR} (L/s)",
                       "q_2031_ls": "Flow 2031 (L/s)", "g203_type": "PAM-GUD-203 Type", "pumps_to": "Pumps To",
                       "force_main_m": "Force Main Length (m)", "x": "X (m)", "y": "Y (m)"}).drop(columns=["old"])
St["Type"] = St.Type.str.replace("plant inlet", "Plant inlet pumping station").str.replace("lift", "Lift station").str.replace("pump", "Pumping station")
chk = [("Conduits", len(C), ""), ("Manholes", len(Mh), ""),
       ("Cover below 1.3 m over the pipe crown", int(((C["Cover (Start) (m)"] < COVER - 0.005) | (C["Cover (Stop) (m)"] < COVER - 0.005)).sum()), "PAM-GUD-203; design minimum 1.3 m"),
       (f"d/D over its limit at {YEAR}", int((C[f"Normal Depth/Rise {YEAR} (d/D)"] > C["d/D Limit"] + 1e-3).sum()), "0.65 to DN355, 0.50 above"),
       (f"Velocity over 3.0 m/s at {YEAR}", int((C[f"Velocity {YEAR} (m/s)"] > 3.0).sum()), "PAM-GUD-203 p27"),
       ("Slope over 4 %", int((C["Slope (%)"] > 4.0 + 1e-4).sum()), "standard drawings"),
       ("Tractive stress under 1.0 Pa at max(Q2031, 1.5 L/s)", int((C["Tractive Stress at max(Q2031, 1.5 L/s) (Pa)"] < 0.995).sum()), "PAM-GUD-203 p27 (Mara, Sleigh & Tayler)"),
       ("Above DN200, velocity 2031 under 0.75 m/s (km)", round(C.loc[(C["Diameter (mm)"] > 200) & (C["Velocity 2031 (m/s)"] < 0.745), "Length (m)"].sum() / 1000, 1), "steepening limited to 0.75 %"),
       ("Manholes deeper than 12 m", int((Mh["Depth (m)"] > 12).sum()), "PAM-GUD-203 p33, ~10-12 m cover"),
       ("Deepest manhole (m)", round(Mh["Depth (m)"].max(), 2), ""),
       ("Backdrops (drop 0.6-2 m)", int((Mh["Drop Structure"] == "Backdrop").sum()), "PAM-GUD-203 p30"),
       ("Vortex drop shafts (drop over 2 m)", int(Mh["Drop Structure"].str.startswith("Vortex").sum()), "PAM-GUD-203 p30"),
       ("Pumping stations (incl. plant inlet)", len(St), "")]
Ck = pd.DataFrame(chk, columns=["Check", "Result", "Reference"])
f = os.path.join(OUT, f"{c}_hydraulic_tables.xlsx")
with pd.ExcelWriter(f, engine="openpyxl") as X:
    for nm, df in (("Checks", Ck), ("Conduit FlexTable", C), ("Manhole FlexTable", Mh), ("Pumping Stations", St)):
        df.to_excel(X, sheet_name=nm, index=False)
        ws = X.sheets[nm]; ws.freeze_panes = "B2"
        from openpyxl.styles import Font, Alignment, PatternFill
        for cell in ws[1]:
            cell.font = Font(bold=True); cell.alignment = Alignment(wrap_text=True, vertical="center"); cell.fill = PatternFill("solid", fgColor="DDEBF7")
        ws.row_dimensions[1].height = 45
        for j, col in enumerate(df.columns, 1):
            L_ = ws.cell(1, j).column_letter; ws.column_dimensions[L_].width = max(10, min(28, len(str(col)) * 0.9))
            fmt = "0.000" if any(k in col for k in ("Invert", "Elevation", "d/D", "Slope")) else "0.00"
            if df[col].dtype.kind == "f":
                for row in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                    for cell in row: cell.number_format = fmt
print(Ck.to_string(index=False)); print("written", f)
