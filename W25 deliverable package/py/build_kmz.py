"""One Google Earth file per design: pipes by diameter with flow arrows, manholes, stations, force mains. Small native circle icons, small labels; manholes, names and arrows
appear when zoomed in, so the file stays quick. python build_kmz.py SC1-2056 ... -> OUTPUT/5 KMZ/*.kmz"""
import math, os, sys, zipfile
from html import escape as e
import geopandas as gpd, numpy as np, pandas as pd, shapely
from pyproj import Transformer
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(W, "OUTPUT", "1 QGIS", "layers"); OUT = os.path.join(W, "OUTPUT", "5 KMZ"); T = Transformer.from_crs(32640, 4326, always_xy=True)
DN = [("DN200", 0, 200, "2f9e44", 1.4), ("DN250 to DN450", 201, 450, "15aabf", 2.2), ("DN500 to DN630", 451, 630, "1c4fd6", 3), ("DN710 to DN1100", 631, 1100, "c026d3", 4), ("DN1200 to DN1800", 1101, 9999, "e03131", 5)]
DEP = [("Manholes up to 6 m deep", 0, 6, "51cf66"), ("Manholes 6 to 12 m deep", 6, 12, "339af0"), ("Manholes deeper than 12 m", 12, 99, "e03131")]
kc = lambda h, a="ff": a + h[4:6] + h[2:4] + h[0:2]; ICON = "http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png"
def ll(x, y): lo, la = T.transform(x, y); return [f"{a:.6f},{b:.6f}" for a, b in zip(np.atleast_1d(lo), np.atleast_1d(la))]
def tab(rows): return "<![CDATA[<table border='0' cellpadding='2'>" + "".join(f"<tr><td>{a}</td><td><b>{b}</b></td></tr>" for a, b in rows) + "</table>]]>"
def region(x0, y0, x1, y1, px):
    (w, s), (n0, n) = T.transform(x0, y0), T.transform(x1, y1); return f"<Region><LatLonAltBox><north>{n:.6f}</north><south>{s:.6f}</south><east>{n0:.6f}</east><west>{w:.6f}</west></LatLonAltBox><Lod><minLodPixels>{px}</minLodPixels><maxLodPixels>-1</maxLodPixels></Lod></Region>"
