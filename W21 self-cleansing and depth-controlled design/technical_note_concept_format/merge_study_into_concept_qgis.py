"""Merge the two study projects used in the technical note (station comparisons, 2031 flows as fills) into the concept
report project of the meeting package: their layers as groups, their layouts and themes, ids remapped. Run with
python-qgis-ltr.bat. Usage: merge_study_into_concept_qgis.py <package dir>"""
import sys, os, shutil, glob
from qgis.core import (QgsApplication, QgsProject, QgsLayerDefinition, QgsReadWriteContext, QgsPrintLayout)
from qgis.PyQt.QtXml import QDomDocument

PKG = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
QD = os.path.join(PKG, "03 QGIS concept report", "Ibri_sewer_QGIS"); STUDY = os.path.join(QD, "self_cleansing_study")
os.makedirs(STUDY, exist_ok=True)
SRC = [("Ibri_Station_Comparisons.qgz", "Self-cleansing study - station comparisons"),
       ("Flow2031_Fills.qgz", "Self-cleansing study - 2031 flow per plot")]
for q, _ in SRC:                                      # copy each project and the GeoPackages it reads beside it
    shutil.copy2(os.path.join(HERE, "qgis", q), STUDY)
for g in ("Ibri_SC1_design_maps.gpkg", "Flow2031_Fills.gpkg"):
    shutil.copy2(os.path.join(HERE, "qgis", g), STUDY)

app = QgsApplication([], False); app.initQgis()
target = glob.glob(os.path.join(QD, "*.qgz"))[0]
T = QgsProject.instance(); T.read(target)
for q, gname in SRC:
    S = QgsProject(); S.read(os.path.join(STUDY, q))
    ctx = QgsReadWriteContext(); ctx.setPathResolver(S.pathResolver())
    ctx2 = QgsReadWriteContext(); ctx2.setPathResolver(T.pathResolver())
    grp = T.layerTreeRoot().insertGroup(0, gname); idmap = {}; new = []
    def walk(node, into):                              # rebuild the study's layer tree inside the new group
        for ch in node.children():
            if ch.nodeType() == 0:                     # group
                g = into.addGroup(ch.name()); g.setItemVisibilityChecked(ch.itemVisibilityChecked()); walk(ch, g)
            else:
                l = ch.layer()
                if l is None: continue
                c = l.clone(); T.addMapLayer(c, False); n = into.addLayer(c)
                n.setItemVisibilityChecked(ch.itemVisibilityChecked()); idmap[l.id()] = c.id(); new.append(c)
    walk(S.layerTreeRoot(), grp)
    # themes
    for th in S.mapThemeCollection().mapThemes():
        d = QDomDocument(); S.mapThemeCollection().writeXml(d)
    for lay in S.layoutManager().layouts():
        d = QDomDocument(); el = lay.writeXml(d, ctx); d.appendChild(el); s = d.toString()
        for o, n in idmap.items(): s = s.replace(o, n)
        d2 = QDomDocument(); d2.setContent(s)
        L = QgsPrintLayout(T); L.readXml(d2.documentElement(), d2, ctx2)
        L.setName(f"Study - {lay.name()}"); T.layoutManager().addLayout(L)
    grp.setItemVisibilityChecked(False)
    print(gname, "layers", len(new), "mapped", len(idmap), "layouts", len(S.layoutManager().layouts()),
          "themes", len(S.mapThemeCollection().mapThemes()))
T.writeEntry("Paths", "/Absolute", False); T.write(target)
for q, _ in SRC: os.remove(os.path.join(STUDY, q))
print("written", target)
