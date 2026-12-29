"""Every figure of the issued concept report, taken from its Word file at full resolution and named by its figure number -> OUTPUT/8 Maps/Report figures"""
import io, os, re, shutil
import docx, fitz
from PIL import Image
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(W, "OUTPUT", "8 Maps", "Report figures")
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}blip"; R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"; V = "{urn:schemas-microsoft-com:vml}imagedata"; C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}chart"; WP = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"; WT = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"


def captions():      # number, title and page of every figure, from the PDF
    F = []
    for i, p in enumerate(fitz.open(os.path.join(W, "work", "src", "report.pdf"))):
        for m in re.finditer(r"^\s*(Figure (?:\d+-\s*\d+|ES \d+))\s*-?\s*(.*)$", p.get_text(), re.M):
            if "....." not in m[0] and i > 14: F.append((re.sub(r"\s", "", m[1]).replace("Figure", ""), re.sub(r"\s+", " ", m[2]).strip(" .-"), i))
    return F


def images():      # pictures and captions of the Word file in reading order
    d = docx.Document(os.path.join(W, "work", "src", "report.docx")); out = []; pend = []
    PS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pStyle"; VAL = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val"
    for p in d.element.body.iter(WP):
        st = next((x.get(VAL) for x in p.iter(PS)), "") or ""
        if "TableofFigures" in st or st.lower().startswith("toc"): continue
        for e in p.iter(A, V, C):
            rid = e.get(R + "embed") or e.get(R + "id")
            if rid: pend.append((e.tag.split("}")[1], d.part.related_parts[rid]))
        t = "".join(x.text or "" for x in p.iter(WT)).strip()
        if re.match(r"Figure\b", t) and st.lower().startswith("caption"): out.append((t, pend)); pend = []
        elif t and len(t) > 60: pend = []
    return out


def name(n, t):
    a, b = n.split("-") if "-" in n else ("ES", n[2:]); t = t.replace("SC 1", "SC1").replace("SC 2", "SC2").replace("SC 3", "SC3").replace("SC 4", "SC4").replace("Scenario ", "").replace("- ", ", ").replace(" – ", ", ")
    t = t.replace(", in order of distance from the existing STP", "").replace(" within the Project area, constructed and proposed", ", constructed and proposed")      # keeps the path short
    t = re.sub(r"\(Flow (\d+)\)", r", design year \1", t); t = re.sub(r"\((MAFWR|NWS|Placed|NASA)[^)]*\)?", "", t); return re.sub(r"\s+", " ", f"Figure {a}-{int(b):02d} " + re.sub(r'[\\/:*?"<>|]', "", t)).replace(" ,", ",").strip(" .,")


MAPS = re.compile(r"^(1-(1|2|4|8|9|10|11|12)|2-(4|5|7)|4-3|5-(1|2)|6-1|7-1)$"); NOT = re.compile("Schematic|Comparison|Pilot")
if __name__ == "__main__":
    F, I = captions(), images(); assert len(F) == len(I) == 80, (len(F), len(I)); key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower()); shutil.rmtree(os.path.dirname(OUT) + "/Report maps", ignore_errors=True); shutil.rmtree(os.path.dirname(OUT) + "/Report figures and charts", ignore_errors=True); pdf = fitz.open(os.path.join(W, "work", "src", "report.pdf")); small = []
    for (n, t, pg), (c, P) in zip(F, I):
        assert key(t)[:40] in key(c), (t, c); m = bool(MAPS.match(n) or (n.startswith("7-") and re.search("Layout|Self Cleansing", t))); d = os.path.join(os.path.dirname(OUT), "Report maps" if m else "Report figures and charts"); os.makedirs(d, exist_ok=True); f = os.path.join(d, name(n, t))
        P = [q for q in P if q[0] != "chart"]
        if not P:      # native chart: taken from the page of the PDF
            p = pdf[pg]; y = p.search_for("Figure " + n)[0].y0; r = [x for x in p.get_drawings() if x["rect"].y1 < y]; box = fitz.Rect(60, min(x["rect"].y0 for x in r if x["rect"].height > 5 and x["rect"].y0 > 90), p.rect.width - 60, y - 2); p.get_pixmap(dpi=300, clip=box).save(f + ".png"); print("from the page:", n, box); continue
        for k, (_, q) in enumerate(P):
            im = Image.open(io.BytesIO(q.blob)); e = ".jpg" if im.format == "JPEG" else ".png"; g = f + (f" {'abcd'[k]}" if len(P) > 1 else "") + e; open(g, "wb").write(q.blob); m and im.width < 2000 and small.append((n, im.size))
    print({x: len(os.listdir(os.path.join(os.path.dirname(OUT), x))) for x in os.listdir(os.path.dirname(OUT))}, "maps under 2000 px wide:", small)