def tiles(df, x, y, size, px, body):
    o = []; kx, ky = (x // size).astype(int), (y // size).astype(int)
    for (i, j), ix in pd.Series(range(len(df))).groupby([kx, ky]): o.append("<Folder><name>Area</name>" + region(i * size, j * size, (i + 1) * size, (j + 1) * size, px) + "".join(body[k] for k in ix) + "</Folder>")
    return "".join(o)


def build(c):
    y = c[-4:]; g = os.path.join(L, "Sewer network", c + ".gpkg"); p, m, s, f = [gpd.read_file(g, layer=k) for k in ("pipes", "manholes", "stations", "force_mains")]; z = lambda v, n=2: "-" if pd.isna(v) else f"{v:.{n}f}"
    o = [f'<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Ibri sewer network {c}</name><open>1</open>']
    for i, k in enumerate(DN): o.append(f'<Style id="p{i}"><LineStyle><color>{kc(k[3])}</color><width>{k[4]}</width></LineStyle><BalloonStyle><text><![CDATA[<b>$[name]</b><br/>$[description]]]></text></BalloonStyle></Style><Style id="a{i}"><LineStyle><color>{kc(k[3])}</color><width>{max(1.6, k[4] * .7)}</width></LineStyle></Style>')
    ic = lambda i, col, a, b: f'<Style id="{i}"><IconStyle><color>{kc(col)}</color><scale>{a}</scale><Icon><href>{ICON}</href></Icon></IconStyle><LabelStyle><scale>{b}</scale></LabelStyle><BalloonStyle><text><![CDATA[<b>$[name]</b><br/>$[description]]]></text></BalloonStyle></Style>'
    o += [ic(f"m{i}", k[3], .3, .45) for i, k in enumerate(DEP)] + [ic("s0", "ffd43b", .8, .7), ic("s1", "ff3b30", .65, .65), ic("s2", "ff922b", .55, .6)]
    o.append(f'<Style id="fm"><LineStyle><color>{kc("ffffff")}</color><width>2</width></LineStyle></Style><Style id="b"><LineStyle><color>{kc("ff3b30")}</color><width>2</width></LineStyle></Style><Style id="nd"><LineStyle><color>{kc("adb5bd")}</color><width>1.5</width></LineStyle></Style><Style id="h"><ListStyle><listItemType>checkHideChildren</listItemType></ListStyle></Style>')
    o.append("<Folder><name>Stations</name>")
    for r, k in zip(s.itertuples(), ll(s.geometry.x.values, s.geometry.y.values)): o.append(f"<Placemark><name>{e(r.Name)}</name><description>{tab([('Type', r.Type), ('Delivers to', r.Delivers_to), ('Force main (m)', z(r.Force_main_m, 0)), ('Ground (m)', z(r.Ground_m)), ('Invert (m)', z(r.Invert_m)), ('Depth (m)', z(r.Depth_m)), (f'Flow {y} (L/s)', z(getattr(r, f'Flow_{y}_Ls')))])}</description><styleUrl>#s{dict([('STP inlet', 0), ('Pumping station', 1), ('Lift station', 2)])[r.Type]}</styleUrl><Point><coordinates>{k}</coordinates></Point></Placemark>")
    o.append("</Folder><Folder><name>Force mains</name>")
    for r in f.explode(index_parts=False).itertuples(): o.append(f"<Placemark><name>{e(r.Station)} force main</name><description>{tab([('From', r.Station), ('To', r.Delivers_to), ('Length (m)', z(r.Length_m, 0))])}</description><styleUrl>#fm</styleUrl><LineString><tessellate>1</tessellate><coordinates>{' '.join(ll(*shapely.get_coordinates(r.geometry).T))}</coordinates></LineString></Placemark>")
    o.append("</Folder><Folder><name>Pipes</name><open>1</open>"); C = shapely.get_coordinates(p.geometry.values).reshape(-1, 2, 2); a, b = ll(*C[:, 0].T), ll(*C[:, 1].T)
    for i, k in enumerate(DN):
        q = p[(p.DN_mm >= k[1]) & (p.DN_mm <= k[2])]; o.append(f'<Folder><name>{k[0]} ({q.Length_m.sum() / 1000:,.1f} km)</name><styleUrl>#h</styleUrl>')
        for r in q.itertuples(): o.append(f"<Placemark><name>{r.Label}</name><description>{tab([('From', r.Start_manhole), ('To', r.End_manhole), ('Diameter', f'DN{r.DN_mm}'), ('Length (m)', z(r.Length_m, 1)), ('Slope (%)', z(r.Slope_pct, 3)), ('Invert, start (m)', z(r.Invert_up_m)), ('Invert, end (m)', z(r.Invert_down_m)), (f'Flow {y} (L/s)', z(getattr(r, f'Flow_{y}_Ls'))), (f'Velocity {y} (m/s)', z(getattr(r, f'Velocity_{y}_ms'))), (f'd/D {y} (%)', z(getattr(r, f'dD_{y}_pct'), 1))])}</description><styleUrl>#p{i}</styleUrl><LineString><tessellate>1</tessellate><coordinates>{a[r.Index]} {b[r.Index]}</coordinates></LineString></Placemark>")
        o.append("</Folder>")
    o.append('</Folder><Folder><name>Flow direction (zoom in)</name><styleUrl>#h</styleUrl>'); M = C.mean(axis=1); d = C[:, 1] - C[:, 0]; n = np.hypot(*d.T); d = d / n[:, None]; h = np.clip(n * .12, 1.5, 7)[:, None]; v = np.stack([-d[:, 1], d[:, 0]], axis=1); A, B, D = M - d * h + v * h * .6, M + d * h * .4, M - d * h - v * h * .6
    ca, cb, cd = ll(*A.T), ll(*B.T), ll(*D.T); cl = [next(i for i, k in enumerate(DN) if k[1] <= t <= k[2]) for t in p.DN_mm]
    o.append(tiles(p, M[:, 0], M[:, 1], 1000, 550, [f"<Placemark><styleUrl>#a{t}</styleUrl><LineString><tessellate>1</tessellate><coordinates>{i} {j} {k}</coordinates></LineString></Placemark>" for i, j, k, t in zip(ca, cb, cd, cl)]))
    o.append("</Folder><Folder><name>Manholes (zoom in)</name><open>1</open>")
    for i, k in enumerate(DEP):
        q = m[(m.Depth_m > k[1]) & (m.Depth_m <= k[2])].reset_index(drop=True); X, Y = q.geometry.x.values, q.geometry.y.values; o.append(f'<Folder><name>{k[0]} ({len(q):,})</name><styleUrl>#h</styleUrl>')
        body = [f"<Placemark><name>{r.Label}</name><description>{tab([('Ground (m)', z(r.Ground_m)), ('Invert (m)', z(r.Invert_m)), ('Depth (m)', z(r.Depth_m)), ('Diameter (mm)', z(r.Diameter_mm, 0)), ('Incoming pipes', r.Pipes_in), ('Number of drops', r.Drops)] + ([('Drops (m)', ', '.join(z(t) for t in (r.Drop_1_m, r.Drop_2_m, r.Drop_3_m) if not pd.isna(t)))] if r.Drops else []) + [(f'Flow {y} (L/s)', z(getattr(r, f'Flow_{y}_Ls')))])}</description><styleUrl>#m{i}</styleUrl><Point><coordinates>{t}</coordinates></Point></Placemark>" for r, t in zip(q.itertuples(), ll(X, Y))]
        o.append(tiles(q, X, Y, 1000, 400, body) + "</Folder>")
    o.append("</Folder><Folder><name>Laid out, not designed (terrain)</name><visibility>0</visibility><styleUrl>#h</styleUrl>")
    for k in gpd.read_file(os.path.join(L, "Sewer network", "Not designed.gpkg"), layer="pipes").itertuples(): o.append(f"<Placemark><name>{k.Label}</name><visibility>0</visibility><description>{k.Remark}</description><styleUrl>#nd</styleUrl><LineString><tessellate>1</tessellate><coordinates>{' '.join(ll(*shapely.get_coordinates(k.geometry).T))}</coordinates></LineString></Placemark>")
    k = gpd.read_file(os.path.join(L, "1 Boundary and settlements.gpkg"), layer="Study_area").explode(index_parts=False).geometry.iloc[0]
    o.append(f"</Folder><Placemark><name>Study area boundary</name><styleUrl>#b</styleUrl><LineString><tessellate>1</tessellate><coordinates>{' '.join(ll(*shapely.get_coordinates(k.exterior).T))}</coordinates></LineString></Placemark></Document></kml>")
    os.makedirs(OUT, exist_ok=True); t = os.path.join(OUT, f"Sewer network {c}.kmz")
    with zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as Z: Z.writestr("doc.kml", "".join(o))
    print(t, round(os.path.getsize(t) / 1e6, 1), "MB", len(p), len(m), len(s), len(f))


if __name__ == "__main__":
    for c in sys.argv[1:]: build(c)
