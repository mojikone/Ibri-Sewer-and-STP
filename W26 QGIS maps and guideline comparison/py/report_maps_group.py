# Part of build_project.py (executed inside it): the group "Report maps", one subgroup for each map of the report, in the report's colours.
# Boundary, settlements and satellite picture are shared by all figures (repeated 48 times they made the project slow to open). Only one figure can be on at a time.
NAMES = {re.match(r"Figure (\d-\d\d)", n)[1]: os.path.splitext(n)[0] for n in sorted(os.listdir(W / "OUTPUT" / "8 Maps" / "Report maps"))}; assert len(NAMES) == 48
SHADE = json.load(open(W / "py" / "plant_shades.json")); PLANT = {"STP-1": "#1f6fb2", "STP-2": "#d9730d", "STP-3": "#2e8b57"}
OD = [("200 to 250", 0, 279, 0.28), ("280 to 355", 280, 399, 0.55), ("400 to 560", 400, 629, 0.85), ("630 to 900", 630, 999, 1.2), ("1000 to 1200", 1000, 1399, 1.6), ("1400 and over", 1400, 9999, 2.0)]; ZOOM = "clamp(1, 60000/@map_scale, 1.8)"
OD_W = "(CASE " + " ".join(f'WHEN "DN_mm" <= {b} THEN {w}' for _, a, b, w in OD) + " END)"
B1, G2, S3, H4, E6, T7 = (L / f for f in ("1 Boundary and settlements.gpkg", "2 Plots and meters.gpkg", "3 Roads.gpkg", "4 Streams and catchments.gpkg", "6 Existing assets.gpkg", "7 Treatment and treated effluent.gpkg"))
def outline(c, w, st="solid"): return QgsFillSymbol.createSimple({"style": "no", "outline_color": c, "outline_width": str(w), "outline_style": st})
def one(file, layer, title, sym): l = vec(file, layer, title); l.setRenderer(QgsSingleSymbolRenderer(sym)); return l
def thick(c, expr): s = line(c, 0.3); s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth, QgsProperty.fromExpression(f"{expr} * {ZOOM}")); return s


def m_boundary(c="#ff0000", w=0.9): return one(B1, "Study_area", "Study area boundary", outline(c, w))
def m_settle(c="#1f2f5f", w=0.4, lab="#1f2f5f", layer="Modified_settlements", title="Settlement boundary", st="solid"):
    l = one(B1, layer, title, outline(c, w, st)); lab and labels(l, '"Settlement"', "round(clamp(7, 7.5*120000/@map_scale, 12),1)", lab, True, place=Qgis.LabelPlacement.Horizontal, priority="4"); l.setDisplayExpression('"Settlement"'); return l
def m_sat(o=0.45): r = QgsRasterLayer("type=xyz&url=https://mt1.google.com/vt/lyrs%3Ds%26x%3D%7Bx%7D%26y%3D%7By%7D%26z%3D%7Bz%7D&zmax=20&zmin=0", "Satellite image (needs internet)", "wms"); r.setOpacity(o); return r
def m_stp(names=None, square=False):
    l = vec(T7, "STP_sites", "Existing STP" if square else "Sewage treatment plants", "\"Name\" = 'STP-1'" if square else '"Name" IN (' + ",".join(f"'{n}'" for n in names) + ")" if names else "")
    if square: l.setRenderer(QgsSingleSymbolRenderer(mark("square", "#6a2c91", 3.6, "#3d1259", 0.2))); return l
    s = mark("circle", "#ffffff", 4.6, "#f08c00", 0.9); s.appendSymbolLayer(QgsSimpleMarkerSymbolLayer.create({"name": "circle", "color": "#f08c00", "size": "1.6", "outline_style": "no"})); l.setRenderer(QgsSingleSymbolRenderer(s))
    labels(l, '"Name"', "round(clamp(9, 9*100000/@map_scale, 13),1)", "#e00000", True, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="10", buffer=0.9, off=1.6); return l
