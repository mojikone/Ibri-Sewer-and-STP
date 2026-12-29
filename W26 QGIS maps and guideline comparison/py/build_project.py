"""The one QGIS project of the package (relative paths), with styles, stacked labels, flow arrows, plain field names and one-click views.
Run with QGIS's python:  "C:/Program Files/QGIS 3.44.8/bin/python-qgis-ltr.bat" build_project.py"""
import json, os, re, sys
from pathlib import Path
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase
from qgis.core import *
W = Path(__file__).resolve().parent.parent; Q = W / "OUTPUT" / "1 QGIS"; L = Q / "layers"; OUT = Q / "Ibri sewer project.qgz"
app = QgsApplication([], False); app.initQgis()
for n in ("arial.ttf", "arialbd.ttf"): QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + n)
P = QgsProject.instance(); P.setCrs(QgsCoordinateReferenceSystem("EPSG:32640")); P.setTitle("Ibri sewer, treated effluent and STP"); P.setFilePathStorage(Qgis.FilePathType.Relative)
SC = {"SC1": "treatment at STP-1", "SC2": "treatment at STP-2", "SC3": "treatment at STP-1 and STP-3", "SC4": "treatment at STP-2 and STP-3"}
# the colours of the SewerGEMS drawing: pipes by size, manholes by depth
DN = [("DN200", 0, 200, "#2f9e44", 0.30), ("DN250 to DN450", 201, 450, "#15aabf", 0.55), ("DN500 to DN630", 451, 630, "#1c4fd6", 0.80), ("DN710 to DN1100", 631, 1100, "#c026d3", 1.05), ("DN1200 to DN1800", 1101, 9999, "#e03131", 1.40)]
ALIAS = {"Length_m": "Length (m)", "DN_mm": "Diameter DN (mm)", "Inside_dia_mm": "Inside diameter (mm)", "Slope_pct": "Slope (%)", "Invert_up_m": "Invert, start (m)", "Invert_down_m": "Invert, end (m)", "Cover_up_m": "Cover, start (m)", "Cover_down_m": "Cover, end (m)",
         "Full_capacity_Ls": "Full pipe capacity (L/s)", "Drop_at_end_m": "Drop at end manhole (m)", "Tractive_2031_Pa": "Tractive stress 2031 (Pa)", "Ground_m": "Ground level (m)", "Invert_m": "Invert level (m)", "Depth_m": "Depth (m)", "Diameter_mm": "Manhole diameter (mm)",
         "Manhole_type": "Manhole type (PAM-STD-413)", "Pipes_in": "Incoming pipes", "Outlet_DN_mm": "Outgoing pipe DN (mm)", "Drops": "Number of drops (0.6 m or more)", "Drop_1_m": "Drop 1, biggest (m)", "Drop_2_m": "Drop 2 (m)", "Drop_3_m": "Drop 3 (m)", "Force_main_m": "Force main (m)",
         "Area_km2": "Area (km²)", "Occupancy_rate": "Occupancy rate (people per property)", "Density_per_km2": "Density 2026 (people per km²)", "Year_full": "Year when full", "Properties_per_plot": "Properties per plot", "Area_ha": "Area (ha)", "Area_m2": "Area (m²)", "Properties": "Existing properties (domestic meters)", "Ground_up_m": "Ground, start (m)", "Ground_down_m": "Ground, end (m)"}


def alias(n):
    if n in ALIAS: return ALIAS[n]
    for a, b in ((r"^Flow_(\d+)_Ls$", r"Flow \1 (L/s)"), (r"^Velocity_(\d+)_ms$", r"Velocity \1 (m/s)"), (r"^dD_(\d+)_pct$", r"d/D \1 (%)"), (r"^Flow_(\d+)_m3d$", r"Wastewater flow \1 (m³/day)"), (r"^Demand_(\d+)_m3d$", r"Demand \1 (m³/day)"), (r"^Density_(\d+)_per_km2$", r"Density \1 (people per km²)")):
        if re.match(a, n): return re.sub(a, b, n)
    return n.replace("_", " ")


def vec(file, layer, title, only=""):
    l = QgsVectorLayer(f"{file}|layername={layer}" + (f"|subset={only}" if only else ""), title, "ogr"); assert l.isValid(), (file, layer)
    for i, f in enumerate(l.fields()):
        if f.name() == "fid":
            c = l.attributeTableConfig(); c.update(l.fields()); cols = c.columns()
            for k in cols:
                if k.name == "fid": k.hidden = True
            c.setColumns(cols); l.setAttributeTableConfig(c); l.setEditorWidgetSetup(i, QgsEditorWidgetSetup("Hidden", {}))
        else: l.setFieldAlias(i, alias(f.name()))
    l.setReadOnly(True); return l


