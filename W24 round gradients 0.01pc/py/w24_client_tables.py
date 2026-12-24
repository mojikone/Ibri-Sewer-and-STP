"""W24: the client's workbook of one case. Every value is SewerGEMS's own (bridge job 130: the value and the text it shows, per field), with its
column names, units and decimals; nothing of our own calculations (engineer, 2026-12-25). The sheet "Checks" holds Excel formulas that count
the cells of the SewerGEMS sheets. Usage: python w24_client_tables.py SC1-2056 [out folder] -> <case>_SewerGEMS_tables.xlsx;
exit 1 when a limit is not met or a gradient is not a whole step of 0.01 % (DN900 and larger: 0.075 % allowed)"""
import os, sys, math
import numpy as np, pandas as pd, xlsxwriter
from xlsxwriter.utility import xl_col_to_name
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.join(W, "results", "final_0.75pc_SC1-SC4")
T = os.environ.get("W24_TABLES", r"D:\VBOX\bridge\out\w24\tables_r3"); c = sys.argv[1]; Y = c[-4:]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(R, c, "client"); os.makedirs(OUT, exist_ok=True)
KEY = lambda s: s.str.replace(r"(\d+)", lambda m: m.group(1).zfill(6), regex=True)


def sheet(file):
    """columns [(header, decimals or None)], per column the values to write (a number that Excel shows as SewerGEMS does, or text), and the numbers"""
    d = pd.read_csv(os.path.join(T, file + ".tsv"), sep="\t", dtype=str, keep_default_na=False)
    d = d.iloc[KEY(d.label).argsort(kind="stable")].reset_index(drop=True); cols, data, full = [("ID", None), ("Label", None)], [d.id.astype(int).tolist(), d.label.tolist()], {}
    for a, b in zip(d.columns[2::2], d.columns[3::2]):
        lab, unit, dec, _ = a.split("~"); s = d[b]
        if dec == "": cols.append((lab, None)); data.append(s.tolist()); continue
        k = int(dec); v = pd.to_numeric(s.str.replace(",", ""), errors="coerce").to_numpy(float)      # the number as shown: the same in the cell, the formula bar and a filter
        cols.append((f"{lab} ({unit})" if unit else lab, k)); data.append([s_ if math.isnan(n) else n for n, s_ in zip(v.tolist(), s.tolist())]); full[lab] = v
    return cols, data, pd.DataFrame(full, index=d.label)


SH = {f"{k.capitalize()} {nm}": sheet(f"{c}{'-2031' if y == '2031' else ''}_{'analysis' if y == '2031' else 'design'}_{k}")
      for y, nm in ((Y, f"{Y} design"), ("2031", "2031 analysis")) for k in ("conduits", "manholes", "outfalls")}
SH["Not designed pipes"] = sheet("not_designed_conduits"); SH["Not designed manholes"] = sheet("not_designed_manholes")
PD, P31, MD, OD, NP, NM = f"Conduits {Y} design", "Conduits 2031 analysis", f"Manholes {Y} design", f"Outfalls {Y} design", "Not designed pipes", "Not designed manholes"
P, V, M = SH[PD][2], SH[P31][2], SH[MD][2]; assert P.index.equals(V.index)
assert {"Slope (Calculated) (%)", "Flow (L/s)"} <= {h for h, _ in SH[PD][0]}      # the units the engineer asked for, set in the model itself


def rng(sh, col):
    j = next(i for i, (h, _) in enumerate(SH[sh][0]) if h == col or h.rsplit(" (", 1)[0] == col); a = xl_col_to_name(j)
    return f"'{sh}'!${a}$2:${a}${len(SH[sh][1][0]) + 1}"


