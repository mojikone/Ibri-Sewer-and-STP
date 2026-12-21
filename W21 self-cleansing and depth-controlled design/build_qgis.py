from collections import defaultdict, deque
from pathlib import Path
import csv
import json
import math
import sys

from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase
from qgis.core import (
    Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem, QgsFeature,
    QgsField, QgsFillSymbol, QgsGeometry, QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemMap,
    QgsLayoutPoint, QgsLayoutSize, QgsLineSymbol, QgsMarkerSymbol, QgsPalLayerSettings, QgsPointXY,
    QgsPrintLayout, QgsProject, QgsRectangle, QgsReferencedRectangle, QgsRendererCategory,
    QgsTextBufferSettings, QgsTextFormat, QgsVectorFileWriter, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
)

work, context_gpkg = (Path(p).resolve() for p in sys.argv[1:3])
root = work.parent
ref = root / "W20 uniform loads and cleansing slopes/results/W18_reference_SC1-2056"
results = work / "results"
out = work / "report" / "qgis"
out.mkdir(parents=True, exist_ok=True)
gpkg = out / "Ibri_SC1_design_maps.gpkg"
gpkg.unlink(missing_ok=True)
app = QgsApplication([], False)
app.initQgis()
for name in ("arial.ttf", "arialbd.ttf", "seguisym.ttf"):
    QFontDatabase.addApplicationFont(str(Path("C:/Windows/Fonts") / name))
project = QgsProject.instance()
project.setCrs(QgsCoordinateReferenceSystem("EPSG:32640"))
project.setTitle("Ibri SC1 – Self-cleansing design alternatives")
project.setFilePathStorage(Qgis.FilePathType.Relative)
ink, slate, azul, rust, green = "#183346", "#465f6b", "#175375", "#a54129", "#295643"
extent = QgsRectangle(429400, 2554600, 480000, 2583300)