def line(c, w, style="solid"): return QgsLineSymbol.createSimple({"color": c, "width": str(w), "capstyle": "round", "joinstyle": "round", "line_style": style})
def fill(c, o="#555555", w=0.1, alpha=1.0, style="solid"):
    s = QgsFillSymbol.createSimple({"color": c, "outline_color": o, "outline_width": str(w), "style": style}); s.setOpacity(alpha); return s
def mark(shape, c, size, o="#222222", w=0.2): return QgsMarkerSymbol.createSimple({"name": shape, "color": c, "size": str(size), "outline_color": o, "outline_width": str(w)})
def cats(field, items, sym): return QgsCategorizedSymbolRenderer(field, [QgsRendererCategory(v, sym(*a), t) for v, t, *a in items])


def labels(l, expr, size, colour="#1b1b1b", bold=False, minscale=0, place=None, line_place=False, priority=None, buffer=0.7, off=0.6):
    s = QgsPalLayerSettings(); s.fieldName = expr; s.isExpression = True; f = QgsTextFormat(); ft = QFont("Arial"); ft.setBold(bold); f.setFont(ft); f.setSize(8); f.setSizeUnit(Qgis.RenderUnit.Points); f.setColor(QColor(colour)); f.setLineHeight(0.92)
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(buffer); b.setColor(QColor("white")); f.setBuffer(b); s.setFormat(f)
    pr = s.dataDefinedProperties(); pr.setProperty(QgsPalLayerSettings.Property.Size, QgsProperty.fromExpression(size))
    if priority: pr.setProperty(QgsPalLayerSettings.Property.Priority, QgsProperty.fromExpression(priority))
    s.setDataDefinedProperties(pr); s.multilineAlign = Qgis.LabelMultiLineAlignment.Center if line_place else Qgis.LabelMultiLineAlignment.Left
    if line_place: s.placement = Qgis.LabelPlacement.Line; s.lineSettings().setPlacementFlags(Qgis.LabelLinePlacementFlag.AboveLine | Qgis.LabelLinePlacementFlag.BelowLine | Qgis.LabelLinePlacementFlag.MapOrientation); s.dist = off; s.distUnits = Qgis.RenderUnit.Millimeters
    elif place is not None: s.placement = place; s.dist = off; s.distUnits = Qgis.RenderUnit.Millimeters
    if minscale: s.scaleVisibility = True; s.minimumScale = minscale; s.maximumScale = 1
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)


def pipe_symbol(c, w):
    s = line(c, w); s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth, QgsProperty.fromExpression(f"{w} * clamp(0.75, 12000/@map_scale, 1.8)"))
    h = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.ArrowHeadFilled, 2.2 + w); h.setColor(QColor(c if w < 0.5 else "#ffffff")); h.setStrokeColor(QColor("#1b1b1b")); h.setStrokeWidth(0.1 if w < 0.5 else 0.25)
    m = QgsMarkerLineSymbolLayer(True, 1.0); m.setPlacements(Qgis.MarkerLinePlacement.CentralPoint); m.setSubSymbol(QgsMarkerSymbol([h]))
    m.setDataDefinedProperty(QgsSymbolLayer.PropertyLayerEnabled, QgsProperty.fromExpression("@map_scale <= 20000")); s.appendSymbolLayer(m); return s


WIDTH = "(CASE " + " ".join(f'WHEN "DN_mm" <= {b} THEN {w}' for _, a, b, _, w in DN) + " END)"
def sized(c, arrow=True, k=1.0):      # a line in one colour, as thick as the pipe is large
    s = pipe_symbol(c, 0.45) if arrow else line(c, 0.45); s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth, QgsProperty.fromExpression(f"{k} * {WIDTH} * clamp(0.75, 12000/@map_scale, 1.8)")); return s


def ramp(c, n):      # n colours along the given stops
    c = [QColor(x) for x in c]; o = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(c) - 1); j = min(int(t), len(c) - 2); f = t - j; o.append(QColor(*[round(getattr(c[j], a)() * (1 - f) + getattr(c[j + 1], a)() * f) for a in ("red", "green", "blue")]).name())
    return o