def m_roads(main=False):
    l = vec(S3, "Roads", "Main roads" if main else "Roads by class", "\"Class\" = 'Class 01'" if main else "")
    if main: l.setRenderer(QgsSingleSymbolRenderer(line("#111111", 0.8)))
    else: l.setRenderer(cats("Class", [("Class 01", "Class 01", "#a50f15", 0.9), ("Class 02", "Class 02", "#e08214", 0.6), ("Class 04", "Class 04", "#d9c06a", 0.45), ("Class 05", "Class 05", "#4f8a5b", 0.25)], line))
    return l
def m_plots(title, sym): return one(G2, "Plots", title, sym)
def m_hazard(t):
    r = QgsRasterLayer(str(L / "4 Flood hazard" / f"Flood hazard {t}-year.tif"), f"Flood hazard, {t}-year return period"); assert r.isValid(); r.setRenderer(QgsPalettedRasterRenderer(r.dataProvider(), 1, [QgsPalettedRasterRenderer.Class(i + 1, QColor(HZ[i]), HT[i]) for i in range(6)])); r.setOpacity(0.8); return r
def m_ground():
    r = QgsRasterLayer(str(L / "5 Terrain" / "Terrain 2 m.tif"), "Ground level (m)"); st = [(300, "#ffffd9"), (360, "#fee0a0"), (420, "#f7a64a"), (480, "#c96f35"), (540, "#7d6455")]; f = QgsColorRampShader(300, 540, None, Qgis.ShaderInterpolationMethod.Linear); f.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), f"{v} m" + (" and below" if v == 300 else " and above" if v == 540 else "")) for v, c in st])
    k = QgsColorRampLegendNodeSettings(); k.setUseContinuousLegend(False); f.setLegendSettings(k); sh = QgsRasterShader(); sh.setRasterShaderFunction(f); p = QgsSingleBandPseudoColorRenderer(r.dataProvider(), 1, sh); p.setClassificationMin(300); p.setClassificationMax(540); r.setRenderer(p); r.setBlendMode(QPainter.CompositionMode_Multiply); return r
def m_assets(title, layer, status, sym): l = vec(E6, layer, title, f"\"Status\" = '{status}'"); l.setRenderer(QgsSingleSymbolRenderer(sym)); return l
BUILT, PLAN = "Constructed", "Proposed in the master plan"


# ---- the network maps
def m_stations(f, y, duty):
    l = vec(f, "stations", "Pumping and lift stations"); l.setRenderer(cats("Type", [("STP inlet", "Plant inlet pumping station", "square", "#1f3b63", 4.2), ("Pumping station", "Pumping station", "circle", "#a61b1b", 2.8), ("Lift station", "Lift station", "triangle", "#1f3fff", 3.2)], lambda a, b, c: mark(a, b, c, "#ffffff", 0.35)))
    e = "if(\"Type\" = 'STP inlet', \"Delivers_to\" || ' inlet (' || \"Name\" || '), ', \"Name\" || ' ') || format_number(\"Depth_m\", 1) || ' m'"; labels(l, e + (f" || ' | ' || format_number(\"Flow_{y}_Ls\", if(\"Flow_{y}_Ls\" < 10, 1, 0)) || ' L/s'" if duty else ""), "round(clamp(7, 7.5*100000/@map_scale, 11),1)", "#1b1b1b", True, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="10", buffer=0.8, off=1.0); l.setDisplayExpression('"Name"'); return l
def m_mains(f): return one(f, "force_mains", "Force main", line("#a61b1b", 0.5, "dash"))
def plant_of(f):
    t = {x["Name"]: x["Delivers_to"] for x in QgsVectorLayer(f"{f}|layername=stations", "s", "ogr").getFeatures()}; o = {}
    for n in t:
        d = t[n]
        while not d.startswith("STP"): d = t[d.split("-M")[0]]
        o[n] = d
    return o
