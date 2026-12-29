"""Clean A3 maps from the package's own layers, beyond those in the report -> OUTPUT/8 Maps/Additional maps/*.png
python-qgis-ltr.bat build_maps.py [part of a map name ...]"""
import os, sys, tempfile
from pathlib import Path
from qgis.PyQt.QtCore import QSize, QRectF
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase
from qgis.core import *
W = Path(__file__).resolve().parent.parent; Q = W / "OUTPUT" / "1 QGIS"; L = Q / "layers"; OUT = W / "OUTPUT" / "8 Maps" / "Additional maps"; OUT.mkdir(parents=True, exist_ok=True); DPI = 200; MM = QgsUnitTypes.LayoutMillimeters
app = QgsApplication([], False); app.initQgis()
for n in ("arial.ttf", "arialbd.ttf"): QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + n)
P = QgsProject.instance(); assert P.read(str(Q / "Ibri sewer project.qgz")); CRS = P.crs(); BY = {}
for g in P.layerTreeRoot().findGroup("All layers").findLayers(): BY.setdefault((g.parent().name(), g.name()), g.layer())
def lay(name, group=None): return next(l for (g, n), l in BY.items() if n == name and (group is None or group in g))
def vec(file, layer, title): l = QgsVectorLayer(f"{L / file}|layername={layer}", title, "ogr"); assert l.isValid(), (file, layer); P.addMapLayer(l, False); return l
def line(c, w, st="solid"): return QgsLineSymbol.createSimple({"color": c, "width": str(w), "capstyle": "round", "joinstyle": "round", "line_style": st})
def dot(c, z, o="#1b1b1b", w=0.15, shape="circle"): return QgsMarkerSymbol.createSimple({"name": shape, "color": c, "size": str(z), "outline_color": o, "outline_width": str(w)})
def fill(c, o="#868e96", w=0.1): return QgsFillSymbol.createSimple({"color": c, "outline_color": o, "outline_width": str(w)})
def rules(l, items):
    r = QgsRuleBasedRenderer(QgsRuleBasedRenderer.Rule(None)); [r.rootRule().appendChild(QgsRuleBasedRenderer.Rule(s, filterExp=e, label=t)) for t, e, s in items]; l.setRenderer(r); return l
def fmt(size, c="#1b1b1b", bold=False, buf=0.0):
    f = QgsTextFormat(); q = QFont("Arial"); q.setBold(bold); f.setFont(q); f.setSize(size); f.setSizeUnit(Qgis.RenderUnit.Points); f.setColor(QColor(c))
    if buf: b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(buf); b.setColor(QColor("white")); f.setBuffer(b)
    return f
def label(l, e, size, c="#1b1b1b", bold=True, prio=5, point=False):
    s = QgsPalLayerSettings(); s.fieldName = e; s.isExpression = True; s.setFormat(fmt(size, c, bold, 0.7)); s.priority = prio; s.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint if point else Qgis.LabelPlacement.Horizontal; s.dist = 1.0; s.multilineAlign = Qgis.LabelMultiLineAlignment.Center
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True); return l
def total(l, f, e=None): return sum(x[f] or 0 for x in (l.getFeatures(e) if e else l.getFeatures()))
def count(l, e): return sum(1 for _ in l.getFeatures(e))


sat = QgsRasterLayer("type=xyz&url=https://mt1.google.com/vt/lyrs%3Ds%26x%3D%7Bx%7D%26y%3D%7By%7D%26z%3D%7Bz%7D&zmax=20&zmin=0", "sat", "wms"); P.addMapLayer(sat, False)
bnd = lay("Study area boundary"); setl = vec("1 Boundary and settlements.gpkg", "Modified_settlements", "Settlement boundary"); setl.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#868e96", "outline_width": "0.25"})))
roads = lay("Roads by class")


