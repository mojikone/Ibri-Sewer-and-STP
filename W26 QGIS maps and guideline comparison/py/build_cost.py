"""BOQ and financial workbooks, holding the values of the issued concept report. Nothing is re-priced here: every amount is checked against the report's own tables.
python build_cost.py -> OUTPUT/7 Excel/BOQ and capital cost.xlsx, Financial comparison.xlsx"""
import copy, os, re
import openpyxl, xlsxwriter
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter as CL
from report_tables import T, num
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(W, "OUTPUT", "7 Excel")
SRC = os.path.join(os.path.dirname(W), "W21 self-cleansing and depth-controlled design", "deliverables", "Ibri_Meeting_Package_2026-12-20", "02 Concept design report", "Excel", "Ibri_Sewer_BOQ_and_Network_Cost_SC1-SC4.xlsx")
SC = ["SC1", "SC2", "SC3", "SC4"]; YR = ["2051", "2056", "2061"]; NM = {"SC1": "SC1: STP-1", "SC2": "SC2: STP-2", "SC3": "SC3: STP-1 and STP-3", "SC4": "SC4: STP-2 and STP-3"}
def tab(*k): r = [t for c, t in T if all(x.lower() in (c + " " + " ".join(t[0])).lower() for x in k)]; assert len(r) >= 1, k; return r[0]
CAP = {y: tab(f"Options Components CAPEX – (Design Year {y})") for y in YR}; OPX = tab("Operation Components Cumulative"); TOT = tab("Total CAPEX and Cumulative OPEX"); UNIT = [t for c, t in T if c.startswith("Table -- Comparison of Unit Costs")][0]; INF = tab("Projected Inflows"); PHA = tab("STP Phasing"); TE = [t for c, t in T if "TE Network Pipes" in c]
RT = {num(r[k]): num(r[k + 1]) for r in tab("Rising and TE Pipe Unit Rates")[1:] for k in (0, 2)}; key = lambda s: s.replace(" ", "")
cap = {(key(r[0]), y, r[1]): [num(x) for x in r[2:6]] for y in YR for r in CAP[y][1:]}; capT = {(key(r[0]), y): num(r[6]) for y in YR for r in CAP[y][1:]}
opx = {(key(r[0]), y, r[1]): num(r[2 + i]) for r in OPX[1:] for i, y in enumerate(YR)}; tot = {(s, r[0], r[1]): num(r[2 + i]) for r in TOT[1:] for i, s in enumerate(SC)}
ITEM = [("Sewer Pipe", "Gravity sewers"), ("Manholes", "Manholes"), ("BPS/LS", "Pumping and lift stations"), ("Rising Mains", "Force mains"), ("TE Mains", "Treated effluent mains"), ("STP", "Treatment plants")]; OP = [("Maintenance & Operation", "Maintenance and operation"), ("Power", "Power"), ("Plot Rent", "Plot rent"), ("Staff", "Staff"), ("Chemicals", "Chemicals")]


def check():
    for s in SC:
        for y in YR:
            a = sum(sum(cap[s, y, i]) for i, _ in ITEM); assert abs(a - capT[s, y]) < 0.31 and capT[s, y] == tot[s, y, "CAPEX"], (s, y, a, capT[s, y])
            b = sum(opx[s, y, i] for i, _ in OP); assert abs(b - tot[s, y, "OPEX"]) < 0.21, (s, y, b); assert abs(tot[s, y, "CAPEX"] + tot[s, y, "OPEX"] - tot[s, y, "TOTAL"]) < 0.11, (s, y)