def rows(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def layer(file, table, title):
    l = QgsVectorLayer(f"{file}|layername={table}", title, "ogr")
    if not l.isValid():
        raise RuntimeError(l.source())
    return l


def save(source, key, title):
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = key
    if gpkg.exists():
        opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    err = QgsVectorFileWriter.writeAsVectorFormatV3(source, str(gpkg), project.transformContext(), opts)
    if err[0] != QgsVectorFileWriter.NoError:
        raise RuntimeError(err)
    return layer(gpkg, key, title)


def memory(kind, name, fields, features):
    result = QgsVectorLayer(f"{kind}?crs=EPSG:32640", name, "memory")
    provider = result.dataProvider()
    assert provider.addAttributes([QgsField(field, type) for field, type in fields])
    result.updateFields()
    prepared = []
    for geometry, attributes in features:
        f = QgsFeature(result.fields())
        f.setGeometry(geometry)
        f.setAttributes(attributes)
        prepared.append(f)
    assert provider.addFeatures(prepared)[0]
    result.updateExtents()
    return result


def line(color, width):
    return QgsLineSymbol.createSimple({"line_color": color, "line_width": str(width)})


roads = save(layer(context_gpkg, "roads", "Roads"), "roads", "Road centrelines")
roads.renderer().setSymbol(line("#dce1e0", .12))
boundary = save(layer(context_gpkg, "study_area", "Boundary"), "boundary", "Study boundary")
boundary.renderer().setSymbol(QgsFillSymbol.createSimple({
    "style": "no", "outline_color": "#aab6bb", "outline_width": "0.2", "outline_style": "dash",
}))
towns = save(layer(context_gpkg, "settlements", "Settlements"), "settlements", "Settlements")
towns.setSubsetString('"POP_2024" >= 4000')
towns.renderer().setSymbol(QgsFillSymbol.createSimple({"style": "no", "outline_style": "no"}))
text_format = QgsTextFormat()
text_format.setFont(QFont("Arial"))
text_format.setSize(7.5)
text_format.setColor(QColor(ink))
buffer = QgsTextBufferSettings()
buffer.setEnabled(True)
buffer.setSize(.65)
buffer.setColor(QColor("white"))
text_format.setBuffer(buffer)
settings = QgsPalLayerSettings()
settings.fieldName = 'title("SETTLE")'
settings.isExpression = True
settings.setFormat(text_format)
towns.setLabeling(QgsVectorLayerSimpleLabeling(settings))
towns.setLabelsEnabled(True)
for item in (roads, boundary, towns):
    project.addMapLayer(item)

old = layer(ref / "split/split_SC1-2056.gpkg", "pipes", "Issued alignment")
alignment = save(old, "alignment", "Concept gravity alignment")
alignment.renderer().setSymbol(line("#879ba3", .16))
project.addMapLayer(alignment)
locations = {int(r["id"]): r for r in rows(results / "network_nodes.csv")}
original_stations = rows(ref / "named/stations.csv")
reference_shapes = {f["label"]: QgsGeometry(f.geometry()) for f in old.getFeatures()}
summaries = rows(results / "scenario_comparison.csv")
case_paths = {r["id"]: results / r["id"] / "pipes.csv" for r in summaries}


def point(id):
    row = locations[int(id)]
    return QgsGeometry.fromPointXY(QgsPointXY(float(row["x"]), float(row["y"])))


label_nodes = {r["label"]: int(r["id"]) for r in locations.values()}
station_data = []
for summary in summaries:
    key = summary["id"]
    for r in original_stations:
        if r["kind"] in ("plant inlet", "pump"):
            station_data.append((point(label_nodes[r["old"]]), [key, r["kind"], r["name"], r["old"]]))
    for r in rows(case_paths[key]):
        if r["is_pumped"] == "True" and r["role"] != "fixed_main":
            assert r["new_lift"] in ("True", "False")
            kind = "Added lift" if r["new_lift"] == "True" else "Retained lift"
            station_data.append((point(r["up"]), [key, kind, r["station"], locations[int(r["up"])]["label"]]))
save(memory("Point", "Stations", [(k, QVariant.String) for k in ("case_id", "kind", "station", "node")],
            station_data), "stations", "All modelled sites")


def marker(shape, color, size):
    return QgsMarkerSymbol.createSimple({
        "name": shape, "color": color, "size": str(size), "outline_color": "#ffffff", "outline_width": ".14",
    })


styles = (
    ("Added lift", "circle", rust), ("Retained lift", "triangle", "#6c4384"),
    ("pump", "diamond", azul), ("plant inlet", "square", green),
)
group = project.layerTreeRoot().addGroup("SC1 2056 slope alternatives")
case_layers = {}
for summary in summaries:
    key = summary["id"]
    l = layer(gpkg, "stations", summary["case"])
    l.setSubsetString(f'"case_id" = \'{key}\'')
    assert l.featureCount() == int(summary["stations"])+1
    l.setRenderer(QgsCategorizedSymbolRenderer("kind", [
        QgsRendererCategory(kind, marker(shape,color,
                            (.97 if int(summary["lift_count"]) > 500 else 1.6) if kind=="Added lift" else 2.15), kind)
        for kind, shape, color in styles
    ]))
    project.addMapLayer(l, False)
    group.addLayer(l).setItemVisibilityChecked(float(summary["floor_ls"])>0 and float(summary["tau"])==1)
    case_layers[key] = l


def label(layout, x, y, w, h, text, size=9, color=ink, bold=False):
    l = QgsLayoutItemLabel(layout)
    l.setText(text)
    font = QFont("Arial")
    font.setPointSizeF(size)
    font.setBold(bold)
    l.setFont(font)
    l.setFontColor(QColor(color))
    l.setMargin(0)
    layout.addLayoutItem(l)
    l.attemptMove(QgsLayoutPoint(x,y))
    l.attemptResize(QgsLayoutSize(w,h))
    return l


def rule(layout, x, y, w, h=.22, color="#bac5ca"):
    l = label(layout,x,y,w,h,"")
    l.setBackgroundColor(QColor(color))
    l.setBackgroundEnabled(True)


def new_layout(name, w, h, title, note):
    l = QgsPrintLayout(project)
    l.initializeDefaults()
    l.setName(name)
    l.pageCollection().pages()[0].setPageSize(QgsLayoutSize(w,h))
    l.renderContext().setDpi(240)
    label(l,8,6,w-16,5,"IBRI WASTEWATER NETWORK  /  SC1  /  2056 DESIGN CAPACITY",9,slate,True)
    label(l,8,11,w-16,9,title,19,ink,True)
    label(l,8,21,w-16,6,note,9.5,slate)
    rule(l,8,28,w-16)
    return l


def panel(layout, x, y, w, h, layers):
    m = QgsLayoutItemMap(layout)
    layout.addLayoutItem(m)
    m.attemptMove(QgsLayoutPoint(x,y))
    m.attemptResize(QgsLayoutSize(w,h))
    m.setCrs(project.crs())
    m.setLayers(layers)
    m.setKeepLayerSet(True)
    m.zoomToExtent(extent)
    m.setFrameEnabled(True)
    m.setFrameStrokeColor(QColor("#b6c2c6"))
    return m


def footer_scale(l,w,y,m):
    scale = 5_000_000/m.scale()
    x = w-54
    rule(l,x,y+6,scale,.34,ink)
    for position, caption in [(0,"0"),(.5,"2.5"),(1,"5")]:
        rule(l,x+position*scale,y+4.7,.23,1.7,ink)
        label(l,x+position*scale-2,y,6,4,caption,8)
    label(l,x+scale+4,y,8,4,"km",8)
    label(l,w-14,y-1,7,10,"N\n▲",9,ink,True)


def export(layout, file):
    project.layoutManager().addLayout(layout)
    e = QgsLayoutExporter(layout)
    settings = QgsLayoutExporter.PdfExportSettings()
    settings.forceVectorOutput = True
    if e.exportToPdf(str(out/f"{file}.pdf"),settings)!=QgsLayoutExporter.Success:
        raise RuntimeError(layout.name())
    img = QgsLayoutExporter.ImageExportSettings()
    img.dpi = 220
    if e.exportToImage(str(out/f"{file}.png"),img)!=QgsLayoutExporter.Success:
        raise RuntimeError(file)


# Plot counts follow the reference drainage direction and all transfers. They use the W21 connected plot count.
topo = rows(case_paths[summaries[0]["id"]])
counts = defaultdict(int,{int(r["node"]):int(r["connected_plots"]) for r in rows(results/"plot_assignments.csv")})
down, indegree = {}, defaultdict(int)
used = set()
for r in topo:
    u,d = int(r["up"]),int(r["dn"])
    assert u not in down
    down[u] = r["label"],d
    indegree[d] += 1
    used.update((u,d))
queue = deque(n for n in used if indegree[n] == 0)
count_by_pipe = {}
while queue:
    u = queue.popleft()
    if u in down:
        key,d = down[u]
        count_by_pipe[key] = counts[u]
        counts[d] += counts[u]
        indegree[d] -= 1
        if indegree[d] == 0:
            queue.append(d)
assert len(count_by_pipe) == len(topo)
data = [(r["label"],float(r["length_m"]),count_by_pipe[r["label"]]) for r in topo
        if r["label"] in reference_shapes and r["nominal"] == "200" and "->" not in r["label"]]
dn_sum = math.fsum(r[1] for r in data)
assert len(data)==17234
save(memory("LineString","DN200 plot count",[("pipe",QVariant.String),("plots",QVariant.Int),
            ("length_m",QVariant.Double)],[(reference_shapes[k],[k,n,m]) for k,m,n in data]),
     "dn200_plots","DN200 upstream plots")
thresholds = {}
pl = new_layout("01 – DN200 plot screening",420,297,"Map A1. DN200 gravity sewers by upstream plot count",
                "Equal-load plot-count check on the concept alignment. Modelled transfers carry plots into receiving sewers.")
for i,(tau,cut) in enumerate(((1,300),(1.5,1000))):
    x = 8 + i*205
    l = layer(gpkg,"dn200_plots",f"DN200 {tau:g} Pa plot screen")
    l.setRenderer(QgsCategorizedSymbolRenderer(
        f'CASE WHEN "plots" = 0 THEN \'zero\' WHEN "plots" <= {cut} THEN \'within\' ELSE \'over\' END',
        [QgsRendererCategory("zero",line("#83917d",.25),"Zero plots"),
         QgsRendererCategory("within",line(rust,.30),f"1 to {cut:,} plots"),
         QgsRendererCategory("over",line(azul,.80),f"Above {cut:,} plots")],
    ))
    project.addMapLayer(l)
    project.layerTreeRoot().findLayer(l.id()).setItemVisibilityChecked(False)
    label(pl,x,33,199,7,f"{tau:g} Pa  /  {cut:,}-plot screening cutoff",13,ink,True)
    m = panel(pl,x,43,199,175,[towns,l,boundary,roads])
    lo = math.fsum(m for _,m,n in data if 1<=n<=cut)
    zero = math.fsum(m for _,m,n in data if n==0)
    hi = math.fsum(m for _,m,n in data if n>cut)
    strict = math.ceil((.0055*tau**1.23/.005)**(1/.461)*86400/float(
        json.loads((results/"load_basis.json").read_text())["unit_2031_lpd"]))
    at_cut = math.fsum(m for _,m,n in data if n>=cut)
    at_strict = math.fsum(m for _,m,n in data if n>=strict)
    thresholds[str(tau)] = dict(cutoff=cut, strict=strict, km_at_cut=at_cut/1000, km_strict=at_strict/1000,
                                pct_at_cut=100*at_cut/dn_sum,pct_strict=100*at_strict/dn_sum)
    for j,(name,value,color) in enumerate([(f"1–{cut:,} plots",lo,rust),
                                            (f"More than {cut:,} plots",hi,azul),("Zero plots",zero,"#83917d")]):
        yy = 227+8*j
        rule(pl,x,yy+2,9,.65 if j==1 else .30,color)
        label(pl,x+12,yy,173,6,f"{name}    {value/1000:,.1f} km",10,ink,True)
footer_scale(pl,420,258,m)
rule(pl,8,271,404)
label(pl,8,275,404,7,f"DN200 reference gravity length {dn_sum/1000:,.1f} km.  /  WGS 84 / UTM 40N.  /  1:{m.scale():,.0f} at A3.",9,slate)
export(pl,"plot_counts")
(results/"plot_screen.json").write_text(json.dumps({"dn200_km":dn_sum/1000,"thresholds":thresholds},indent=2),encoding="utf-8")

for sheet in range(3):
    items = summaries[sheet*6:sheet*6+6]
    l = new_layout(f"{sheet+2:02d} – Station comparisons {sheet+1}",297,420,
                   f"Map A{sheet+2}. Station comparisons ({sheet+1} of 3)",
                   "The columns compare tractive tensions on the same map extent and scale.")
    for x,color,name in ((8,azul,"1 Pa"),(151.5,rust,"1.5 Pa")):
        rule(l,x,32,137.5,8,color)
        label(l,x+3,32.7,131,7,name,13,"#ffffff",True)
    for i,r in enumerate(items):
        x,y=8+(i%2)*143.5,45+(i//2)*112
        label(l,x,y,137.5,6,r["case"],11,ink,True)
        label(l,x,y+6,137.5,5,
              f'{int(r["stations"]):,} stations   /   {int(r["lift_count"]):,} lifts   /   '
              f'{int(r["fixed_pumps"])} fixed pumps',9,slate)
        m = panel(l,x,y+12,137.5,78,[towns,case_layers[r["id"]],alignment,boundary,roads])
        label(l,x,y+91,137.5,5,
              f'{float(r["max_depth_m"]):.2f} m maximum depth   /   '
              f'{int(r["fixed_over_165"])} fixed pumps over 16.5 m',9,slate)
    rule(l,8,390,281)
    for i,(mark,text,color) in enumerate((("●","Added lift",rust),("▲","Retained lift","#6c4384"),
                                          ("◆","Fixed pump",azul),("■","Plant inlet",green))):
        label(l,8+i*46,393,45,5,f"{mark}  {text}",9,color,True)
    footer_scale(l,297,392,m)
    label(l,8,405,281,6,
          f"Base lines show the concept gravity alignment.  /  WGS 84 / UTM 40N.  /  1:{m.scale():,.0f} at A3.",8,slate)
    export(l,f"stations_{sheet+1}")

project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(extent,project.crs()))
project.setFileName(str(out/"Ibri_SC1_design_maps.qgz"))
assert project.write()
