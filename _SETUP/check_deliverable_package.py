"""Check a deliverable package against the fixed list in DELIVERABLE_PACKAGE.md: every item present, every file opens, nothing internal in names or texts.
   python check_deliverable_package.py <package folder> [--fast]
Exit code 1 if anything fails. Run it on a COPY in another folder, so a link back to the working folder cannot pass."""
import collections, glob, os, re, sqlite3, subprocess, sys, xml.etree.ElementTree as ET, zipfile
from concurrent.futures import ProcessPoolExecutor
import warnings; warnings.filterwarnings("ignore")
SC = ["SC1", "SC2", "SC3", "SC4"]; YR = ["2051", "2056", "2061"]; LIM = 110
NEED = [("0 Contents.pdf", 1), ("1 QGIS/*.qgz", 1), ("1 QGIS/layers/Sewer network/SC[1-4]-20[56]1.gpkg", 8), ("1 QGIS/layers/Sewer network/SC[1-4]-2056.gpkg", 4), ("1 QGIS/layers/Sewer network/Not designed.gpkg", 1),
        ("1 QGIS/layers/4 Flood hazard/*.tif", 5), ("1 QGIS/layers/5 Terrain/*.tif", 1), ("2 Reports/*Concept Design Report*.docx", 1), ("2 Reports/*Concept Design Report*.pdf", 1), ("2 Reports/*Self-cleansing*.docx", 1), ("2 Reports/*Self-cleansing*.pdf", 1), ("2 Reports/*Design Basis Report*.docx", 1), ("2 Reports/*Design Basis Report*.pdf", 1), ("2 Reports/*Guidelines Compared*.docx", 1), ("2 Reports/*Guidelines Compared*.pdf", 1),
        ("3 Presentations/*Workshop*.pptx", 1), ("3 Presentations/*Milestone*.pptx", 1), ("3 Presentations/*Self-cleansing*.pptx", 1), ("4 SewerGEMS model/*.stsw", 1), ("4 SewerGEMS model/*.stsw.sqlite", 1), ("4 SewerGEMS model/*-swrc-gvf.out", 24),
        ("5 KMZ/*SC[1-4]-2056.kmz", 4), ("6 DWG/*SC[1-4]-2056.dwg", 4), ("7 Excel/*BOQ*.xlsx", 1), ("7 Excel/*inancial*.xlsx", 1), ("7 Excel/*ractive*.xlsx", 1), ("7 Excel/*settlement*year*.xlsx", 1), ("7 Excel/Population per plot*.xlsx", 1), ("7 Excel/Wastewater flow per plot*.xlsx", 1),
        ("7 Excel/SewerGEMS tables*/*.xlsx", 12), ("8 Maps/Report maps/*", 48), ("8 Maps/Report figures/*", 30), ("8 Maps/Additional maps/*", 26), ("9 Standards/Nama/1 Guidelines/*GUD-20[123]*", 3), ("9 Standards/Nama/2 Specifications/**/*.pdf", 60), ("9 Standards/Nama/3 Drawings/**/*.pdf", 140), ("9 Standards/Nama/4 GIS and asset register/**/*.*", 20),
        ("9 Standards/Haya/1 Design manuals/*.pdf", 9), ("9 Standards/Haya/**/*.*", 200), ("10 Technical references/**/*Mara*.pdf", 1), ("10 Technical references/**/*NCSI*.pdf", 4)]
LAYERS = {"1 Boundary and settlements": ["Study_area", "Original_settlements", "Modified_settlements"], "2 Plots and meters": ["Plots", "Electricity_meters"], "3 Roads": ["Roads"], "4 Streams and catchments": ["Streams", "Upstream_catchments"], "6 Existing assets": ["Gravity_sewers", "Rising_mains", "Treated_effluent_mains", "Water_mains"], "7 Treatment and treated effluent": ["STP_sites", "TE_network_SC1", "TE_network_SC2", "TE_network_SC3", "TE_network_SC4", "TE_customers"], "8 Identified projects": []}
PIPE = ["Label", "Start_manhole", "End_manhole", "Length_m", "DN_mm", "Slope_pct", "Invert_up_m", "Invert_down_m"]; MANH = ["Label", "Ground_m", "Invert_m", "Depth_m", "Diameter_mm", "Pipes_in", "Drops", "Drop_1_m", "Drop_2_m", "Drop_3_m"]
WORD = re.compile(r"\bW\d{1,2}\b|\bTODO\b|\bTBD\b|\bClaude\b|\bPython\b|\.py\b|\bthe team\b|per the comments|[A-Z]:\\", re.I); NAME = re.compile(r"\b(old|draft|temp|tmp|backup|copy|final2|test|new)\b|\bW\d{1,2}\b|\(\d\)|^~|Thumbs|\.bak$|\.lnk$|\.dwl", re.I)
OWN = ("0 Contents", "7 Excel", "5 KMZ", "1 QGIS", "2 Reports", "3 Presentations")


