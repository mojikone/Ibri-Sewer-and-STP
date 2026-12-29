"""The drawing of a design in the style of a SewerGEMS export (same symbols, colours, text sizes, layers node/pipe/Outfall), from the package's layers,
plus the force mains, the pipes not designed and the study area on layers of their own. python build_dwg.py SC1-2056 ... -> OUTPUT/6 DWG/*.dwg"""
import math, os, subprocess, sys
import geopandas as gpd, ezdxf, shapely
from ezdxf.enums import TextEntityAlignment as A
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L = os.path.join(W, "OUTPUT", "1 QGIS", "layers"); OUT = os.path.join(W, "OUTPUT", "6 DWG"); TMP = os.path.join(W, "work", "dwg")
ACC = r"C:\Program Files\Autodesk\AutoCAD 2026\accoreconsole.exe"
PIPE = [(200, 3, 0), (450, 4, 0), (630, 5, 1), (1100, 6, 2), (9999, 1, 3)]; NODE = [(6, 3, 2.54), (12, 5, 5.08), (999, 1, 7.62)]


def dxf(c):
    d = ezdxf.new("R2000"); d.units = ezdxf.units.M; d.header["$LTSCALE"] = 20; m = d.modelspace(); d.styles.get("Standard").dxf.font = "arial.ttf"; g = os.path.join(L, "Sewer network", c + ".gpkg"); y = c[-4:]
    d.linetypes.add("DASHED2", [0.75, 0.5, -0.25])
    for n, col in (("node", 7), ("Outfall", 7), ("pipe", 7), ("Force main", 200), ("Not designed", 8), ("Study area", 1)): d.layers.add(n, color=col, **({"linetype": "DASHED2"} if n in ("Force main", "Not designed", "Study area") else {}))
    b = d.blocks.new("TWO_CONCENTRIC_CIRCLES"); b.add_circle((0, 0), 3.0, {"color": 0}); b.add_circle((0, 0), 1.2, {"color": 0})
    b = d.blocks.new("TRIANGLE"); b.add_lwpolyline([(0, 2.5), (-2.5, -2.5), (2.5, -2.5)], close=True, dxfattribs={"color": 0})
    b = d.blocks.new("FLOWARROW"); b.add_lwpolyline([(3, 0), (-3, -3), (-0.6, 0), (-3, 3)], close=True, dxfattribs={"color": 0}); h = b.add_hatch(color=0); h.paths.add_polyline_path([(3, 0), (-3, -3), (-0.6, 0), (-3, 3)], is_closed=True)
    txt = lambda s, x, y0, h, a, rot=0, al=A.MIDDLE_LEFT: m.add_text(s, height=h, rotation=rot, dxfattribs=a).set_placement((x, y0), align=al)
    p = gpd.read_file(g, layer="pipes"); xy = shapely.get_coordinates(p.geometry.values).reshape(-1, 2, 2); n = dict(pipe=0, arrow=0, node=0, outfall=0, fm=0)
    for r, ((x1, y1), (x2, y2)) in zip(p.itertuples(), xy):
        col, w = next((k, w) for lim, k, w in PIPE if r.DN_mm <= lim); a = {"layer": "pipe", "color": col}; m.add_lwpolyline([(x1, y1), (x2, y2)], dxfattribs={**a, "const_width": w}); n["pipe"] += 1
        t = math.degrees(math.atan2(y2 - y1, x2 - x1)); mx, my = (x1 + x2) / 2, (y1 + y2) / 2; q = (t + 90) % 180 - 90; ux, uy = math.cos(math.radians(q)), math.sin(math.radians(q))
        k = 0.635 if w == 0 else 1.0; m.add_blockref("FLOWARROW", (mx, my), dxfattribs={"layer": "pipe", "color": col if w == 0 else 7, "xscale": k, "yscale": k, "zscale": k, "rotation": t % 360}); n["arrow"] += 1
        for s, off in ((f"L: {r.Length_m:.1f} m", 6.13 + w / 2), (f"D: {r.DN_mm} mm", 1.13 + w / 2), (f"S: {r.Slope_pct:.3f} %", -4.88 - w / 2)): txt(s, mx - uy * off, my + ux * off, 3.81, a, q, A.BOTTOM_CENTER)
    for r in gpd.read_file(g, layer="manholes").itertuples():
        col, z = next((k, z) for lim, k, z in NODE if r.Depth_m <= lim); a = {"layer": "node", "color": col}; x, y0 = r.geometry.x, r.geometry.y; m.add_blockref("TWO_CONCENTRIC_CIRCLES", (x, y0), dxfattribs={**a, "xscale": z / 2.54, "yscale": z / 2.54, "zscale": z / 2.54}); n["node"] += 1
        x += 3 * z / 2.54 + 0.5; txt(f"{r.Depth_m:.2f}", x, y0, 8.89, a, al=A.BOTTOM_LEFT); txt(f"G: {r.Ground_m:.2f}", x, y0 - 5, 3.81, a, al=A.BOTTOM_LEFT); txt(f"I: {r.Invert_m:.2f}", x, y0 - 10, 3.81, a, al=A.BOTTOM_LEFT)
    for r in gpd.read_file(g, layer="stations").itertuples():
        a = {"layer": "Outfall", "color": 1}; x, y0 = r.geometry.x, r.geometry.y; m.add_blockref("TRIANGLE", (x, y0), dxfattribs={**a, "xscale": 1.5875, "yscale": 1.5875, "zscale": 1.5875}); n["outfall"] += 1
        txt(f"{r.Name} ({r.Type})", x, y0 + 5, 6.35, a, al=A.BOTTOM_LEFT); txt(f"D: {r.Depth_m:.2f}", x, y0 - 6, 8.89, a, al=A.BOTTOM_LEFT)
    for r in gpd.read_file(g, layer="force_mains").explode(index_parts=False).itertuples():
        m.add_lwpolyline(shapely.get_coordinates(r.geometry), dxfattribs={"layer": "Force main", "const_width": 1}); k = r.geometry.interpolate(0.5, normalized=True); txt(f"{r.Station} force main, {r.Length_m:.0f} m", k.x, k.y + 4, 6.35, {"layer": "Force main"}, al=A.BOTTOM_CENTER); n["fm"] += 1
    for k in gpd.read_file(os.path.join(L, "Sewer network", "Not designed.gpkg"), layer="pipes").geometry: m.add_lwpolyline(shapely.get_coordinates(k), dxfattribs={"layer": "Not designed"})
    for k in gpd.read_file(os.path.join(L, "1 Boundary and settlements.gpkg"), layer="Study_area").explode(index_parts=False).geometry: m.add_lwpolyline(shapely.get_coordinates(k.exterior), close=True, dxfattribs={"layer": "Study area", "const_width": 5})
    os.makedirs(TMP, exist_ok=True); f = os.path.join(TMP, c + ".dxf"); d.set_modelspace_vport(height=26000, center=(455500, 2569000)); d.saveas(f); print(c, n, "entities", len(m)); return f


def dwg(f):
    os.makedirs(OUT, exist_ok=True); o = os.path.join(OUT, "Sewer network " + os.path.basename(f)[:-4] + ".dwg"); s = f[:-4] + ".scr"; os.path.exists(o) and os.remove(o)
    open(s, "w").write(f'_.ZOOM _E\n_.SAVEAS 2018 "{o}"\n_.QUIT _Y\n'); subprocess.run([ACC, "/i", f, "/s", s, "/l", "en-US"], capture_output=True, timeout=900); assert os.path.exists(o), o; print(o, round(os.path.getsize(o) / 1e6, 1), "MB")


if __name__ == "__main__":
    for c in sys.argv[1:]: dwg(dxf(c))
