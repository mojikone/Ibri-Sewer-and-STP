"""The package's own workbooks: tractive force (live formulas), population and flow every year per settlement and per plot.
python build_excel.py tractive settlements plots_population plots_flow -> OUTPUT/7 Excel"""
import math, os, sys
import geopandas as gpd, numpy as np, pandas as pd, pyogrio, xlsxwriter
from build_base import title, plots18, G18, SEP, L
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(W, "OUTPUT", "7 Excel"); os.makedirs(OUT, exist_ok=True); Y = list(range(2026, 2072))


def book(name, **k):
    b = xlsxwriter.Workbook(os.path.join(OUT, name + ".xlsx"), k); f = {n: b.add_format({"font_name": "Arial", "font_size": 10, **v}) for n, v in {
        "t": {"bold": 1, "font_size": 14}, "n": {"text_wrap": 1, "valign": "top"}, "h": {"bold": 1, "bg_color": "#1F4E78", "font_color": "white", "text_wrap": 1, "align": "center", "valign": "vcenter", "border": 1}, "s": {}, "i": {"num_format": "#,##0"}, "f1": {"num_format": "#,##0.0"}, "f2": {"num_format": "#,##0.00"},
        "f3": {"num_format": "#,##0.000"}, "f4": {"num_format": "0.0000"}, "p": {"num_format": "0.000%", "bold": 1}, "in": {"bg_color": "#FFF2CC", "border": 1, "num_format": "General"}, "T": {"bold": 1, "top": 1, "num_format": "#,##0"}, "T1": {"bold": 1, "top": 1, "num_format": "#,##0.0"}, "r": {"num_format": "#,##0.0", "bold": 1, "border": 1, "bg_color": "#E2EFDA"}}.items()}
    return b, f


def tractive():
    b, f = book("Tractive force and minimum slope"); s = b.add_worksheet("Tractive force"); s.hide_gridlines(2); s.set_column("A:A", 36); s.set_column("B:J", 15)
    s.write("A1", "Minimum sewer slope from tractive force", f["t"]); s.write("A2", "Nama Water Services, Wastewater Design Guidelines, PAM-GUD-203 Rev. 01, p. 27: S = K x T^1.23 / Q^0.461 (Q in L/s, T in Pa, S in m/m)", f["s"])
    I = [("Persons per property", 4.8, "persons"), ("Wastewater generation", 171, "L/person/day"), ("Average daily flow per plot", "=B4*B5", "L/day", 820.8), ("Coefficient K, for Q in L/s", 0.0055, ""), ("Peltier formula up to", 100, "plots"), ("Peltier formula: constant", 1.5, ""), ("Peltier formula: maximum peak factor", 5, ""), ("Merrimack formula: coefficient", 2.65, ""), ("Merrimack formula: exponent", 0.879, "")]
    s.write("A3", "Inputs (yellow cells can be changed)", b.add_format({"bold": 1, "font_name": "Arial", "font_size": 10}))
    for r, x in enumerate(I, 3):
        s.write(r, 0, x[0], f["s"]); s.write(r, 2, x[2], f["s"])
        if len(x) > 3: s.write_formula(r, 1, x[1], f["r"], x[3])
        else: s.write(r, 1, x[1], f["in"])
    q = 820.8 / 86400; pk = lambda n: n * q * min(5, 1.5 + 1 / math.sqrt(n * q)) if n <= 100 else 2.65 * (n * q * .0864) ** .879 / .0864
    s.write("E3", "Plots needed to clean a DN200 pipe", b.add_format({"bold": 1, "font_name": "Arial", "font_size": 10})); s.write_row("E4", ["Slope", "Tractive force (Pa)", "Peak flow (L/s)", "Plots upstream"], f["h"]); chk = []
    for r, (S, t) in enumerate(((.005, 1), (.005, 1.5)), 5):
        Q = (.0055 * t ** 1.23 / S) ** (1 / .461); n1 = ((-1 + math.sqrt(1 + 6 * Q)) / 3) ** 2 / q; n2 = (Q * .0864 / 2.65) ** (1 / .879) * 1e6 / 820.8; n = math.ceil(n1) if n1 <= 100 else math.ceil(max(n2, 100)); chk.append((t, Q, n))
        s.write(r - 1, 4, S, b.add_format({"bg_color": "#FFF2CC", "border": 1, "num_format": "0.00%", "font_name": "Arial", "font_size": 10})); s.write(r - 1, 5, t, f["in"]); s.write_formula(r - 1, 6, f"=($B$7*F{r}^1.23/E{r})^(1/0.461)", f["r"], Q)
        a = f"((-1+SQRT(1+4*$B$9*G{r}))/(2*$B$9))^2/($B$6/86400)"; s.write_formula(r - 1, 7, f"=ROUNDUP(IF({a}<=$B$8,{a},MAX($B$8,(G{r}*0.0864/$B$11)^(1/$B$12)*1000000/$B$6)),0)", b.add_format({"num_format": "0", "bold": 1, "border": 1, "bg_color": "#E2EFDA", "font_name": "Arial", "font_size": 10}), n)
    H = ["Plots upstream", "Average flow (L/s)", "Peaking formula", "Peak factor", "Peak flow (L/s)", "Minimum slope at 1 Pa", "Minimum slope at 1.5 Pa"]; s.set_row(14, 32); s.write_row("A15", H, f["h"]); N = [1, 2, 5, 10, 20, 30, 40, 50, 75, 100, 108, 150, 200, 300, 400, 500, 750, 1000]; V = {}
    left = b.add_format({"font_name": "Arial", "font_size": 10, "align": "center", "bg_color": "#FFF2CC", "border": 1})
    for r, n in enumerate(N, 16):
        P = pk(n); S = [.0055 * t ** 1.23 / P ** .461 for t in (1, 1.5)]; V[n] = (P, *S); s.write(r - 1, 0, n, left); s.write_formula(r - 1, 1, f"=A{r}*$B$6/86400", f["f4"], n * q); s.write_formula(r - 1, 2, f'=IF(A{r}<=$B$8,"Peltier","Merrimack")', f["s"], "Peltier" if n <= 100 else "Merrimack")
        s.write_formula(r - 1, 3, f'=IF(A{r}<=$B$8,MIN($B$10,$B$9+1/SQRT(B{r})),$B$11*(B{r}*0.0864)^$B$12/(0.0864*B{r}))', f["f2"], P / (n * q)); s.write_formula(r - 1, 4, f"=B{r}*D{r}", f["f3"], P)
        for c, t in ((5, 1), (6, 1.5)): s.write_formula(r - 1, c, f"=$B$7*{t}^1.23/E{r}^0.461", f["p"], S[c - 5])
    s.freeze_panes(15, 1); s.set_landscape(); s.fit_to_pages(1, 1); b.close(); return V, chk