# one colour for each pumping station; its lift stations go from light to dark in the same colour, the station itself is the darkest
PUMP = {"P1": "#e8590c", "P2": "#2b8a3e", "P3": "#b08900", "P4": "#081d58", "P5": "#c92a2a", "P6": "#d6336c", "P7": "#7f4f24", "P8": "#495057", "P9": "#f03e3e", "P10": "#66a80f", "P11": "#9775fa", "P12": "#7b2cbf", "P13": "#12b886", "P14": "#a61e4d", "P15": "#0c8599"}
LIFT = {"P1": ["#ffa94d"], "P4": ramp(["#9bdcec", "#41a8dc", "#2468c8", "#1b3f9c"], 8)}
def shade(n): a, _, b = n.partition("L"); return LIFT[a][int(b) - 1] if b else PUMP[a]
def order(n): a, _, b = n.partition("L"); return int(a[1:]), int(b or 0)


def tip(l, title, rows): l.setDisplayExpression(f'"{title}"'); l.setMapTipTemplate(f"<b>[% \"{title}\" %]</b><br>" + "<br>".join(f"{t}: [% coalesce({e}, '-') %]" for t, e in rows))


DEEP = 'max("Cover_up_m", "Cover_down_m") + "Inside_dia_mm" / 1000'; DEPTHS = [("Up to 3 m", 0, 3, "#74c476"), ("3 to 6 m", 3, 6, "#41b6c4"), ("6 to 9 m", 6, 9, "#2c7fb8"), ("9 to 12 m", 9, 12, "#f59f00"), ("Deeper than 12 m", 12, 99, "#e03131")]
CLEAN = [("DN200, at 0.50 % or steeper", '"DN_mm" <= 200', "#adb5bd"), ("Above DN200, 0.75 m/s or more", '"DN_mm" > 200 AND "Velocity_2031_ms" >= 0.75', "#1a9850"), ("Above DN200, below 0.75 m/s, tractive stress 1 Pa or more", '"DN_mm" > 200 AND "Velocity_2031_ms" < 0.75', "#f76707")]
def rules(l, items):
    r = QgsRuleBasedRenderer(QgsRuleBasedRenderer.Rule(None)); [r.rootRule().appendChild(QgsRuleBasedRenderer.Rule(s, filterExp=e, label=t)) for t, e, s in items]; l.setRenderer(r); return l
def stations_of(l): return sorted(l.uniqueValues(l.fields().indexOf("Subnetwork")), key=order)


def pipes(f, y, by="size"):
    l = vec(f, "pipes", {"size": "Pipes", "station": "Pipes by pumping station (thickness: pipe size)", "clean": "Pipes, self-cleansing at the 2031 peak", "depth": "Pipes by depth to invert"}[by])
    if by == "size": l.setRenderer(QgsGraduatedSymbolRenderer("DN_mm", [QgsRendererRange(a - 0.5, b + 0.5, pipe_symbol(c, w), n) for n, a, b, c, w in DN]))
    if by == "station": l.setRenderer(cats("Subnetwork", [(n, n + (", lift station" if "L" in n else ""), shade(n)) for n in stations_of(l)], sized))
    if by == "clean": rules(l, [(t, e, sized(c)) for t, e, c in CLEAN])
    if by == "depth": l.setRenderer(QgsGraduatedSymbolRenderer(DEEP, [QgsRendererRange(a, b, sized(c), t) for t, a, b, c in DEPTHS]))
    labels(l, "'L ' || format_number(\"Length_m\",1) || ' m\\nDN' || \"DN_mm\" || '\\nS ' || format_number(\"Slope_pct\",3) || ' %'", "round(clamp(6, 6.5*5000/@map_scale, 10),1)", "#123a6b", minscale=15000, line_place=True, priority="scale_linear(\"DN_mm\",200,1200,7,10)", buffer=0.5)
    tip(l, "Label", [("From - to", '"Start_manhole" || \' - \' || "End_manhole"'), ("DN", '"DN_mm"'), ("Length (m)", '"Length_m"'), ("Slope (%)", '"Slope_pct"'), ("Inverts (m)", '"Invert_up_m" || \' - \' || "Invert_down_m"'), (f"Flow {y} (L/s)", f'"Flow_{y}_Ls"'), (f"Velocity {y} (m/s)", f'"Velocity_{y}_ms"'), (f"d/D {y} (%)", f'"dD_{y}_pct"')]); return l


