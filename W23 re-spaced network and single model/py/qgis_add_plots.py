"""QGIS python: copy every plot layer of W18_plot_flows.qgz (with its style) into the final project, group 'Plots and flows'.
Usage: python-qgis-ltr.bat qgis_add_plots.py <QGIS folder> <W18_plot_flows_QGIS.zip>"""
import sys, os, zipfile, tempfile
from qgis.core import QgsApplication, QgsProject, QgsVectorLayer
from qgis.PyQt.QtXml import QDomDocument
Q, PLOTZ = sys.argv[1], sys.argv[2]
app = QgsApplication([], False); app.initQgis()
tmp = tempfile.mkdtemp()
with zipfile.ZipFile(PLOTZ) as z:                                       # the source project, opened where its layers are
    for n in z.namelist():
        if n.endswith(".qgz") or "/layers/W18_plots_2026_2100" in n: z.extract(n, tmp)
src = QgsProject(); assert src.read(os.path.join(tmp, "W18_plot_flows", "W18_plot_flows.qgz"))
styled = []
for lyr in src.mapLayers().values():
    if "W18_plots_2026_2100" in lyr.source():
        doc = QDomDocument(); lyr.exportNamedStyle(doc); styled.append((lyr.name(), doc))
print("plot layers in the source project:", [n for n, _ in styled])
proj = QgsProject.instance(); qgz = os.path.join(Q, "Ibri_sewer_concept_design.qgz"); assert proj.read(qgz)
root = proj.layerTreeRoot(); grp = root.insertGroup(0, "Plots and flows")
shp = os.path.join(Q, "layers", "Plots_flows_2026_2100.shp")
for i, (name, doc) in enumerate(styled):
    lyr = QgsVectorLayer(shp, name, "ogr"); assert lyr.isValid() and lyr.featureCount() > 0
    lyr.importNamedStyle(doc); proj.addMapLayer(lyr, False)
    node = grp.addLayer(lyr); node.setItemVisibilityChecked(i == 0)
grp.setExpanded(True)
proj.writeEntry("Paths", "/Absolute", False)
assert proj.write(qgz)
chk = QgsProject(); chk.read(qgz)
bad = [l.name() for l in chk.mapLayers().values() if not l.isValid()]
print("layers in the project:", len(chk.mapLayers()), "| not loading:", bad or "none")
app.exitQgis()
