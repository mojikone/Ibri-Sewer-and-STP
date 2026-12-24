"""The final QGIS project with the flows: the R12 QGIS (12 designs) + pipe flows, manhole loads and the plot layer.
Step 1 (plain python): unpack the R12 QGIS, add to each design's layers
  pipes:    flow_design_ls, flow_2031_ls, flow_2036_ls  (SewerGEMS flow of the design run and of the 2031 / 2036 peak runs, L/s)
  manholes: load_<design year>_m3d, load_2031_m3d, load_2036_m3d (average dry-weather sewage loaded at the manhole, m3/d)
  and unpack the plot layer (flows 2026-2100, m3/d per plot).
Step 2 (QGIS python, qgis_add_plots.py): copy the styled plot layers of W18_plot_flows.qgz into the project.
Usage: python package_qgis_flows.py   ->  deliverables/QGIS_R13_<date> plots and flows/ (+ .zip)"""
import os, sys, zipfile, sqlite3, datetime, subprocess, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); W18 = os.path.dirname(HERE)
R = os.path.join(W18, "results", "final_0.75pc_SC1-SC4")
PKG = os.path.join(W18, "deliverables", "Ibri_Sewer_Final_Design_SC1-SC4_R12_2026-11-19.zip")
PLOTZ = os.path.join(W18, "gis", "W18_plot_flows_QGIS.zip")
DATE = datetime.date.today().isoformat()
OUT = os.path.join(W18, "deliverables", f"QGIS_R13_{DATE} plots and flows"); Q = os.path.join(OUT, "Ibri_sewer_QGIS")
QGIS_PY = r"C:\Program Files\QGIS 3.44.8\bin\python-qgis-ltr.bat"
if os.path.exists(OUT): sys.exit(f"{OUT} exists: a revision folder is never overwritten")
os.makedirs(os.path.join(Q, "layers"))
with zipfile.ZipFile(PKG) as z:                                                     # the R12 QGIS, unchanged
    for n in z.namelist():
        if "/QGIS/" in n and not n.endswith("/"):
            dst = os.path.join(Q, n.split("/QGIS/", 1)[1]); os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f: f.write(z.read(n))
with zipfile.ZipFile(PLOTZ) as z:                                                   # the plot layer and its fields note
    for n in z.namelist():
        b = os.path.basename(n)
        if b.startswith("W18_plots_2026_2100"):
            dst = os.path.join(Q, "layers" if "/layers/" in n else "", b.replace("W18_plots_2026_2100", "Plots_flows_2026_2100"))
            with open(dst, "wb") as f: f.write(z.read(n))
loads = pd.read_csv(os.path.join(W18, "results", "loads", "manhole_loads.csv")).set_index("manhole_id")
report = []
for g in sorted(f for f in os.listdir(os.path.join(Q, "layers")) if f.endswith(".gpkg")):
    case = g[:-5]; year = case.split("-")[1]; c = sqlite3.connect(os.path.join(Q, "layers", g))
    # the GeoPackage's spatial-index triggers name SpatiaLite functions; they fire only when a geometry or fid changes,
    # which an attribute update never does, but sqlite needs the names to exist to prepare the statement
    for fn in ("ST_IsEmpty", "ST_MinX", "ST_MaxX", "ST_MinY", "ST_MaxY"):
        c.create_function(fn, 1, lambda g: 0)
    c.execute('create index if not exists tmp_pipes_old on pipes(old)')     # dropped below; the joins would scan otherwise
    c.execute('create index if not exists tmp_mh_id on manholes(id)')
    runs = {"design": f"conduits_{case}a.csv", "2031": f"conduits_{case}-at-2031.csv", "2036": f"conduits_{case}-at-2036.csv"}
    for k, f in runs.items():
        x = pd.read_csv(os.path.join(R, case, "exports", f)).drop_duplicates("label").set_index("label")["flow_m3d"] / 86.4
        c.execute(f'alter table pipes add column "flow_{k}_ls" REAL')
        c.executemany(f'update pipes set "flow_{k}_ls" = ? where old = ?', [(round(float(v), 3), l) for l, v in x.items()])
    for y in (year, "2031", "2036"):
        if f"load_{y}_m3d" in [r[1] for r in c.execute("pragma table_info(manholes)")]: continue
        c.execute(f'alter table manholes add column "load_{y}_m3d" REAL')
        c.executemany(f'update manholes set "load_{y}_m3d" = ? where id = ?', [(round(float(v), 3), int(i)) for i, v in loads[f"Q_{y}"].items()])
    c.execute('drop index tmp_pipes_old'); c.execute('drop index tmp_mh_id'); c.commit()
    np_ = c.execute("select count(*), count(flow_design_ls) from pipes").fetchone()
    nm = c.execute(f'select count(*), count("load_{year}_m3d"), round(sum("load_{year}_m3d"),1) from manholes').fetchone()
    report.append(f"{case}: pipes with flow {np_[1]:,}/{np_[0]:,}; manholes loaded {nm[1]:,}/{nm[0]:,}, {nm[2]:,} m3/d in {year}")
    c.close()
print("\n".join(report))
r = subprocess.run([QGIS_PY, os.path.join(HERE, "qgis_add_plots.py"), Q, PLOTZ], capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-3000:])
if "not loading: none" not in r.stdout: sys.exit("QGIS step failed")   # QGIS's own exit returns non-zero on a good run
with open(os.path.join(Q, "READ ME.txt"), "w", encoding="utf-8") as f:
    f.write("Ibri sewer network, concept design SC1-SC4, QGIS. Open Ibri_sewer_concept_design.qgz (layers load from ./layers).\n"
            "One group per scenario and design year (2051, 2056, 2061), and the group 'Plots and flows' (average sewage per plot, m3/d,\n"
            "one year per layer; every year 2026-2100 is a field Q_yyyy, residents POP_yyyy; fields: Plots_flows_2026_2100_fields.md).\n"
            "Pipes: flow_design_ls = flow in the design year, flow_2031_ls / flow_2036_ls = flow at the 2031 / 2036 peak (L/s, peak with infiltration),\n"
            "with v2031_ms / v2036_ms / v2056_ms the velocities. Manholes: load_yyyy_m3d = average dry-weather sewage loaded at the manhole (m3/d).\n")
shutil.make_archive(OUT, "zip", OUT)
print("wrote", OUT + ".zip", f"{os.path.getsize(OUT + '.zip') / 1e6:,.0f} MB")