def manholes(f, y):
    l = vec(f, "manholes", "Manholes")
    def sym(c, z):
        s = mark("circle", c, z, "#1b1b1b", 0.15); r = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle, z + 1.3); r.setColor(QColor(0, 0, 0, 0)); r.setStrokeColor(QColor("#f76707")); r.setStrokeWidth(0.45); r.setDataDefinedProperty(QgsSymbolLayer.PropertyLayerEnabled, QgsProperty.fromExpression('"Drops" > 0')); s.appendSymbolLayer(r); return s
    l.setRenderer(QgsGraduatedSymbolRenderer("Depth_m", [QgsRendererRange(0, 6, sym("#51cf66", 1.5), "Up to 6 m deep (orange ring: drop of 0.6 m or more)"), QgsRendererRange(6, 12, sym("#339af0", 1.9), "6 to 12 m deep"), QgsRendererRange(12, 99, sym("#e03131", 2.3), "Deeper than 12 m")]))
    l.setScaleBasedVisibility(True); l.setMinimumScale(25000); l.setMaximumScale(1)
    labels(l, "'G ' || format_number(\"Ground_m\",2) || '\\nI ' || format_number(\"Invert_m\",2) || '\\nD ' || format_number(\"Depth_m\",2) || if(\"Drops\">0, '\\nDrop ' || format_number(\"Drop_1_m\",2), '')", "round(clamp(5.8, 6*5000/@map_scale, 9.5),1)", "#7a2e00", minscale=12500, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority='if("Drops">0,6,4)', buffer=0.5, off=0.8)
    tip(l, "Label", [("Ground (m)", '"Ground_m"'), ("Invert (m)", '"Invert_m"'), ("Depth (m)", '"Depth_m"'), ("Diameter (mm)", '"Diameter_mm"'), ("Incoming pipes", '"Pipes_in"'), ("Drops", '"Drops"'), ("Biggest drop (m)", '"Drop_1_m"'), (f"Flow {y} (L/s)", f'"Flow_{y}_Ls"')]); return l


def stations(f, y):
    l = vec(f, "stations", "Pumping and lift stations"); l.setRenderer(cats("Type", [("STP inlet", "STP inlet pumping station", "square", "#1b7f3b", 4.2), ("Pumping station", "Pumping station", "circle", "#e03131", 3.6), ("Lift station", "Lift station", "triangle", "#1c4fd6", 3.6)], lambda a, b, c: mark(a, b, c, "#ffffff", 0.35)))
    labels(l, '"Name"', "round(clamp(8, 8*40000/@map_scale, 20),1)", "#1b1b1b", True, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="10", buffer=0.9, off=1.2); tip(l, "Name", [("Type", '"Type"'), ("Delivers to", '"Delivers_to"'), ("Depth (m)", '"Depth_m"'), (f"Flow {y} (L/s)", f'"Flow_{y}_Ls"')]); return l


def mains(f):
    l = vec(f, "force_mains", "Force mains"); s = line("#5f3dc4", 0.7, "dash"); l.setRenderer(QgsSingleSymbolRenderer(s)); return l


TOP = P.layerTreeRoot(); REPORT = TOP.addGroup("Report maps"); root = TOP.addGroup("All layers"); ALL = {}
def add(group, layer, key, on=True, expand=False):
    P.addMapLayer(layer, False); n = group.addLayer(layer); n.setItemVisibilityChecked(on); n.setExpanded(expand); ALL[key] = layer; return n


net = root.addGroup("Sewer network")
for sc in SC:
    g = net.addGroup(f"{sc}: {SC[sc]}")
    for y in (2056, 2051, 2061):
        k = f"{sc}-{y}"; f = L / "Sewer network" / f"{k}.gpkg"; h = g.addGroup(f"{sc}, design year {y}"); on = k == "SC1-2056"
        add(h, stations(f, y), k + " st"); add(h, mains(f), k + " fm"); add(h, manholes(f, y), k + " mh"); add(h, pipes(f, y), k + " p", expand=on); [add(h, pipes(f, y, b), f"{k} {b}", False) for b in ("station", "clean", "depth")]; h.setItemVisibilityChecked(on); h.setExpanded(on)
    g.setItemVisibilityChecked(sc == "SC1"); g.setExpanded(sc == "SC1")
