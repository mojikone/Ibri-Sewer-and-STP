"""Copy the issued documents, the standards and the papers into OUTPUT, read-only on every source. python collect.py [reports nama haya papers]
Paths inside OUTPUT stay within 110 characters, so the package still opens and copies from a deep folder on the server."""
import os, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(W, "OUTPUT"); X = "\\\\?\\"; LIM = 110
SRV = r"W:\2621 Design and Supervision for STP, Sewer & TE Networks System in Ibri_NAMA"; STD = r"W:\0000 DESIGN STANDARDS"; HYD = SRV + r"\06-WORKING\04-Hydraulic"
ISS = SRV + r"\04-DOCUMENTS\06-Design Reports\2. Concept\#First Issue - 03 12 2026"; DECK = SRV + r"\07-DRAWINGS\07-Presentations\Progress Meetings\DEC 2026"; NOTE = HYD + r"\temp\9 Self cleansing technical note"; NCSI = HYD + r"\4_Study Design Manual\NCSI"; GIS = SRV + r"\09-RECEIVED\1. NAMA\2026 09  22 - GIS"
FILES = {"reports": [(ISS + r"\IBRI WW Concept Design Report.docx", r"2 Reports\Ibri Concept Design Report.docx"), (ISS + r"\IBRI WW Concept Design Report.pdf", r"2 Reports\Ibri Concept Design Report.pdf"),
                     (NOTE + r"\Ibri_Technical_Note_1Pa (1).docx", r"2 Reports\Technical Note, Self-cleansing at 1 Pa.docx"),      # its PDF is printed from Word
                     (DECK + r"\2621_Ibri Concept Design Workshop.pptx", r"3 Presentations\Concept Design Workshop.pptx"), (DECK + r"\2621_Ibri Concept Milestone_NWS_Rev00.pptx", r"3 Presentations\Concept Design Milestone.pptx"),
                     (NOTE + r"\Ibri_SC1_1Pa (1).pptx", r"3 Presentations\Self-cleansing at 1 Pa, SC1.pptx")],
         "papers": [(os.path.join(W, "work", "src", "mara.pdf"), r"10 Technical references\1 Self-cleansing\Mara, Sleigh and Tayler 2001, PC-based Simplified Sewer Design.pdf")]
                   + [(f, r"10 Technical references\2 Population statistics" + "\\" + n) for f, n in ((NCSI + r"\bar_Population Projections 2021 2040_80ac85b9-4c2e-48f9-9c32-d8e1b48a5738.pdf", "NCSI, Population projections 2020 to 2040.pdf"),
                      (NCSI + r"\population_projections_in_the_sultanate_of_oman_2025-2040_ar_1775469214.pdf", "NCSI, Population projections 2025 to 2040 (Arabic).pdf"), (NCSI + r"\statistical_yearbook_2026___issue_54_ar_1786270917.pdf", "NCSI, Statistical Yearbook 2026.pdf"),
                      (NCSI + r"\monthly_statistical_bulletin___july_2026_1784544520.pdf", "NCSI, Monthly Statistical Bulletin, July 2026.pdf"))]}
TREE = {"nama": [(STD + r"\NAMA Water\IES", r"9 Standards\Nama", [("01 Design Guidelines", "1 Guidelines"), ("02 Standard Specifications", "2 Specifications"), ("03 Standard Drawings", "3 Drawings")]),
                 (GIS, r"9 Standards\Nama\4 GIS and asset register", [("02 ASSETS REG REQ", "1 Asset register"), ("03 DWG  DOCS REQ", "2 Drawings and documents"), ("04 GIS REQUIREMENTS", "3 GIS")])],
        "haya": [(STD + r"\Haya Standard Technical Specification\Part 01 Design", r"9 Standards\Haya", [("Part 01 DESIGN MANUALS", "1 Design manuals"), ("Part 02General&Civil", "2 General and civil"), ("Part 03Mech", "3 Mechanical"), ("Part 04 Elect", "4 Electrical"),
                                                                                                                      ("Part 07a OBC&HW SCADA", "5 SCADA and OBC ducts"), ("Standard Details DWG", "6 Standard details")])]}
SKIP = re.compile(r"(^Thumbs\.db|^~|^\.log|\.dwl2?|\.bak|\.lock|^Part 01 DESIGN MANUALS\.zip)$|^~|\.gdb\\|^06 AM-SPC-002|^03 AM-SPC-004 GIS|^AM-SPC-004 Rev", re.I)      # temporary files and second copies of the same document
SHORT = [(r"PROCESS DRAWING[- ]*", ""), (r"SEWERAGE DRAWING[- ]*", "SEWERAGE "), (r"INDICATIVE ", ""), (r"TYPICAL ", ""), (r" SYSTEM(?=\.)", ""), (r"PROCESS FLOW DIAGRAM", "PFD"), (r"PROGRAMMABLE LOGIC CONTROLLERS and Human Machine Interface", "PLC and HMI")]

TOP = {"valves & accessories": "Valves", "civil works": "Civil", "metal works": "Metal", "ica & ot": "ICA and OT", "instrumentation": "Instruments"}


def fit(folder, name):
    for a, b in SHORT:
        if len(folder) + 1 + len(name) <= LIM: return name
        name = re.sub(a, b, name, flags=re.I)
    s, e = os.path.splitext(name); k = LIM - len(folder) - 1 - len(e)
    return name if len(s) <= k else s[:k].rsplit(" ", 1)[0].rstrip(" -,&(") + e


def copy(j):
    a, b = j; t = X + os.path.join(OUT, b); a = X + a
    if os.path.exists(t) and os.path.getsize(t) == os.path.getsize(a): return 0
    os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(a, t); return 1


def jobs(k):
    for a, b in FILES.get(k, []): yield a, b
    for root, dst, subs in TREE.get(k, []):
        for s, n in subs:
            r = os.path.join(root, s); assert os.path.isdir(r), r
            for d, _, F in os.walk(X + r):
                rel = os.path.relpath(d, X + r); o = os.path.normpath(os.path.join(dst, n, re.sub(r"^\d\d[- ]+PAM-\w+-(\dxx)[- ]*(.*)$", lambda m: f"{m[1]} {TOP.get(m[2].lower(), m[2].capitalize())}", rel)))
                for f in F:
                    if not SKIP.search(f) and ".gdb" not in rel: yield os.path.join(d, f)[len(X):], os.path.join(o, fit(o, f))
    if k == "haya": yield STD + r"\Haya Standard Protection for Roadway Crossings.pdf", r"9 Standards\Haya\7 Protection for roadway crossings.pdf"


if __name__ == "__main__":
    for k in sys.argv[1:] or ["reports", "nama", "haya", "papers"]:
        J = list(jobs(k)); D = [b.lower() for _, b in J]; assert len(set(D)) == len(D), [x for x in D if D.count(x) > 1][:4]
        with ThreadPoolExecutor(6) as e: n = sum(e.map(copy, J))
        print(k, len(J), "files,", n, "copied, longest path", max(map(len, D)))
