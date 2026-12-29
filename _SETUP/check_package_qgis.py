"""Open the package's QGIS project and check every layer: python-qgis-ltr.bat check_package_qgis.py <package folder>"""
import glob, os, sys
from qgis.core import *
app = QgsApplication([], False); app.initQgis(); P = QgsProject.instance(); f = glob.glob(os.path.join(sys.argv[1], "1 QGIS", "*.qgz"))[0]; assert P.read(f), f
root = os.path.normcase(os.path.abspath(sys.argv[1])); bad = 0; n = 0; G = {}
for l in P.mapLayers().values():
    n += 1; s = l.source().split("|")[0]; web = l.providerType() == "wms"
    if not l.isValid(): bad += 1; print("BROKEN", l.name(), s); continue
    if not web and not os.path.normcase(os.path.abspath(s)).startswith(root): bad += 1; print("OUTSIDE", l.name(), s)
    if l.type() == Qgis.LayerType.Vector:
        if l.featureCount() == 0: bad += 1; print("NO FEATURES", l.name())
        if l.crs().authid() != "EPSG:32640": bad += 1; print("CRS", l.name(), l.crs().authid())
        if any(x.name().lower() in ("fid", "ogc_fid") and l.editorWidgetSetup(i).type() != "Hidden" for i, x in enumerate(l.fields())): G[l.name()] = 1
M = P.mapThemeCollection(); [print("EMPTY VIEW", t) or globals().__setitem__("bad", bad + 1) for t in M.mapThemes() if not M.mapThemeVisibleLayers(t)]
T = P.layerTreeRoot(); R = T.findGroup("Report maps"); F = [g.name() for g in R.findGroups(True) if g.name().startswith("Figure ")] if R else []; V = M.mapThemes()      # what the package list asks for
for ok, t in ((R and T.findGroup("All layers"), "the two main groups Report maps and All layers"), (len(F) >= 48, f"48 report map groups, {len(F)} found"), (len(V) >= 33, f"33 views, {len(V)} found"),
              (all(any(k in v and y in v for v in V) for k in ("flow",) for y in ("2031", "2051", "2056", "2061")), "plot flow views of 2031, 2051, 2056, 2061")): ok or (print("MISSING", t), globals().__setitem__("bad", bad + 1))
print(n, "layers,", len(M.mapThemes()), "views,", len(F), "report map groups,", bad, "problems"); print("fid shown in", list(G)[:8]) if G else None
sys.exit(bool(bad))