def background(ext, w, h, tag):
    s = QgsMapSettings(); s.setLayers([sat]); s.setDestinationCrs(CRS); s.setExtent(ext); s.setOutputSize(QSize(w, h)); s.setBackgroundColor(QColor("white")); s.setTransformContext(P.transformContext()); j = QgsMapRendererParallelJob(s); j.start(); j.waitForFinished(); v = s.visibleExtent(); f = os.path.join(tempfile.gettempdir(), f"w25_{os.getpid()}_{tag}.png"); im = j.renderedImage(); im.save(f)
    c = {im.pixel(x * w // 9, y * h // 9) for x in range(1, 9) for y in range(1, 9)}; assert len(c) > 8, "no satellite tiles"
    a, b = v.width() / w, v.height() / h; open(f[:-4] + ".pgw", "w").write(f"{a}\n0\n0\n{-b}\n{v.xMinimum() + a / 2}\n{v.yMaximum() - b / 2}\n"); r = QgsRasterLayer(f, "bg"); r.setCrs(CRS); r.setOpacity(0.3); P.addMapLayer(r, False); return r


def clear(ext, m, boxes, test):      # widen the extent until nothing of the test layers lies under a box
    a = m[2] / m[3]; w, h = ext.width(), ext.height(); w, h = (h * a, h) if w / h < a else (w, w / a); c = ext.center(); E = QgsRectangle(c.x() - w / 2, ext.yMaximum() - h, c.x() + w / 2, ext.yMaximum())
    for _ in range(60):
        hit = set()
        for (x, y, bw, bh), side in boxes:
            r = QgsRectangle(E.xMinimum() + (x - m[0]) / m[2] * E.width(), E.yMaximum() - (y + bh - m[1]) / m[3] * E.height(), E.xMinimum() + (x + bw - m[0]) / m[2] * E.width(), E.yMaximum() - (y - m[1]) / m[3] * E.height()); q = QgsFeatureRequest().setFilterRect(r).setFlags(QgsFeatureRequest.ExactIntersect).setLimit(1)
            if any(next(l.getFeatures(q), None) is not None for l in test): hit.add(side)
        if not hit: return E
        x0, x1 = E.xMinimum() - ("left" in hit) * E.width() * .02, E.xMaximum() + ("right" in hit) * E.width() * .02; E = QgsRectangle(x0, E.yMaximum() - (x1 - x0) / a, x1, E.yMaximum())
    raise RuntimeError("boxes not cleared")


def make(name, title, stack, legend, rows, satellite=False, test=None):
    if sys.argv[1:] and not any(a.lower() in name.lower() for a in sys.argv[1:]): return
    y = QgsPrintLayout(P); y.initializeDefaults(); y.pageCollection().page(0).setPageSize(QgsLayoutSize(420, 297, MM)); M = (8, 20, 404, 269)
    def text(t, x, yy, w, h, size, bold=False, c="#1b1b1b", right=False):
        i = QgsLayoutItemLabel(y); i.setText(t); i.setTextFormat(fmt(size, c, bold)); i.setHAlign(0x2 if right else 0x1); y.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x, yy, MM)); i.attemptResize(QgsLayoutSize(w, h, MM)); return i
    text(title, 8, 5, 300, 9, 17, True); text("Consultancy Services for Design and Supervision for STP, Sewer and TE Networks in Ibri", 8, 13, 300, 5, 8.5, c="#495057")
    m = QgsLayoutItemMap(y); y.addLayoutItem(m); m.attemptMove(QgsLayoutPoint(*M[:2], MM)); m.attemptResize(QgsLayoutSize(*M[2:], MM)); m.setFrameEnabled(True); m.setLayers(stack); m.setKeepLayerSet(True); e0 = QgsRectangle(bnd.extent()); e0.scale(1.03); m.zoomToExtent(e0)
    g = QgsLayoutItemLegend(y); y.addLayoutItem(g); g.setLinkedMap(m); g.setAutoUpdateModel(False); g.setBackgroundEnabled(True); g.setBackgroundColor(QColor("white")); g.setFrameEnabled(True); root = g.model().rootGroup(); [root.removeChildNode(c) for c in list(root.children())]
    for l in legend:
        n = root.addLayer(l); 
        if l.type() == Qgis.LayerType.Raster: QgsMapLayerLegendUtils.setLegendNodeOrder(n, list(range(1, 7))); g.model().refreshLayerLegend(n)
        if l.type() == Qgis.LayerType.Vector and l.renderer().type() == "singleSymbol": n.setName(l.name())
    for st, z, b in ((Qgis.LegendComponent.Subgroup, 9, True), (Qgis.LegendComponent.SymbolLabel, 9, False)): v = g.style(st); v.setTextFormat(fmt(z, bold=b)); g.setStyle(st, v)
    g.setResizeToContents(True); s = QgsLayoutExporter.ImageExportSettings(); s.dpi = 30; m.setLayers([bnd]); QgsLayoutExporter(y).exportToImage(os.path.join(tempfile.gettempdir(), f"w25_probe_{os.getpid()}.png"), s); sz = g.sizeWithUnits(); lw, lh = sz.width(), sz.height()
    lb = (M[0] + 2, M[1] + M[3] - lh - 2, lw, lh); g.attemptMove(QgsLayoutPoint(lb[0], lb[1], MM)); boxes = [(lb, "left")]
    if rows:
        t = QgsLayoutItemManualTable.create(y); y.addMultiFrame(t); t.setTableContents([[QgsTableCell(a), QgsTableCell(b)] for a, b in rows]); t.setIncludeTableHeader(False); cw = [max(len(a) for a, _ in rows) * 1.75 + 4, max(len(b) for _, b in rows) * 1.9 + 4]; t.setColumnWidths(cw); t.setContentTextFormat(fmt(9)); t.setGridStrokeWidth(0.2); t.setGridColor(QColor("#868e96")); t.setBackgroundColor(QColor("white")); f = QgsLayoutFrame(y, t); bw, bh = sum(cw) + 5, 6.4 * len(rows) + 0.5; t.addFrame(f); f.attemptResize(QgsLayoutSize(bw, 100, MM)); t.refresh(); bh = 5.06 * len(rows) + 0.4; bw = t.totalSize().width(); f.attemptResize(QgsLayoutSize(bw + .3, bh + .3, MM)); bx = (M[0] + M[2] - bw - 3, M[1] + M[3] - bh - 3, bw, bh); f.attemptMove(QgsLayoutPoint(bx[0], bx[1], MM)); boxes.append((bx, "right"))
    m.setLayers(stack); E = clear(e0, M, boxes, test or [bnd]); m.zoomToExtent(E); src = "Coordinates: WGS 84 / UTM zone 40N"
    if satellite: m.setLayers(stack + [background(m.extent(), int(M[2] / 25.4 * DPI), int(M[3] / 25.4 * DPI), "bg")]); src += "    Satellite image: Google"
    text(src, 8, 290, 250, 5, 7, c="#495057")
    b = QgsLayoutItemScaleBar(y); b.setStyle("Single Box"); b.setLinkedMap(m); b.setUnits(Qgis.DistanceUnit.Kilometers); b.setUnitLabel("km"); b.setNumberOfSegments(2); b.setNumberOfSegmentsLeft(0); b.setUnitsPerSegment(2.5); b.setTextFormat(fmt(9)); b.setHeight(2); y.addLayoutItem(b); b.update(); b.attemptMove(QgsLayoutPoint(345, 6, MM))
    n = QgsLayoutItemPicture(y); n.setPicturePath(":/images/north_arrows/layout_default_north_arrow.svg"); y.addLayoutItem(n); n.attemptMove(QgsLayoutPoint(402, 4, MM)); n.attemptResize(QgsLayoutSize(10, 14, MM))
    s = QgsLayoutExporter.ImageExportSettings(); s.dpi = DPI; r = QgsLayoutExporter(y).exportToImage(str(OUT / f"{name}.png"), s); assert r == QgsLayoutExporter.Success, r; print(name, "scale 1:%d" % round(m.scale()), flush=True)