def opens(a):
    root, rel = a; f = "\\\\?\\" + os.path.join(root, rel); e = os.path.splitext(rel)[1].lower(); bad = []; own = rel.startswith(OWN); txt = ""
    try:
        if os.path.getsize(f) == 0: bad.append("empty file")
        elif e == ".pdf":
            import fitz; d = fitz.open(f); n = len(d); assert n > 0 and not d.needs_pass, "no pages or locked"; d[n - 1].get_text(); txt = " ".join(p.get_text() for p in d) if own else ""
        elif e in (".docx", ".pptx"):
            z = zipfile.ZipFile(f); assert z.testzip() is None; N = z.namelist()
            if own:
                X = " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"</(w|a):p>", " ", z.read(n).decode("utf8", "ignore"))) for n in N if re.match(r"(word/(document|footnotes|header\d*|footer\d*)|ppt/slides/slide\d+|ppt/notesSlides/\w+)\.xml", n)); txt = X; b = z.read("word/document.xml").decode("utf8", "ignore") if e == ".docx" else ""
                if "<w:ins " in b or "<w:del " in b: bad.append("tracked changes inside")
                if any(re.search("comment", n) and b"<w:comment " in z.read(n) or n.startswith("ppt/comments") for n in N): bad.append("comments inside")
        elif e in (".xlsx", ".xlsm"):
            import openpyxl; z = zipfile.ZipFile(f); assert z.testzip() is None
            if own:
                if any("externalLink" in n for n in z.namelist()): bad.append("links to another workbook")
                b = openpyxl.load_workbook(f, read_only=True, data_only=True); g = openpyxl.load_workbook(f, read_only=True) if os.path.getsize(f) < 1e6 else None
                for s in b:
                    if s.sheet_state != "visible": bad.append("hidden sheet " + s.title)
                    V = list(s.iter_rows(values_only=True)) if os.path.getsize(f) < 1e6 else list(s.iter_rows(values_only=True, max_row=40)); T = [str(v) for r in V for v in r if isinstance(v, str)]; txt += " ".join(T); er = [t for t in T if re.match(r"#(REF|N/A|VALUE|DIV|NAME|NUM)", t)]
                    if er: bad.append(f"{len(er)} error cells in {s.title}")
                    if g: F = sum(1 for r, w in zip(g[s.title].iter_rows(values_only=True), V) for a, v in zip(r, w) if isinstance(a, str) and a.startswith("=") and v is None); F and bad.append(f"{F} formulas without a value in {s.title}")
        elif e == ".kmz":
            z = zipfile.ZipFile(f); k = z.read("doc.kml"); r = ET.fromstring(k); n = k.count(b"<Placemark"); assert n > 39000, n; b"Delivers to</td><td><b>STP<" in k and bad.append("a station delivers to an unnamed STP"); txt = re.sub(r"<[^>]+>", " ", k.decode())[:2000000]
        elif e == ".gpkg":
            c = sqlite3.connect(f"file:{os.path.join(root, rel)}?mode=ro", uri=True); T = [r[0] for r in c.execute("select table_name from gpkg_contents")]; assert T
            for t in T:
                n = c.execute(f'select count(*) from "{t}"').fetchone()[0]; n == 0 and bad.append("no rows in " + t); C = [r[1] for r in c.execute(f'pragma table_info("{t}")')]; txt += " ".join(C) + " "
                for x in C:
                    ty = [r[2] for r in c.execute(f'pragma table_info("{t}")') if r[1] == x][0].upper()
                    if ty.startswith("TEXT") and n: txt += " ".join(str(v[0]) for v in c.execute(f'select distinct "{x}" from "{t}" limit 300')) + " "
                    if n and not x.lower().startswith(("fid", "geom")) and c.execute(f'select count("{x}") from "{t}"').fetchone()[0] == 0: bad.append(f"column {t}.{x} is empty")
            b = os.path.basename(rel)[:-5]; miss = [l for l in LAYERS.get(b, []) if l.lower() not in [t.lower() for t in T]]; miss and bad.append(f"layers missing {miss}")
            if re.match(r"SC\d-20", b):
                for t, K in (("pipes", PIPE), ("manholes", MANH)): C = [r[1] for r in c.execute(f'pragma table_info("{t}")')]; m = [k for k in K if k not in C]; m and bad.append(f"{t} without {m}")
        elif e == ".sqlite": c = sqlite3.connect(f"file:{os.path.join(root, rel)}?mode=ro&immutable=1", uri=True); assert c.execute("select count(*) from sqlite_master").fetchone()[0] > 100
        elif e in (".png", ".jpg", ".jpeg"): from PIL import Image; im = Image.open(f); im.load(); min(im.size) < 300 and not rel.startswith("9 ") and bad.append(f"small picture {im.size}")
        elif e == ".tif": h = open(f, "rb").read(4); assert h[:2] in (b"II", b"MM")
        elif e == ".dwg": assert open(f, "rb").read(4) == b"AC10"
        elif e == ".zip" or e == ".qgz": assert zipfile.ZipFile(f).testzip() is None
        if e == ".qgz":
            z = zipfile.ZipFile(f); x = z.read([n for n in z.namelist() if n.endswith(".qgs")][0]).decode(); P = [p for p in re.findall(r'(?<![A-Za-z])[A-Za-z]:[/\\][^"<|]{0,60}|\\\\\\\\\w[^"<|]{0,40}|\.\./[^"<|]{0,60}', x) if not re.match(r"[a-z]://", p)]; P and bad.append(f"paths outside the package {P[:3]}")
            txt = " ".join(re.findall(r'(?:name|alias|label|title)="([^"]+)"', x))
        if rel.startswith(("5 ", "7 ", "1 QGIS\\layers\\Sewer")) and re.search("STP-5|dwelling", txt): bad.append("STP-5 or dwelling: the second plant is STP-3 in the report, the agreed word is property")
        if own and txt: w = collections.Counter(m.group(0) for m in WORD.finditer(txt)); w and bad.append(f"internal words {dict(w.most_common(6))}")
    except Exception as x: bad.append(f"does not open: {type(x).__name__} {x}"[:200])
    if NAME.search(os.path.basename(rel)) and rel.startswith(tuple("0123456789")) and not rel.startswith("9 "): bad.append("file name")
    if len(rel) > LIM: bad.append(f"path of {len(rel)} characters")
    return rel, bad