def m_general(f, sc):
    l = vec(f, "pipes", "Sewers, one shade for each pumping or lift catchment"); p = plant_of(f); l.setRenderer(cats("Subnetwork", [(n, f"{n}, to {p[n]}", SHADE[sc][n]) for n in sorted(stations_of(l), key=lambda n: (p[n], order(n)))], lambda c: line(c, 0.35))); return l
def m_layout(f):
    l = vec(f, "pipes", "Sewers by plant and size (DN, mm)"); p = plant_of(f); R = []
    for s in sorted(set(p.values())):
        q = ",".join(f"'{n}'" for n in p if p[n] == s); u = [x for x in l.uniqueValues(l.fields().indexOf("DN_mm"))]; d = {n for n in p if p[n] == s}; have = {next(t for t, a, b, w in OD if a <= g["DN_mm"] <= b) for g in l.getFeatures(QgsFeatureRequest().setFlags(QgsFeatureRequest.NoGeometry)) if g["Subnetwork"] in d}
        R += [(f"To {s}, {t}", f'"Subnetwork" IN ({q}) AND "DN_mm" >= {a} AND "DN_mm" <= {b}', thick(PLANT[s], w)) for t, a, b, w in OD if t in have]
    return rules(l, R)
def m_clean(f): l = vec(f, "pipes", "Sewers, self-cleansing at the 2031 peak"); return rules(l, [(t, e, thick(c if i else "#9e9e9e", OD_W)) for i, (t, e, c) in enumerate(CLEAN)])


def network_map(name):
    sc = re.search(r"SC\d", name)[0]; y = re.search(r"design year (\d+)", name); y = int(y[1]) if y else 2056; f = L / "Sewer network" / f"{sc}-{y}.gpkg";
    if "TE Network" in name:
        c = one(T7, "TE_customers", "Treated effluent customers", mark("diamond", "#0b3d0b", 3.0, "#111111", 0.2)); labels(c, '"Customer_no"', "round(clamp(7, 7.5*100000/@map_scale, 11),1)", "#087f23", True, place=Qgis.LabelPlacement.OrderedPositionsAroundPoint, priority="8", buffer=0.8, off=1.0); c.setDisplayExpression('"Customer"')
        t = vec(T7, f"TE_network_{sc}", "Treated effluent network"); v = sorted(t.uniqueValues(t.fields().indexOf("Supplied_from"))); t.setRenderer(cats("Supplied_from", [(s, f"Supplied from {s}", {"SC3": {"STP-1": "#12b79a", "STP-3": "#2a8ff0"}, "SC4": {"STP-2": "#d9730d", "STP-3": "#2e8b57"}}.get(sc, {}).get(s, "#12b5cb"), 1.0) for s in v], line))
        return [m_stp(v), c, t]
    if "General Network Layout" in name: return [m_stations(f, y, False), m_mains(f), m_general(f, sc)]
    if "Self Cleansing" in name: return [m_stations(f, y, False), m_clean(f)]
    return [m_stations(f, y, True), m_mains(f), m_layout(f)]


def assets_map(): return [m_stp(square=True), one(E6, "Treated_effluent_pumping_station", "Treated effluent pumping station, proposed", mark("triangle", "#b03a2e", 3.4, "#5b1a12", 0.2)), m_assets("Force main, constructed 2006", "Rising_mains", BUILT, line("#b8292f", 0.7)), m_assets("Pumping main, proposed", "Rising_mains", PLAN, line("#f4a3a8", 0.5, "dash")), m_assets("Treated effluent main, proposed", "Treated_effluent_mains", PLAN, line("#8fd6c4", 0.6, "dash")), m_assets("Gravity sewer, constructed 2006", "Gravity_sewers", BUILT, line("#8b4513", 0.5)), m_assets("Gravity sewer, proposed", "Gravity_sewers", PLAN, line("#b5835a", 0.8, "dash"))]
def brown(): l = m_plots("Land use plots", fill("#a0561c", "#a0561c", 0.05)); l.setOpacity(0.55); return l
def res_plots():
    l = vec(G2, "Plots", "Residential plots"); return rules(l, [("Existing residential plots", "\"Status\" = 'Existing' AND \"Planned_use\" LIKE 'Residential%'", fill("#1de0c0", "#1de0c0", 0.05)), ("Future residential plots", "\"Status\" = 'Proposed' AND \"Planned_use\" LIKE 'Residential%'", fill("#f97316", "#f97316", 0.05))])
