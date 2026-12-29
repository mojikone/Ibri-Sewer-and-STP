"""Reopens the package's project and draws it at given places and scales, to look at. python-qgis-ltr.bat render_views.py <project.qgz> <out folder> name:theme:x:y:scale ..."""
import sys, os
from qgis.PyQt.QtCore import QSize
from qgis.PyQt.QtGui import QColor, QFontDatabase
from qgis.core import *
app = QgsApplication([], False); app.initQgis()
for n in ("arial.ttf", "arialbd.ttf"): QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + n)
P = QgsProject.instance(); assert P.read(sys.argv[1]); bad = [l.name() for l in P.mapLayers().values() if not l.isValid()]; print("layers", len(P.mapLayers()), "broken", bad); os.makedirs(sys.argv[2], exist_ok=True)
for a in sys.argv[3:]:
    name, th, x, y, sc = a.split(":"); x, y, sc = float(x), float(y), float(sc); W, H = 1500, 950; dpi = 96; w = W / dpi * 0.0254 * sc; h = H / dpi * 0.0254 * sc
    s = QgsMapSettings(); C = P.mapThemeCollection(); T = P.layerTreeRoot(); R, A = T.findGroup("Report maps"), T.findGroup("All layers")
    if th.startswith("Figure"): R.setItemVisibilityChecked(True); A.setItemVisibilityChecked(False); next(g for g in R.findGroups(True) if g.name().startswith(th)).setItemVisibilityChecked(True)      # what ticking the figure does
    elif th: C.applyTheme(next(t for t in C.mapThemes() if t.startswith(th)), T, QgsLayerTreeModel(T))
    s.setLayers(T.checkedLayers())
    s.setDestinationCrs(P.crs()); s.setOutputSize(QSize(W, H)); s.setOutputDpi(dpi); s.setExtent(QgsRectangle(x - w / 2, y - h / 2, x + w / 2, y + h / 2)); s.setBackgroundColor(QColor("white")); s.setFlag(Qgis.MapSettingsFlag.Antialiasing); s.setFlag(Qgis.MapSettingsFlag.DrawLabeling)
    s.setTransformContext(P.transformContext()); s.setExpressionContext(QgsExpressionContext(QgsExpressionContextUtils.globalProjectLayerScopes(None) if False else [QgsExpressionContextUtils.globalScope(), QgsExpressionContextUtils.projectScope(P), QgsExpressionContextUtils.mapSettingsScope(s)]))
    j = QgsMapRendererParallelJob(s); j.start(); j.waitForFinished(); f = os.path.join(sys.argv[2], name + ".png"); j.renderedImage().save(f); print(name, len(T.checkedLayers()), "layers, scale", round(s.scale()), [e.message for e in j.errors()][:3])
