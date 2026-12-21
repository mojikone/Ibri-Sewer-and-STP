"""Meeting package (2026-12-20): the engineer's Final note + the concept report's QGIS, maps, drawings and Excel files,
in one folder. Reads only; never changes the sources.
Usage: python make_meeting_package.py"""
import os, shutil, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); CL = os.path.abspath(os.path.join(HERE, "..", ".."))
W18D = os.path.join(CL, "W18 NWS scenarios 2056-2071", "deliverables")
R12 = os.path.join(W18D, "Ibri_Sewer_Final_Design_SC1-SC4_R12_2026-11-19.zip")
OUT = os.path.join(CL, "W21 self-cleansing and depth-controlled design", "deliverables", "Ibri_Meeting_Package_2026-12-20")
FIN = os.path.join(HERE, "Final")
os.makedirs(OUT, exist_ok=True)
J = lambda *p: os.path.join(OUT, *p)


def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    (shutil.copytree(src, dst, dirs_exist_ok=True) if os.path.isdir(src) else shutil.copy2(src, dst))


# 1 self-cleansing note (the engineer's Final folder, as he left it)
for f in ("Ibri_Technical_Note_1Pa.docx", "Ibri_SC1_1Pa.pptx", "Ibri_Minimum_Slope_Calculator_2031_Screening.xlsx"):
    cp(os.path.join(FIN, f), J("01 Self-cleansing technical note", f))
for f in os.listdir(os.path.join(HERE, "Mara_2001")):
    cp(os.path.join(HERE, "Mara_2001", f), J("01 Self-cleansing technical note", "References", f))
# 2 concept design report, its Excel files, maps, drawings
cp(os.path.join(FIN, "Concept Report", "IBRI WW Concept Design Report.pdf"), J("02 Concept design report", "IBRI WW Concept Design Report.pdf"))
with zipfile.ZipFile(R12) as z:
    for i in z.infolist():
        parts = i.filename.split("/")
        if i.is_dir() or len(parts) < 3: continue
        top, rest = parts[1], "/".join(parts[2:])
        if top in ("BOQ", "Maps", "Drawings") or (top == "Report" and rest.lower().endswith(".xlsx")):
            dst = J("02 Concept design report", {"BOQ": "Excel", "Report": "Excel"}.get(top, top), rest)
            if not os.path.exists(dst) or os.path.getsize(dst) != i.file_size:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with z.open(i) as s, open(dst, "wb") as d: shutil.copyfileobj(s, d)
# 3 QGIS of the concept report, with plots and flows (opens from the folder, relative paths)
cp(os.path.join(W18D, "QGIS_R13_2026-12-09 plots and flows"), J("03 QGIS concept report"))
# 4 QGIS of the self-cleansing study (each project reads its own GeoPackage beside it)
for f in os.listdir(os.path.join(HERE, "qgis")):
    if f.endswith((".qgz", ".gpkg")): cp(os.path.join(HERE, "qgis", f), J("04 QGIS self-cleansing study", f))
for f in ("Ibri_Routes.qgz", "Routes.gpkg"):
    cp(os.path.join(HERE, "Plot_routes", f), J("04 QGIS self-cleansing study", f))
# 5 standards
cp(os.path.join(FIN, "Standard"), J("05 Standards"))
open(J("READ ME.txt"), "w", encoding="utf-8").write(
    "Ibri wastewater - meeting package, 20 December 2026\n\n"
    "01 Self-cleansing technical note (1 Pa): note, presentation, slope calculator, Mara (2001) pages\n"
    "02 Concept design report: report PDF; Excel (tables and charts, BOQ and network cost, treatment/TE/financial);\n"
    "   all report maps; drawings\n"
    "03 QGIS concept report: open the .qgz inside; all networks SC1-SC4, stations, plots with flows 2026-2100\n"
    "04 QGIS self-cleansing study: Ibri_Station_Comparisons.qgz (station maps), Ibri_SC1_design_maps.qgz,\n"
    "   Flow2031.qgz / Flow2031_Fills.qgz (2031 flows), Ibri_Routes.qgz (plot routes)\n"
    "05 Standards: PAM-GUD-203, WDM Section 03\n\n"
    "Keep each folder whole: the QGIS projects read the files beside them.\n"
    "SewerGEMS models are not included (4.3 GB); they stay in the full concept design package.\n")
tot = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
print(OUT, f"{tot / 1e6:.0f} MB")