def streams3(): l = vec(H4, "Streams", "Wadi, by stream order"); l.setRenderer(QgsGraduatedSymbolRenderer("Stream_order", [QgsRendererRange(a - 0.5, b + 0.5, line("#1f5fbf", w), t) for a, b, w, t in ((3, 3, 0.2, "Order 3"), (4, 4, 0.35, "Order 4"), (5, 5, 0.55, "Order 5"), (6, 6, 0.8, "Order 6"), (7, 8, 1.1, "Order 7"))])); return l
def water():
    f = one(E6, "Water_facilities", "Water facilities", mark("diamond", "#1f3b63", 3.0, "#ffffff", 0.2)); return [f, one(E6, "Water_mains", "Water mains", line("#3b8fc4", 0.6)), one(E6, "Water_laterals", "Water laterals", line("#7fc3e6", 0.25))]
def meters_(): l = vec(G2, "Electricity_meters", "Electricity meters"); l.setRenderer(cats("Meter_type", [("Industrial", "Special: industrial", "#4a1010"), ("Government", "Governmental", "#6a3d9a"), ("Commercial", "Non-domestic", "#f28e1c"), ("Agricultural", "Agricultural, no sewage", "#58b368"), ("Domestic", "Domestic", "#7db8dc")], lambda c: mark("circle", c, 1.4, "#ffffff", 0.08))); return l
def hill(): r = QgsRasterLayer(str(L / "5 Terrain" / "Hillshade 2 m.tif"), "Hillshade"); r.setOpacity(0.6); return r


MAPS = {"1-01": lambda: [m_settle("#c0302a", 0.6, None, "Original_settlements", "Settlement boundary, as received")], "1-02": lambda: [m_settle("#c0302a", 0.5, None, "Original_settlements", "Settlement boundary, as received", "dash"), m_plots("Land use plots", fill("#efe99a", "#a8a045", 0.06))],
        "1-04": lambda: [m_stp(square=True), streams3(), m_ground(), hill()], "1-08": lambda: [m_roads()], **{k: (lambda t=t: [m_stp(square=True), m_hazard(t)]) for k, t in (("1-09", 10), ("1-10", 25), ("1-11", 50), ("1-12", 100))},
        "2-04": assets_map, "5-01": assets_map, "2-05": water, "2-07": lambda: [meters_()], "4-03": lambda: [res_plots()], "5-02": lambda: [m_stp(["STP-1"]), one(E6, "Existing_STP_structures", "Existing STP structures", outline("#ff0000", 0.4)), m_roads(True), brown()],
        "6-01": lambda: [m_stp(), m_roads(True), brown()], "7-01": lambda: [m_stp(["STP-1", "STP-2", "STP-3"]), m_roads(True), brown()]}
from qgis.PyQt.QtGui import QPainter
def put(g, l): assert l.isValid(), l.name(); P.addMapLayer(l, False); n = g.addLayer(l); n.setExpanded(False)
put(REPORT, m_boundary("#111111", 0.7)); put(REPORT, m_settle("#5c6b80", 0.3, "#1f2f5f")); FIGS = REPORT.addGroup("Figures (tick one)"); put(REPORT, m_sat(0.4))
for no, name in NAMES.items():
    g = FIGS.addGroup(name); [put(g, l) for l in (MAPS[no]() if no in MAPS else network_map(name))]; g.setExpanded(False)
FIGS.setIsMutuallyExclusive(True, 0); REPORT.setItemVisibilityChecked(False); REPORT.setExpanded(False); FIGS.setExpanded(True); print("report maps", len(FIGS.children()), "with", len(REPORT.findLayers()), "layers")