def totals(a):
    """one design: pipe count, length and flow the same in QGIS and in the SewerGEMS tables, pipe count in the KMZ"""
    root, c = a; import openpyxl; q = sqlite3.connect(f"file:{root}/1 QGIS/layers/Sewer network/{c}.gpkg?mode=ro", uri=True); y = c[-4:]
    n, L, Q = q.execute(f"select count(*), sum(Length_m), sum(Flow_{y}_Ls) from pipes").fetchone(); b = openpyxl.load_workbook(glob.glob(f"{root}/7 Excel/SewerGEMS tables*/{c}*.xlsx")[0], read_only=True, data_only=True); best = None
    for s in b:
        if not re.search("pipe|conduit", s.title, re.I) or not re.search(y + "|design", s.title, re.I): continue
        R = s.iter_rows(values_only=True); H = None
        for r in R:
            if r and any(str(v).startswith("Length") for v in r) and any(str(v).startswith("Label") for v in r): H = [str(v) for v in r]; break
        if not H: continue
        i = next(k for k, v in enumerate(H) if v.startswith("Length")); j = next((k for k, v in enumerate(H) if v.startswith("Flow")), None); V = [(r[i], r[j]) for r in R if r and isinstance(r[i], (int, float))]; best = (s.title, len(V), sum(v[0] for v in V), sum(v[1] or 0 for v in V)); break
    m = q.execute("select count(*), sum(Drops) from manholes").fetchone(); d = q.execute("select count(Drop_at_end_m) from pipes").fetchone()[0]; ok = best and best[1] == n and abs(best[2] - L) < 1 and abs(best[3] - Q) < 1 and d == m[1]
    k = glob.glob(f"{root}/5 KMZ/*{c}.kmz"); K = zipfile.ZipFile(k[0]).read("doc.kml").decode().count("<LineString>") if k else None
    return c, bool(ok) and (K is None or K >= n), f"QGIS {n} pipes {L / 1000:.2f} km {Q:.0f} L/s; Excel {best}; drops {d}/{m[1]}; KMZ lines {K}"


if __name__ == "__main__":
    root = os.path.abspath(sys.argv[1]).rstrip("\\/"); fail = 0
    for pat, n in NEED:
        k = len([f for f in glob.glob(os.path.join(glob.escape(root), pat), recursive=True) if os.path.isfile(f)]); k < n and (print(f"MISSING  {pat}: {k} of {n}"), globals().__setitem__("fail", fail + 1))
    U = "\\\\?\\" + root; F = [os.path.relpath(os.path.join(a, f), U) for a, _, X in os.walk(U) for f in X]; F.sort(key=lambda r: -os.path.getsize(os.path.join(U, r)))
    empty = [os.path.relpath(a, U) for a, D, X in os.walk(U) if not D and not X]; empty and print("EMPTY FOLDERS", empty); fail += len(empty)
    with ProcessPoolExecutor(8) as e:
        for r, b in e.map(opens, [(root, r) for r in F], chunksize=2):
            if b: fail += 1; print("FAIL ", r, "|", "; ".join(b))
        for c, ok, s in e.map(totals, [(root, f"{s}-{y}") for s in SC for y in YR] if "--fast" not in sys.argv else []): fail += not ok; print("same " if ok else "DIFF ", c, s)
    print(f"{len(F)} files, {sum(os.path.getsize(os.path.join(U, r)) for r in F) / 1e9:.2f} GB, {fail} problems"); sys.exit(bool(fail))