def yearly(b, f, name, note, head, left, data, fm, tot, wide=22):
    s = b.add_worksheet(name); s.write(0, 0, note, f["t"]); s.set_row(2, 30); s.write_row(2, 0, head + [str(y) for y in Y], f["h"]); k = len(head); s.set_column(0, 0, wide); s.set_column(1, k + len(Y), 10.5)
    for r in range(len(left)): s.write_row(r + 3, 0, left[r], f["s"]); s.write_row(r + 3, k, data[r], f[fm])
    if tot: s.write(len(left) + 3, 0, "Total", f["T"]); s.write_row(len(left) + 3, k, data.sum(axis=0), f["T" if fm == "i" else "T1"])
    s.freeze_panes(3, k); s.autofilter(2, 0, len(left) + 2, k + len(Y) - 1)


def settlements():
    b, f = book("Population and flow per settlement, every year"); D = {k: gpd.read_file(os.path.join(L, "1 Boundary and settlements.gpkg"), layer=v) for k, v in (("Modified settlements", "Modified_settlements"), ("Original settlements", "Original_settlements"))}
    for n, d in D.items():
        c = [x for x in d.columns if x != "geometry" and not x.startswith(("Population_2", "Flow_", "Density_2"))] + (["Population_2026"] if "Population_2026" in d else []); d = d.sort_values("Settlement"); s = b.add_worksheet(n)
        s.write(0, 0, n + (", 2026" if "Mod" in n else " (boundaries as received), 2026"), f["t"]); s.set_row(2, 45); s.write_row(2, 0, [x.replace("_", " ").replace("km2", "km²") for x in c], f["h"]); s.set_column(0, 0, 24); s.set_column(1, len(c), 13)
        for j, x in enumerate(c):
            for i, v in enumerate(d[x]): s.write(i + 3, j, v, f["s" if isinstance(v, str) else "f2" if x in ("Area_km2", "Occupancy_rate", "Properties_per_plot") else "i"])
            if x in ("Area_km2", "Existing_plots", "Proposed_plots", "Total_plots", "Properties", "Population_2026", "Population_capacity"): s.write(len(d) + 3, j, d[x].sum(), f["T"])
        s.write(len(d) + 3, 0, "Total", f["T"]); s.freeze_panes(3, 1)
    from report_tables import settlements as rep; _, p, q = rep(); o = sorted(p.index, key=title); lf = [[title(x)] for x in o]
    yearly(b, f, "Population, modified", "Population every year, modified settlements", ["Settlement"], lf, p.loc[o, Y].to_numpy(), "i", 1); yearly(b, f, "Wastewater flow, modified", "Average wastewater flow every year (m³/day), modified settlements, including infiltration and special consumption", ["Settlement"], lf, q.loc[o, Y].to_numpy(), "f1", 1)
    t = gpd.read_file(os.path.join(SEP, "01_Boundaries", "Settlement_boundaries_received.shp")); t["n"] = [title(x) for x in t.NAME_EN]; t = t.sort_values("n"); yearly(b, f, "Population, original", "Population every year, original settlements (as received)", ["Settlement"], [[x] for x in t.n], t[[f"Pop_{y}" for y in Y]].astype(float).to_numpy(), "i", 1); b.close(); print(p[2056].sum(), q[2056].sum())


def plots(k, name, unit, fm):
    p = plots18(["PLOT_NO", "SETTLE", "STATUS", "LANDUSE"] + [f"{k}_{y}" for y in Y]); b, f = book(name, constant_memory=True); left = [list(x) for x in zip(p.PLOT_NO.astype(int).tolist(), [title(x) for x in p.SETTLE], p.STATUS.replace("Future", "Proposed"), p.LANDUSE.replace("Empty (unmetered)", "Vacant"))]
    yearly(b, f, unit, "Wastewater flow per plot, every year (m³/day), at 171 L/person/day; infiltration and special consumption are not included" if k == "Q" else name, ["Plot no", "Settlement", "Status", "Current use"], left, p[[f"{k}_{y}" for y in Y]].round(3).to_numpy(), fm, 0, 10); b.close(); print(name, len(p), p[f"{k}_2056"].sum())


if __name__ == "__main__":
    for a in sys.argv[1:]: r = {"tractive": tractive, "settlements": settlements, "plots_population": lambda: plots("POP", "Population per plot, every year", "Population", "f2"), "plots_flow": lambda: plots("Q", "Wastewater flow per plot, every year", "Flow", "f3")}[a](); r and print(r)
