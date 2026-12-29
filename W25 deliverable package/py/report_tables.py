"""The settlement and cost tables of the issued concept report, read from its Word file and checked against their own totals -> work/report_settlements.csv, work/report_costs.json"""
import json, os, re
import docx, pandas as pd
from docx.table import Table
from docx.text.paragraph import Paragraph
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = docx.Document(os.path.join(W, "work", "src", "report.docx")); num = lambda s: float(re.sub(r"[^\d.\-]", "", s) or 0)
T, cap = [], ""
for el in D.element.body.iterchildren():
    if el.tag.endswith("}p"): t = Paragraph(el, D).text.strip(); cap = t if t.lower().startswith("table") else (cap if not t else (cap if len(t) < 4 else ""))
    elif el.tag.endswith("}tbl"):
        t = Table(el, D); T.append((cap, [[c.text.strip().replace("\n", " ") for c in r.cells] for r in t.rows]))
def find(k): r = [x for x in T if k.lower() in x[0].lower()]; assert r, k; return r



def settlements():
    """Settlement values exactly as issued: plots, properties, capacity, year full; population and flow of every year from the report's own workbook, checked against its five-year tables."""
    import openpyxl
    has = lambda *k: next(r for c, r in T if len(r) > 26 and all(any(x in str(q) for q in r[:2]) for x in k)); K = lambda s: s.strip().upper()
    P = {K(r[0]): r for r in has("Existing", "Future", "Agricultural")[2:]}; Q = {K(r[0]): r for r in has("Total Population Capacity")[1:]}
    yr = {}
    for r in next(r for c, r in T if "Saturation Year" in str(r[0]) and len(r[0]) == 4)[1:]: yr.update({K(r[0]): r[1], K(r[2]): r[3]})
    d = pd.DataFrame([{"key": k, "Existing_plots": num(P[k][7]), "Total_plots": num(P[k][15 + (len(P[k]) - 16)]), "Properties": num(Q[k][1]), "Properties_per_plot": num(Q[k][3]), "Population_capacity": num(Q[k][6]), "Year_full": yr[k].replace("Not Fully Occupied", "After 2096")} for k in P if k in yr]).set_index("key")
    d["Proposed_plots"] = d.Total_plots - d.Existing_plots; g = P["GRAND TOTAL"]; t = Q["TOTAL"]
    assert len(d) == 25 and d.Existing_plots.sum() == num(g[7]) == 16752 and d.Total_plots.sum() == num(g[-1]) == 71396 and d.Properties.sum() == num(t[1]) and abs(d.Population_capacity.sum() - num(t[6])) < 15, d.sum(numeric_only=True)
    b = openpyxl.load_workbook(os.path.join(W, "work", "src", "team_pop.xlsx"), data_only=True); Y = {}
    for n, sh, cap in (("Population", "Average", "Settlements Population Forecast (Capita)"), ("Flow", "WW Generation", "Wastewater Flow Projection by Settlement")):
        R = list(b[sh].iter_rows(values_only=True)); y = pd.DataFrame([r[1:76] for r in R[1:] if r[0]], index=[K(r[0]) for r in R[1:] if r[0]], columns=[int(x) for x in R[0][1:76]]).astype(float); I = next(r for c, r in T if cap in c); bad = 0
        for r in I[1:]:
            for h, v in zip(I[0][1:], r[1:]): bad += abs(y.loc[K(r[0]), int(h)] - num(v)) > 0.51
        assert not bad, (n, bad); Y[n] = y.loc[d.index]
    return d, Y["Population"], Y["Flow"]


if __name__ == "__main__":
    d, p, q = settlements(); print(d.to_string()); print(p.sum()[[2026, 2056]].round(1).tolist(), q.sum()[[2026, 2031, 2056]].round(1).tolist())