h = net.addGroup("Laid out, not designed (terrain)"); n = L / "Sewer network" / "Not designed.gpkg"
l = vec(n, "manholes", "Manholes, not designed"); l.setRenderer(QgsSingleSymbolRenderer(mark("circle", "#ffffff", 1.3, "#868e96", 0.3))); l.setScaleBasedVisibility(True); l.setMinimumScale(25000); add(h, l, "nd mh")
l = vec(n, "pipes", "Pipes, not designed"); l.setRenderer(QgsSingleSymbolRenderer(line("#868e96", 0.45, "dash"))); add(h, l, "nd p"); h.setItemVisibilityChecked(False); h.setExpanded(False)

te = root.addGroup("Treatment plants and treated effluent"); T = L / "7 Treatment and treated effluent.gpkg"
l = vec(T, "STP_sites", "Treatment plant sites"); l.setRenderer(cats("Used_in", [("Assessed, not selected", "Site assessed, not selected", "#ced4da", 4.0)], lambda c, z: mark("square", c, z)));
l.setRenderer(QgsRuleBasedRenderer(QgsRuleBasedRenderer.Rule(None))); r0 = l.renderer().rootRule()
r0.appendChild(QgsRuleBasedRenderer.Rule(mark("star", "#f59f00", 6.5, "#1b1b1b", 0.3), filterExp="\"Used_in\" <> 'Assessed, not selected'", label="Site used in a scenario")); r0.appendChild(QgsRuleBasedRenderer.Rule(mark("star", "#ced4da", 4.5, "#495057", 0.3), filterExp="\"Used_in\" = 'Assessed, not selected'", label="Site assessed, not selected"))
labels(l, '"Name"', "10", "#7a4b00", True, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="10", buffer=0.9, off=1.8); add(te, l, "stp")
l = vec(T, "TE_customers", "Treated effluent customers"); l.setRenderer(QgsSingleSymbolRenderer(mark("circle", "#12b886", 2.8, "#ffffff", 0.3))); labels(l, '"Customer"', "7.5", "#087f5b", minscale=100000, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, off=1.0); add(te, l, "te cust", False)
for sc in SC:
    l = vec(T, f"TE_network_{sc}", f"Treated effluent network {sc}"); l.setRenderer(cats("Supplied_from", [(s, f"Supplied from {s}", c, 0.8) for s, c in (("STP-1", "#0b7285"), ("STP-2", "#d9480f"), ("STP-3", "#5c940d")) if l.fields().indexOf("Supplied_from") >= 0 and s in l.uniqueValues(l.fields().indexOf("Supplied_from"))], line))
    labels(l, "'DN' || \"DN_mm\"", "7.5", "#0b3d44", minscale=60000, line_place=True); add(te, l, "te " + sc, False)
te.setExpanded(False)

bs = root.addGroup("Boundary and settlements"); B = L / "1 Boundary and settlements.gpkg"
l = vec(B, "Study_area", "Study area boundary"); l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#c92a2a", "outline_width": "0.8", "outline_style": "dash dot"}))); add(bs, l, "bnd")
for lay, t, c, k, on in (("Modified_settlements", "Settlements, modified boundaries", "#495057", "set mod", True), ("Original_settlements", "Settlements, original boundaries", "#e8590c", "set org", False)):
    l = vec(B, lay, t); l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": c, "outline_width": "0.35"}))); labels(l, '"Settlement"', "round(clamp(7.5, 8*120000/@map_scale, 13),1)", c, True, place=Qgis.LabelPlacement.Horizontal, priority="4"); l.setDisplayExpression('"Settlement"'); add(bs, l, k, on)
    if lay == "Original_settlements": l.setFieldAlias(l.fields().indexOf("Population_2026"), "Population 2026 (as received)")

ip = root.addGroup("Identified projects"); I = L / "8 Identified projects.gpkg"
for lay, t, k in (("Planned_resort", "Planned resort", "ip r"), ("Project_sites", "Identified project sites", "ip")):
    l = vec(I, lay, t); l.setRenderer(QgsSingleSymbolRenderer(mark("diamond", "#c2255c", 4, "#ffffff", 0.3) if k == "ip r" else fill("#f783ac", "#c2255c", 0.5, 0.55))); labels(l, '"Name"', "round(clamp(7.5, 8*100000/@map_scale, 12),1)", "#a61e4d", True, minscale=200000, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint if k == "ip r" else Qgis.LabelPlacement.Horizontal); add(ip, l, k)