def boq():
    b = openpyxl.load_workbook(SRC)
    for s in b:
        for r in s.iter_rows():
            for c in r:
                if isinstance(c.value, str) and not c.value.startswith("="): c.value = c.value.replace("STP-5", "STP-3")
    r = b["Read me"]; r["A1"] = "Ibri sewer network, scenarios SC1 to SC4: bill of quantities and capital cost"; r["A2"] = "Quantities and amounts are those of the Concept Design Report, December 2026."
    r["A16"] = "Sewers and manholes by size and 0.5 m depth band, force mains by diameter, stations by installed power (up to 10 kW 25,000 OMR/kW; over 10 kW and plant inlet stations 5,000 OMR/kW): the unit rates of the Concept Design Report, section 8.3."
    r["A19"] = "Sheet H gives the capital cost of the whole system as in Tables 8-9 to 8-12 of the report, with the treatment plants and the treated effluent mains."; r["A21"] = "House connections, road and wadi crossings, excavation and backfill volumes, and reinstatement: quantities follow the topographic survey."; r["A22"] = None
    for a in ("A2", "A19"): r[a].font = copy.copy(r["A16"].font); r[a].alignment = copy.copy(r["A16"].alignment)
    f = b["F Network cost"]; f["A1"] = "Network capital cost, OMR"; f["A2"] = "Amount = rate x quantity (formulas)."; H = f["A4"]; bold = Font(bold=True, size=10, name=H.font.name)
    def head(s, row, v):
        for i, x in enumerate(v, 1): c = s.cell(row, i, x); c.font, c.fill, c.border = copy.copy(H.font), copy.copy(H.fill), copy.copy(H.border); c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    def sheet(name, title, note, w):
        i = b.sheetnames.index(name) if name in b.sheetnames else len(b.sheetnames)
        if name in b.sheetnames: del b[name]
        s = b.create_sheet(name, i); s["A1"] = title; s["A1"].font = Font(bold=True, size=13); s["A2"] = note; s["A2"].font = Font(size=10); s.sheet_view.showGridLines = False
        for k, x in enumerate(w, 1): s.column_dimensions[CL(k)].width = x
        return s
    s = sheet("E Treatment plants", "Bill E: treatment plants", "Projected inflow to each plant (m³/day) and capacity built in modules.", [12, 12] + [13] * 8); head(s, 4, ["Scenario", "Plant"] + [f"{y}, m³/day" for y in INF[0][1:]]); k = 5; sc = None
    for x in INF[1:]:
        if x[0].startswith("SC"): sc = key(x[0]); continue
        s.cell(k, 1, sc); s.cell(k, 2, x[0])
        for j, v in enumerate(x[1:], 3): s.cell(k, j, num(v)).number_format = "#,##0"
        k += 1
    k += 1; head(s, k, ["Scenario", "Plant", "Module, m³/day", "Modules in 2026", "Capacity in 2026, m³/day", "Added by 2036", "Added by 2046", "Added by 2056", "Modules in total", "Final capacity, m³/day"]); s.row_dimensions[k].height = 42
    for x in PHA[1:]:
        k += 1; a = re.findall(r"By (\d+): \+(\d+)", x[5]); assert [q[0] for q in a] == ["2036", "2046", "2056"] and num(x[3]) + sum(int(q[1]) for q in a) == num(x[6]) and num(x[6]) * num(x[2]) == num(x[7])
        for j, v in enumerate([key(x[0]), x[1], num(x[2]), num(x[3]), num(x[4]), *[int(q[1]) for q in a], num(x[6]), num(x[7])], 1): s.cell(k, j, v).number_format = "#,##0"
    s = sheet("G Treated effluent mains", "Bill G: treated effluent mains", "Length in metres by nominal diameter. The network is the same for the three design years.", [16, 14] + [22] * 4); head(s, 4, ["Diameter, mm", "Rate, OMR/m"] + [NM[x] for x in SC]); q = [{num(r[0]): num(r[1]) for r in t[1:-1]} for t in TE]; D = sorted(set().union(*q)); assert len(q) == 4
    for i, d in enumerate(D, 5):
        s.cell(i, 1, int(d)); s.cell(i, 2, RT[d]).number_format = "#,##0"
        for j in range(4): s.cell(i, 3 + j, q[j].get(d, 0)).number_format = "#,##0;;-"
    e = 5 + len(D); s.cell(e, 1, "Total").font = bold
    for j in range(4): c = s.cell(e, 3 + j, f"=SUM({CL(3 + j)}5:{CL(3 + j)}{e - 1})"); c.number_format = "#,##0"; c.font = bold; assert abs(sum(q[j].values()) - num(TE[j][-1][1])) < 3
    s = sheet("H Capital cost", "Capital cost of the whole system, OMR million", "As in Tables 8-9 to 8-12 of the Concept Design Report. Treatment plant phases of 2036, 2046 and 2056 are escalated at 5 % a year.", [34] + [13] * 12); head(s, 4, ["Item"] + [f"{x} designed for {y}" for x in SC for y in YR]); s.row_dimensions[4].height = 42; k = 5
    rows = [(t, lambda x, y, i=i: sum(cap[x, y, i])) for i, t in ITEM[:-1]] + [(f"Treatment plants, {p}", lambda x, y, j=j: cap[x, y, "STP"][j]) for j, p in enumerate(("2026", "2036", "2046", "2056"))]
    for t, g in rows:
        s.cell(k, 1, t)
        for j, (x, y) in enumerate([(x, y) for x in SC for y in YR], 2): s.cell(k, j, g(x, y)).number_format = "#,##0.0;;-"
        k += 1
    s.cell(k, 1, "Total").font = bold
    for j, (x, y) in enumerate([(x, y) for x in SC for y in YR], 2): c = s.cell(k, j, capT[x, y]); c.number_format = "#,##0.0"; c.font = bold
    for n, a in (("G Treated effluent mains", "C5"), ("H Capital cost", "B5"), ("E Treatment plants", "C5")): b[n].freeze_panes = a
    for s in b:
        s.page_setup.orientation = "landscape"; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True); s.sheet_view.tabSelected = False
    b.active = 0; b.properties.creator = "Renardet"; b.properties.title = "BOQ and capital cost"; b.save(os.path.join(OUT, "BOQ and capital cost.xlsx"))