num = lambda x, d=0: f"{x:,.{d}f}"
# ---- base maps
so = vec("1 Boundary and settlements.gpkg", "Original_settlements", "Settlement boundary, original"); so.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": "255,232,204,150", "outline_color": "#d9480f", "outline_width": "0.45"}))); label(so, "\"Settlement\" || '\\n' || format_number(\"Population_2026\",0)", 7, "#7a2e00")
make("01 Settlements, original boundaries", "Settlements, boundaries and 2026 population as received", [bnd, so, roads], [so, bnd], [("Settlements", "25"), ("Population 2026, as received", num(total(so, "Population_2026"))), ("Existing plots inside these boundaries", num(total(so, "Existing_plots"))), ("Proposed plots inside these boundaries", num(total(so, "Proposed_plots")))])
def density(y, k, t):
    l = vec("1 Boundary and settlements.gpkg", "Modified_settlements", f"People per km², {y}"); C = [("Up to 50", 0, 50, "#fff9db"), ("50 to 150", 50, 150, "#ffe8a1"), ("150 to 300", 150, 300, "#ffc078"), ("300 to 600", 300, 600, "#f76707"), ("600 to 1,200", 600, 1200, "#c92a2a"), ("More than 1,200", 1200, 1e9, "#7f1d1d")]
    rules(l, [(n, f'"Density_{y}_per_km2" >= {a} AND "Density_{y}_per_km2" < {b}', fill(c, "#495057", 0.3)) for n, a, b, c in C]); label(l, f"\"Settlement\" || '\\n' || format_number(\"Population_{y}\",0)", 7)
    make(k, f"Settlements, modified boundaries: population and density in {y}", [bnd, l, roads], [l, bnd], [("Settlements", "25"), (f"Population {y}", {2026: "119,259", 2056: "226,301"}[y]), (f"Wastewater flow {y}", num(total(l, f"Flow_{y}_m3d")) + " m³/day")] + ([("Existing properties", num(total(l, "Properties")))] if y == 2026 else []))