ip.setItemVisibilityChecked(False); ip.setExpanded(False)

pm = root.addGroup("Plots and meters"); G = L / "2 Plots and meters.gpkg"
l = vec(G, "Electricity_meters", "Electricity meters"); l.setRenderer(cats("Meter_type", [("Domestic", "Domestic", "#4dabf7"), ("Commercial", "Commercial", "#f76707"), ("Government", "Government", "#9c36b5"), ("Industrial", "Industrial", "#7f1d1d"), ("Agricultural", "Agricultural", "#37b24d")], lambda c: mark("circle", c, 1.5, "#ffffff", 0.12))); add(pm, l, "meters", False)
l = vec(G, "Plots", "Land use plots"); USE = [("Residential", "#ffe066"), ("Residential-Commercial", "#ffa94d"), ("Commercial", "#f03e3e"), ("Government", "#4dabf7"), ("Industrial", "#9775fa"), ("Agricultural", "#8ce99a"), ("Heritage", "#a98467"), ("Vacant", "#f1f3f5")]
l.setRenderer(cats("Current_use", [(u, u if u != "Vacant" else "Vacant (proposed plots)", c) for u, c in USE], lambda c: fill(c, "#868e96", 0.08))); l.setDisplayExpression("'Plot ' || \"Plot_no\""); tip(l, "Plot_no", [("Use", '"Current_use"'), ("Status", '"Status"'), ("Settlement", '"Settlement"'), ("People 2056", '"Population_2056"'), ("Flow 2056 (m³/day)", '"Flow_2056_m3d"')]); add(pm, l, "plots", False)

pq = pm.addGroup("Average wastewater flow of each plot (m³/day)"); QC = [("No flow", None, None, "#f1f3f5")] + [(t, a, b, c) for (t, a, b), c in zip((("Up to 0.1", 0, .1), ("0.1 to 0.25", .1, .25), ("0.25 to 0.5", .25, .5), ("0.5 to 1", .5, 1), ("1 to 2", 1, 2), ("2 to 4", 2, 4), ("4 to 8", 4, 8), ("More than 8", 8, 9999)), ("#d7eef8", "#a6d8ee", "#6cb9e2", "#3b92cf", "#1f69b3", "#134a92", "#5b2a86", "#a3195b"))]
for y in (2031, 2051, 2056, 2061):
    l = vec(G, "Plots", f"Average flow of each plot, {y} (m³/day)"); q = f'"Flow_{y}_m3d"'; rules(l, [(t, f"{q} = 0" if a is None else f"{q} > {a} AND {q} <= {b}", fill(c, "#adb5bd" if a is None else c, 0.06)) for t, a, b, c in QC]); l.setDisplayExpression("'Plot ' || \"Plot_no\""); tip(l, "Plot_no", [("Status", '"Status"'), ("Use", '"Planned_use"'), (f"People {y}", f'"Population_{y}"'), (f"Flow {y} (m³/day)", q)])
    labels(l, f"format_number({q}, 2)", "round(clamp(6, 6.5*2500/@map_scale, 9),1)", "#123a6b", minscale=4000, place=Qgis.LabelPlacement.Horizontal, buffer=0.5); add(pq, l, f"flow {y}", y == 2056)
pq.setItemVisibilityChecked(False); pq.setExpanded(False)

ea = root.addGroup("Existing networks"); E = L / "6 Existing assets.gpkg"; ST = [("Constructed", "Constructed", "#7c2d12", 0.55, "solid"), ("Proposed in the master plan", "Proposed in the master plan (not approved)", "#e599f7", 0.55, "dash")]
for lay, t, k in (("Gravity_sewers", "Existing gravity sewers", "ex g"), ("Rising_mains", "Existing rising mains", "ex r"), ("Treated_effluent_mains", "Treated effluent mains", "ex t")):
    l = vec(E, lay, t); w = {"ex g": 0.45, "ex r": 0.9, "ex t": 0.9}[k]; v = l.uniqueValues(l.fields().indexOf("Status")); l.setRenderer(cats("Status", [(a, b, {"ex t": "#2b8a3e"}.get(k, c), w, s) for a, b, c, _, s in ST if a in v], line)); add(ea, l, k)