def financial():
    b = xlsxwriter.Workbook(os.path.join(OUT, "Financial comparison.xlsx")); F = lambda **k: b.add_format({"font_name": "Arial", "font_size": 10, **k}); t, h, n, d1, B, d2, m = F(bold=1, font_size=14), F(bold=1, bg_color="#1F4E78", font_color="white", border=1, text_wrap=1, align="center", valign="vcenter"), F(), F(num_format="#,##0.0;;-"), F(num_format="#,##0.0", bold=1, top=1), F(num_format="0.00", bold=1), F(num_format="#,##0")
    s = b.add_worksheet("Summary"); s.hide_gridlines(2); s.set_column("A:A", 40); s.set_column("B:M", 11.5); s.write("A1", "Capital and operating cost of the four scenarios, OMR million", t); s.write("A2", "Values of the Concept Design Report, December 2026, chapter 8. Costs escalated at 5 % a year from 2026 prices; operating cost is cumulative from 2026 to the design year.", n)
    cols = [(x, y) for y in YR for x in SC]; s.set_row(3, 30); s.write_row(3, 0, ["Item"] + [f"{x}, {y}" for x, y in cols], h); U = {r[0]: [num(r[i]) for i in (9, 10, 11, 12)] for r in UNIT[2:]}; V = {r[0]: num(r[8]) for r in UNIT[2:]}
    for r, (lab, k, f) in enumerate((("Capital cost", "CAPEX", d1), ("Operating cost, cumulative", "OPEX", d1), ("Total", "TOTAL", B)), 4): s.write(r, 0, lab, n if k != "TOTAL" else B); [s.write(r, 1 + j, tot[x, y, k], f) for j, (x, y) in enumerate(cols)]
    s.write(7, 0, "Wastewater from 2026 to the design year, m³/day summed over the years", n); [s.write(7, 1 + j, V[y], m) for j, (x, y) in enumerate(cols)]; s.write(8, 0, "Unit cost, OMR/m³", F(bold=1)); [s.write(8, 1 + j, U[y][SC.index(x)], d2) for j, (x, y) in enumerate(cols)]; s.set_column("A:A", 62)
    for (x, y) in cols: assert abs(tot[x, y, "TOTAL"] * 1e6 / V[y] / 365 - U[y][SC.index(x)]) < 0.0065, (x, y)
    for i, y in enumerate(YR):
        c = b.add_chart({"type": "column", "subtype": "stacked"}); a = 1 + 4 * i
        for r, col in ((4, "#1F4E78"), (5, "#F4A259")): c.add_series({"name": ["Summary", r, 0], "categories": ["Summary", 3, a, 3, a + 3], "values": ["Summary", r, a, r, a + 3], "fill": {"color": col}, "gap": 60, "data_labels": {"value": True, "num_format": "0.0", "font": {"color": "white" if r == 4 else "black", "size": 9}}})
        c.set_title({"name": f"Design year {y}, OMR million", "name_font": {"size": 11}}); c.set_legend({"position": "bottom"}); c.set_y_axis({"min": 0, "max": 600, "major_gridlines": {"visible": True, "line": {"color": "#D9D9D9"}}}); c.set_size({"width": 430, "height": 320}); s.insert_chart(10, 0, c, {"x_offset": 5 + 440 * i, "y_offset": 5})
    s.set_landscape(); s.fit_to_pages(1, 1)
    s = b.add_worksheet("Capital cost"); s.hide_gridlines(2); s.set_column("A:A", 14); s.set_column("B:B", 28); s.set_column("C:G", 14); s.write("A1", "Capital cost by component and year of construction, OMR million", t); k = 2
    for y in YR:
        s.write(k, 0, f"Designed for {y}", F(bold=1)); s.write_row(k + 1, 0, ["Scenario", "Component", "2026", "2036", "2046", "2056", "Total"], h); k += 2
        for x in SC:
            for i, lab in ITEM: s.write(k, 0, x, n); s.write(k, 1, lab, n); s.write_row(k, 2, cap[x, y, i], d1); s.write(k, 6, round(sum(cap[x, y, i]), 1), d1); k += 1
            s.write_row(k, 0, [x, "Total", "", "", "", ""], B); s.write(k, 6, capT[x, y], B); k += 1
        k += 1
    s = b.add_worksheet("Operating cost"); s.hide_gridlines(2); s.set_column("A:A", 14); s.set_column("B:B", 28); s.set_column("C:E", 16); s.write("A1", "Operating cost by component, cumulative from 2026, OMR million", t); s.write_row(2, 0, ["Scenario", "Component", "To 2051", "To 2056", "To 2061"], h); k = 3
    for x in SC:
        for i, lab in OP: s.write(k, 0, x, n); s.write(k, 1, lab, n); s.write_row(k, 2, [opx[x, y, i] for y in YR], d1); k += 1
        s.write_row(k, 0, [x, "Total"], B); s.write_row(k, 2, [tot[x, y, "OPEX"] for y in YR], B); k += 1
    s = b.add_worksheet("Unit rates"); s.hide_gridlines(2); s.set_column("A:D", 26); s.write("A1", "Unit rates of the report", t); k = 2
    for name in ("Sewer Pipe Unit Rates", "Manholes Unit Rates", "Rising and TE Pipe Unit Rates", "BPSs and Lift Stations Unit Rates", "STPs Unit Rates", "Chemicals Unit Rates"):
        r = tab(name); s.write(k, 0, name.replace("BPSs", "Pumping").replace("TE", "treated effluent").replace("STPs", "Treatment plant").replace("Unit Rates", "unit rates").replace("Manholes", "Manhole"), F(bold=1)); s.set_row(k + 1, 40); s.write_row(k + 1, 0, r[0], h); k += 2
        for x in r[1:]:
            for j, v in enumerate(x): s.write(k, j, num(v) if re.fullmatch(r"[\d,.]+", v) else v, F(align="left", num_format="#,##0.##" if "." in v and num(v) % 1 else "#,##0"))
            k += 1
        k += 1
    b.set_properties({"title": "Financial comparison", "author": "Renardet"}); b.close()


if __name__ == "__main__": check(); boq(); financial(); print("ok", tot["SC1", "2056", "TOTAL"], capT["SC1", "2056"])