density(2026, "02 Settlements, modified boundaries, 2026", 0); density(2056, "03 Settlements, modified boundaries, 2056", 0)
pl = lay("Land use plots"); st = vec("2 Plots and meters.gpkg", "Plots", "Plot status"); rules(st, [("Existing plot", "\"Status\" = 'Existing'", fill("#e8590c", "#e8590c", 0.05)), ("Proposed plot", "\"Status\" = 'Proposed'", fill("#a5d8ff", "#74c0fc", 0.05))])
ex = count(st, "\"Status\" = 'Existing'"); pr = count(st, "\"Status\" = 'Proposed'")
make("04 Land use plots, current use", "Land use plots by current use", [bnd, setl, pl, roads], [pl, setl, bnd], [("Plots in the received layer", num(ex + pr)), ("In use", num(ex)), ("Vacant", num(pr))]); make("05 Land use plots, existing and proposed", "Land use plots, existing and proposed", [bnd, setl, st, roads], [st, setl, bnd], [("Existing plots", num(ex)), ("Proposed plots", num(pr)), ("Total in the received layer", num(ex + pr))])
dem, hil = lay("Ground level (m)"), lay("Hillshade"); key = QgsVectorLayer("Polygon?crs=EPSG:32640", "Ground level, m", "memory"); P.addMapLayer(key, False); rules(key, [(f"{v}", "false", fill(c, c, 0)) for v, c in ((280, "#2b8a3e"), (320, "#8ce99a"), (360, "#fff3bf"), (400, "#ffd8a8"), (450, "#e8a15c"), (550, "#a0602f"), (800, "#f1f3f5"))])
make("06 Terrain", "Ground level", [bnd, setl, dem, hil], [key, setl, bnd], [("Terrain model", "0.5 m, shown at 2 m")])
sr, uc = lay("Streams"), lay("Upstream catchments"); make("07 Streams and upstream catchments", "Streams and upstream catchments", [bnd, uc, sr], [sr, uc, bnd], None)
for t, k in ((500, "08"),): h = lay(f"Flood hazard, {t}-year return period"); make(f"{k} Flood hazard, {t}-year", f"Flood hazard, {t}-year return period", [bnd, setl, roads, h], [h, setl, bnd], None)
ip, ir = lay("Identified project sites"), lay("Planned resort"); make("10 Identified projects", "Identified projects", [ir, ip, bnd, setl, roads], [ip, ir, setl, bnd], None, True)
# ---- the four designs of 2056
TITLE = {"SC1": "treatment at STP-1", "SC2": "treatment at STP-2", "SC3": "treatment at STP-1 and STP-3", "SC4": "treatment at STP-2 and STP-3"}; DN = [("DN200", 0, 200, "#2f9e44", .28), ("DN250 to DN450", 201, 450, "#15aabf", .6), ("DN500 to DN630", 451, 630, "#1c4fd6", .95), ("DN710 to DN1100", 631, 1100, "#c026d3", 1.35), ("DN1200 to DN1800", 1101, 9999, "#e03131", 1.9)]
for i, sc in enumerate(TITLE):
    f = f"Sewer network/{sc}-2056.gpkg"; p, mh = vec(f, "pipes", "Sewers"), vec(f, "manholes", "Manholes"); s = vec(f, "stations", "Stations"); fm = vec(f, "force_mains", "Force main"); fm.setRenderer(QgsSingleSymbolRenderer(line("#5f3dc4", .6, "dash"))); T = f"{sc}, {TITLE[sc]}, design year 2056"; km = lambda e=None: total(p, "Length_m", e) / 1000
    rules(s, [("STP inlet pumping station", "\"Type\" = 'STP inlet'", dot("#1b7f3b", 4.2, "#ffffff", .35, "square")), ("Pumping station", "\"Type\" = 'Pumping station'", dot("#e03131", 3.4, "#ffffff", .35)), ("Lift station", "\"Type\" = 'Lift station'", dot("#1c4fd6", 3.6, "#ffffff", .35, "triangle"))]); label(s, "\"Name\" || if(\"Type\" = 'STP inlet', ', ' || \"Delivers_to\", '')", 8, prio=9, point=True)
    n = lambda t: count(s, f"\"Type\" = '{t}'"); R = [("Sewers", num(km(), 0) + " km"), ("Manholes", num(mh.featureCount())), ("Pumping stations / lift stations", f"{n('Pumping station')} / {n('Lift station')}"), ("Force mains", num(total(fm, "Length_m") / 1000, 1) + " km")]; every = [bnd, s, fm]
    rules(p, [(t, f'"DN_mm" > {a - 1} AND "DN_mm" <= {b}', line(c, w)) for t, a, b, c, w in DN]); make(f"{11 + i} {sc} 2056, sewers by diameter", f"Sewers by diameter: {T}", [s, fm, p, bnd, setl], [p, s, fm, setl, bnd], R, True)
    if sc == "SC1": h = lay("Flood hazard, 100-year return period"); make("09 Flood hazard, 100-year, with the sewers of SC1", "Flood hazard, 100-year return period, with the sewers of SC1", [s, p, bnd, h], [h, p, s, bnd], None)
    rules(p, [("Sewer", "true", line("#ced4da", .25))]); rules(mh, [("Up to 6 m", '"Depth_m" <= 6', dot("#51cf66", .75, w=0, o="#51cf66")), ("6 to 9 m", '"Depth_m" > 6 AND "Depth_m" <= 9', dot("#339af0", 1.1, "#339af0", 0)), ("9 to 12 m", '"Depth_m" > 9 AND "Depth_m" <= 12', dot("#f59f00", 1.4, "#f59f00", 0)), ("Deeper than 12 m", '"Depth_m" > 12', dot("#e03131", 1.8, "#7f1d1d", .1))]); mh.setName("Manhole depth"); mh.renderer().setUsingSymbolLevels(True)
    for k, r in enumerate(mh.renderer().rootRule().children()): r.symbol().symbolLayer(0).setRenderingPass(k)
    make(f"{15 + i} {sc} 2056, manhole depth", f"Manhole depth: {T}", [s, mh, p, bnd, setl], [mh, p, s, setl, bnd], [("Manholes", num(mh.featureCount())), ("Deeper than 9 m", num(count(mh, '"Depth_m" > 9'))), ("Deeper than 12 m", num(count(mh, '"Depth_m" > 12'))), ("Deepest", num(max(x["Depth_m"] for x in mh.getFeatures()), 2) + " m")])
    rules(p, [("DN200, at 0.50 % or steeper", '"DN_mm" <= 200', line("#ced4da", .25)), ("Above DN200, 0.75 m/s or more", '"DN_mm" > 200 AND "Velocity_2031_ms" >= 0.75', line("#2b8a3e", 1.0)), ("Above DN200, below 0.75 m/s, 1 Pa or more", '"DN_mm" > 200 AND "Velocity_2031_ms" < 0.75', line("#f76707", 1.0))]); p.setName("Self-cleansing at the 2031 peak flow"); g = km('"DN_mm" > 200'); v = km('"DN_mm" > 200 AND "Velocity_2031_ms" < 0.75')
    make(f"{19 + i} {sc} 2056, self-cleansing at the 2031 peak", f"Self-cleansing at the 2031 peak flow: {T}", [s, p, bnd, setl], [p, s, setl, bnd], [("Sewers above DN200", num(g, 1) + " km"), ("0.75 m/s or more in 2031", num(g - v, 1) + " km"), ("Below 0.75 m/s, 1 Pa or more", num(v, 1) + " km")])
    p.setName("Sewers"); rules(p, [("Sewer", "true", line("#ced4da", .25))]); rules(mh, [("0.6 to 2 m", '"Drop_1_m" >= 0.6 AND "Drop_1_m" <= 2', dot("#339af0", 1.2, "#339af0", 0)), ("2 to 4 m", '"Drop_1_m" > 2 AND "Drop_1_m" <= 4', dot("#f59f00", 1.6, "#f59f00", 0)), ("More than 4 m", '"Drop_1_m" > 4', dot("#e03131", 2.0, "#7f1d1d", .1))]); mh.setName("Biggest drop at the manhole")
    make(f"{23 + i} {sc} 2056, manholes with drops", f"Manholes with drops of 0.6 m or more: {T}", [s, mh, p, bnd, setl], [mh, p, s, setl, bnd], [("Manholes with a drop", num(count(mh, '"Drops" > 0'))), ("Drops up to 2 m", num(count(mh, '"Drop_1_m" <= 2'))), ("Drops of more than 2 m", num(count(mh, '"Drop_1_m" > 2'))), ("Biggest drop", num(max(x["Drop_1_m"] or 0 for x in mh.getFeatures('"Drops" > 0')), 2) + " m")])