l = vec(E, "Treated_effluent_pumping_station", "Treated effluent pumping station"); l.setRenderer(cats("Status", [("Proposed in the master plan", "Proposed in the master plan (not approved)", "#e599f7")], lambda c: mark("triangle", c, 3.6, "#1b1b1b", 0.25))); add(ea, l, "ex ps")
l = vec(E, "Existing_STP_structures", "Existing STP structures"); l.setRenderer(QgsSingleSymbolRenderer(fill("#ffd8a8", "#7c2d12", 0.3))); labels(l, '"Structure"', "7.5", minscale=5000); add(ea, l, "ex stp")
l = vec(E, "Water_facilities", "Water facilities"); l.setRenderer(QgsSingleSymbolRenderer(mark("diamond", "#1971c2", 3, "#ffffff", 0.3))); labels(l, '"Facility"', "7.5", "#1864ab", minscale=100000, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint); add(ea, l, "w f", False)
l = vec(E, "Water_mains", "Water mains"); l.setRenderer(cats("Type", [("Transmission Mains", "Transmission mains", "#1864ab", 0.8), ("Distribution Mains", "Distribution mains", "#74c0fc", 0.4)], line)); add(ea, l, "w m", False)
l = vec(E, "Water_laterals", "Water laterals"); l.setRenderer(QgsSingleSymbolRenderer(line("#a5d8ff", 0.25))); add(ea, l, "w l", False); ea.setItemVisibilityChecked(False); ea.setExpanded(False)

rd = root.addGroup("Roads"); l = vec(L / "3 Roads.gpkg", "Roads", "Roads by class"); RC = [("Class 01", "#6b4f3a", 0.55), ("Class 02", "#9c7a5b", 0.45), ("Class 04", "#b9a48f", 0.35), ("Class 05", "#ced4da", 0.18)]
l.setRenderer(cats("Class", [(c, c, a, b) for c, a, b in RC], line)); labels(l, '"Road_name"', "7", "#6b4f3a", minscale=15000, line_place=True); add(rd, l, "roads")

fh = root.addGroup("Flood hazard"); HZ = ["#5b9dff", "#8fd8ff", "#5cf5f5", "#66f05f", "#ffee4d", "#ff6b6b"]; HT = ["H1 generally safe", "H2 unsafe for small vehicles", "H3 unsafe for vehicles, children and the elderly", "H4 unsafe for people and vehicles", "H5 buildings vulnerable to damage", "H6 buildings vulnerable to failure"]
for t in (100, 10, 25, 50, 500):
    r = QgsRasterLayer(str(L / "4 Flood hazard" / f"Flood hazard {t}-year.tif"), f"Flood hazard, {t}-year return period"); assert r.isValid()
    r.setRenderer(QgsPalettedRasterRenderer(r.dataProvider(), 1, [QgsPalettedRasterRenderer.Class(i + 1, QColor(HZ[i]), HT[i]) for i in range(6)])); r.setOpacity(0.8); add(fh, r, f"hz {t}", t == 100)
fh.setItemVisibilityChecked(False); fh.setExpanded(False)
sg = root.addGroup("Streams and catchments"); S4 = L / "4 Streams and catchments.gpkg"
l = vec(S4, "Streams", "Streams"); l.setRenderer(QgsGraduatedSymbolRenderer("Stream_order", [QgsRendererRange(a - 0.5, b + 0.5, line("#1971c2", w), t) for a, b, w, t in ((1, 2, 0.12, "Order 1 to 2"), (3, 4, 0.3, "Order 3 to 4"), (5, 6, 0.6, "Order 5 to 6"), (7, 8, 1.0, "Order 7 to 8"))])); add(sg, l, "streams")
l = vec(S4, "Upstream_catchments", "Upstream catchments"); l.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#364fc7", "outline_width": "0.6"}))); labels(l, '"Catchment"', "9", "#364fc7", True); add(sg, l, "catch"); sg.setItemVisibilityChecked(False); sg.setExpanded(False)

