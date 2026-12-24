"""W24 gate: every cell of every sheet but Checks of the client's workbooks, as Excel displays it, against the text SewerGEMS shows (job 130).
Reads the finished xlsx itself (values, number formats), not the script that wrote it. Usage: python check_tables.py [folder with the workbooks]; exit 1 on any difference"""
import os, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
from xml.sax.saxutils import unescape
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.join(W, "results", "final_0.75pc_SC1-SC4"); T = os.environ.get("W24_TABLES", r"D:\VBOX\bridge\out\w24\tables_r3")
Q = [Decimal(1).scaleb(-k) for k in range(10)]


def shown(v, k):
    """a number under the format #,##0.000 with k decimals: Excel keeps 15 significant digits and rounds halves away from zero"""
    return f"{Decimal(format(float(v), '.15g')).quantize(Q[k], ROUND_HALF_UP):,}"


def one(a):
    c, f = a; z = zipfile.ZipFile(f); rd = lambda n: z.read(n).decode("utf-8")
    ss = [unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", x)), {"&quot;": '"'}) for x in re.findall(r"<si>(.*?)</si>", rd("xl/sharedStrings.xml"), re.S)]
    st = rd("xl/styles.xml"); nf = dict(re.findall(r'<numFmt numFmtId="(\d+)" formatCode="([^"]+)"', st)); nf.update({"3": "#,##0", "4": "#,##0.00", "0": "General", "1": "0", "2": "0.00"})
    xf = [nf.get(x, x) for x in re.findall(r'<xf numFmtId="(\d+)"', st[st.index("<cellXfs"):])]; names = re.findall(r'<sheet name="([^"]+)"', rd("xl/workbook.xml")); n = bad = seen = 0; ex = []
    for i, nm in enumerate(names, 1):
        if nm == "Checks": continue      # formulas; their values are read through Excel (excel_check.ps1)
        kind, scen = nm.split(" ", 1); fn = {"Not designed pipes": "not_designed_conduits", "Not designed manholes": "not_designed_manholes"}.get(nm) or f"{c}{'-2031_analysis' if '2031' in scen else '_design'}_{kind.lower()}"
        t = [l.rstrip("\n").split("\t") for l in open(os.path.join(T, fn + ".tsv"), encoding="utf-8")]; seen += 1
        head = ["ID", "Label"] + [(lambda p: f"{p[0]} ({p[1]})" if p[2] and p[1] else p[0])(h.split("~")) for h in t[0][3::2]]; want = {r[0]: [r[0], r[1]] + r[3::2] for r in t[1:]}; got = 0
        for ri, row in enumerate(re.finditer(r"<row [^>]*?(?:/>|>(.*?)</row>)", rd(f"xl/worksheets/sheet{i}.xml"), re.S)):
            cells, raw = [], []
            for s, ty, v in re.findall(r'<c r="[A-Z]+\d+"(?: s="(\d+)")?(?: t="(\w+)")?>(?:<v>([^<]*)</v>)?</c>', row.group(1) or ""):
                raw.append(None if ty == "s" else v)
                if ty == "s": cells.append(ss[int(v)])
                else: fc = xf[int(s)] if s else "General"; cells.append(shown(v, len(fc.split(".")[1]) if "." in fc else 0) if fc.startswith("#,##0") else v)
            if ri == 0:
                if cells != head: bad += 1; ex.append((nm, "headers", cells, head))
                continue
            w = want.get(cells[0]); got += 1; n += len(cells)
            if w is None or len(w) != len(cells): bad += 1; ex.append((nm, cells[:3], "row")); continue
            for h, g, x, v in zip(head, cells, w, raw):      # the text shown, and the number behind it
                if g != x or (v is not None and float(v) != float(x.replace(",", ""))): bad += 1; len(ex) < 6 and ex.append((nm, cells[1], h, g, x))
        if got != len(want): bad += 1; ex.append((nm, got, len(want), "rows"))
    if seen != 8 or len(names) != 9: bad += 1; ex.append(("sheets", names))      # six scenario tables, two of the sewers not designed, and Checks
    return c, n, bad, ex[:6]


if __name__ == "__main__":
    D = sys.argv[1] if len(sys.argv) > 1 else None; J = []
    for s in (1, 2, 3, 4):
        for y in (2051, 2056, 2061):
            c = f"SC{s}-{y}"; f = os.path.join(D or os.path.join(R, c, "client"), f"{c}_SewerGEMS_tables.xlsx"); J.append((c, f)) if os.path.exists(f) else None
    with ProcessPoolExecutor(6) as p: out = list(p.map(one, J))
    for c, n, b, ex in out: print(f"{c}: {n:,} cells compared, {b} different", *ex, sep="\n    " if ex else "")
    ok = len(out) == 12 and not any(o[2] for o in out); print("TABLES", "PASSED" if ok else "NOT PASSED", f"{len(out)} workbooks, {sum(o[1] for o in out):,} cells"); sys.exit(0 if ok else 1)