SM = P.Diameter <= 355      # inside diameter in SewerGEMS: DN355 and smaller are below 355 mm, DN450 and larger above it
DR, dd = "Depth (Normal) / Rise", P["Depth (Normal) / Rise"]
CK = [  # check, formula on the SewerGEMS sheets, its value, reference
    ("Conduits", f"=COUNTA({rng(PD, 'Label')})", len(P), "includes the 1 m link at each lift station"),
    ("Manholes", f"=COUNTA({rng(MD, 'Label')})", len(M), "includes the wet well of each lift station"),
    ("Outfalls", f"=COUNTA({rng(OD, 'Label')})", len(SH[OD][2]), "plant inlets, pumping stations and lift stations (-OUT)"),
    ("Pipe ends with cover below 1.3 m", f"=COUNTIF({rng(PD, 'Cover (Start)')},\"<1.3\")+COUNTIF({rng(PD, 'Cover (Stop)')},\"<1.3\")", int((P["Cover (Start)"] < 1.3).sum() + (P["Cover (Stop)"] < 1.3).sum()), "PAM-GUD-203; design minimum 1.3 m"),
    (f"{DR} over its limit in {Y}", f"=COUNTIFS({rng(PD, 'Diameter')},\"<=355\",{rng(PD, DR)},\">65\")+COUNTIFS({rng(PD, 'Diameter')},\">355\",{rng(PD, DR)},\">50\")", int((SM & (dd > 65)).sum() + (~SM & (dd > 50)).sum()), "65 % to DN355, 50 % above"),
    (f"Velocity over 3.0 m/s in {Y}", f"=COUNTIF({rng(PD, 'Velocity')},\">3\")", int((P.Velocity > 3).sum()), "PAM-GUD-203 p27"),
    ("Slope over 4 %", f"=COUNTIF({rng(PD, 'Slope (Calculated)')},\">4\")", int((P["Slope (Calculated)"] > 4).sum()), "standard drawings"),
    ("Tractive stress under 1 Pa, 2031 flow of 1.5 L/s or more", f"=COUNTIFS({rng(P31, 'Tractive Stress (Calculated)')},\"<1\",{rng(P31, 'Flow')},\">=1.5\")", int(((V["Tractive Stress (Calculated)"] < 1) & (V.Flow >= 1.5)).sum()),
     "PAM-GUD-203 p27; a sewer with less flow is laid for 1 Pa at 1.5 L/s, so the stress shown at its own 2031 flow is lower"),
    ("Above DN200, velocity under 0.75 m/s in 2031 (km)", f"=SUMIFS({rng(P31, 'Length (User Defined)')},{rng(P31, 'Diameter')},\">180\",{rng(P31, 'Velocity')},\"<0.75\")/1000",
     float(V["Length (User Defined)"][(V.Diameter > 180) & (V.Velocity < 0.75)].sum()) / 1000, "gradient steepened up to 0.75 %"),
    ("Manholes deeper than 12 m", f"=COUNTIF({rng(MD, 'Depth (Structure)')},\">12\")", int((M["Depth (Structure)"] > 12).sum()), "PAM-GUD-203 p33, about 10-12 m"),
    ("Deepest manhole (m)", f"=MAX({rng(MD, 'Depth (Structure)')})", float(M["Depth (Structure)"].max()), ""),
    ("Pipes laid out, not designed because of the terrain", f"=COUNTA({rng(NP, 'Label')})", len(SH[NP][1][0]), "in the model, switched off, no flow; the reason is in their notes"),
    ("Manholes laid out, not designed because of the terrain", f"=COUNTA({rng(NM, 'Label')})", len(SH[NM][1][0]), "in the model, switched off; the reason is in their notes")]
f = os.path.join(OUT, f"{c}_SewerGEMS_tables.xlsx"); X = xlsxwriter.Workbook(f, {"constant_memory": False, "strings_to_numbers": False})
H = X.add_format({"bold": True, "text_wrap": True, "valign": "vcenter", "bg_color": "#DDEBF7", "border": 1}); FM = {k: X.add_format({"num_format": "#,##0" + ("." + "0" * k if k else "")}) for k in range(8)}


def write(name, cols, data):
    w = X.add_worksheet(name); w.freeze_panes(1, 2); w.set_row(0, 48)
    for j, ((h, k), v) in enumerate(zip(cols, data)):
        long = max((len(x) if isinstance(x, str) else len(f"{x:,.{k or 0}f}") for x in v), default=0); w.set_column(j, j, max(10, min(26, len(h) * 0.75), long + 3))      # wide enough: a narrow column shows ####
        w.write_string(0, j, h, H); fm = FM[k] if k is not None else None
        for i, x in enumerate(v, 1):
            if isinstance(x, str): w.write_string(i, j, x)
            else: w.write_number(i, j, x, fm)
    w.autofilter(0, 0, len(data[0]), len(cols) - 1)


w = X.add_worksheet("Checks"); w.set_column(0, 0, 62); w.set_column(1, 1, 12); w.set_column(2, 2, 105)
for j, h in enumerate(("Check", "Result", "Reference")): w.write_string(0, j, h, H)
for i, (a, q, v, r) in enumerate(CK, 1): w.write_string(i, 0, a); w.write_formula(i, 1, q, FM[1 if "(km)" in a else 2 if "(m)" in a else 0], v); w.write_string(i, 2, r)
n = len(CK) + 2; w.write_string(n, 0, f"All other sheets: values of SewerGEMS, scenarios '{c} design' and '{c}-2031 analysis', with its column names, units and decimals.")
w.write_string(n + 1, 0, "The results above are Excel formulas on those sheets. Limits are judged on the values as shown.")
for nm, s in SH.items(): write(nm, *s[:2])
X.close(); hard = sum(r[2] for r in CK[3:8]); s = P["Slope (Calculated)"].round(3)
ok = ((s * 100).round(1) % 1 == 0) | ((s == 0.075) & (P.Diameter > 700)); off = int((~ok).sum())
print(c, "written; hard checks not zero:", hard, "| gradients not a whole step of 0.01 %:", off, s[~ok].head(4).to_dict(), "|", "; ".join(f"{r[0]} {round(r[2], 2)}" for r in CK[8:11])); sys.exit(1 if hard or off else 0)