tr = root.addGroup("Terrain")
r = QgsRasterLayer(str(L / "5 Terrain" / "Terrain 2 m.tif"), "Ground level (m)"); assert r.isValid(); stops = [(280, "#2b8a3e"), (320, "#8ce99a"), (360, "#fff3bf"), (400, "#ffd8a8"), (450, "#e8a15c"), (550, "#a0602f"), (800, "#f1f3f5")]
fn = QgsColorRampShader(280, 800, None, Qgis.ShaderInterpolationMethod.Linear); fn.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), f"{v} m") for v, c in stops]); ls = QgsColorRampLegendNodeSettings(); ls.setUseContinuousLegend(False); fn.setLegendSettings(ls); sh = QgsRasterShader(); sh.setRasterShaderFunction(fn); pr = QgsSingleBandPseudoColorRenderer(r.dataProvider(), 1, sh); pr.setClassificationMin(280); pr.setClassificationMax(800); r.setRenderer(pr); r.setOpacity(0.6); add(tr, r, "dem")
r = QgsRasterLayer(str(L / "5 Terrain" / "Hillshade 2 m.tif"), "Hillshade"); assert r.isValid(); add(tr, r, "hill"); tr.setItemVisibilityChecked(False); tr.setExpanded(False)
r = QgsRasterLayer("type=xyz&url=https://mt1.google.com/vt/lyrs%3Dy%26x%3D%7Bx%7D%26y%3D%7By%7D%26z%3D%7Bz%7D&zmax=20&zmin=0", "Satellite image (needs internet)", "wms"); r.setOpacity(0.6); add(root, r, "sat", False)


exec(open(Path(__file__).with_name("report_maps_group.py"), encoding="utf-8").read())


# one-click views (View > Map themes): which layers each shows
BASE = ["bnd", "roads"]; NET = lambda c: [f"{c} st", f"{c} fm", f"{c} mh", f"{c} p"]; ONE = lambda c, b: [f"{c} st", f"{c} fm", f"{c} {b}", "stp", "set mod"]
T4 = [f"{s}-2056" for s in SC]
V = [(f"Sewer network {c}", NET(c) + ["stp", "set mod"]) for c in T4] + [(f"Sewers by pumping station {c}", ONE(c, "station")) for c in T4] + [(f"Self-cleansing at the 2031 peak {c}", ONE(c, "clean")) for c in T4] + [(f"Sewers by depth {c}", ONE(c, "depth")) for c in T4]
V += [(f"Average flow of each plot {y}", [f"flow {y}", "set mod"]) for y in (2031, 2051, 2056, 2061)]
V += [("Land use plots", ["plots", "set mod"]), ("Electricity meters", ["meters", "set mod"]), ("Settlements, original and modified", ["set mod", "set org"]), ("Flood hazard 100-year", ["hz 100", "SC1-2056 st", "SC1-2056 p", "stp"]), ("Terrain", ["dem", "hill", "set mod"]), ("Existing networks", ["ex g", "ex r", "ex t", "ex ps", "ex stp", "set mod"]), ("Water network", ["w f", "w m", "w l", "set mod"])]
V += [(f"Treated effluent {sc}", [f"te {sc}", "te cust", "stp"]) for sc in SC] + [("Streams and catchments", ["streams", "catch"]), ("Identified projects", ["ip", "ip r", "set mod"])]
V = {f"{i + 1:02d} {t}": k for i, (t, k) in enumerate(V)}; model = QgsLayerTreeModel(TOP); saved = [(g, g.itemVisibilityChecked()) for g in root.findGroups(True)]; states = [(n, n.itemVisibilityChecked()) for n in root.findLayers()]; FIG = {n.layerId() for n in REPORT.findLayers()}
def show(keys):
    ids = {ALL[k].id() for k in keys}
    for g in root.findGroups(True): g.setItemVisibilityChecked(any(n.layerId() in ids for n in g.findLayers()))
    for n in root.findLayers(): n.setItemVisibilityChecked(n.layerId() in ids)
for t, ks in V.items():
    show(BASE + ks); rec = QgsMapThemeCollection.createThemeFromCurrentState(TOP, model); R = rec.layerRecords()
    for r in R:
        if r.layer() and r.layer().id() in FIG: r.isVisible = True      # a view must not untick the layers inside the report maps: their group is off, so nothing of them is drawn
    rec.setLayerRecords(R); P.mapThemeCollection().insert(t, rec)
for g, v in saved: g.setItemVisibilityChecked(v)
for n, v in states: n.setItemVisibilityChecked(v)
b = ALL["bnd"].extent(); b.scale(1.05); P.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(b, P.crs())); P.viewSettings().setMapScales([500, 1000, 2500, 5000, 7500, 10000, 25000, 50000, 100000, 200000]); P.viewSettings().setUseProjectScales(True)
P.setTrustLayerMetadata(True); P.setFileName(str(OUT)); assert P.write(); print(OUT, len(P.mapLayers()), "layers", len(P.mapThemeCollection().mapThemes()), "views", round(OUT.stat().st_size / 1e6, 2), "MB")
