"""W23: a light KMZ of one case on the re-spaced layout, for checking by eye: pipes coloured by diameter (name, length,
size, gradient, depths on click), manholes, lifts and pumping stations. Usage: python kmz_layout.py SC1-2056"""
import os, sys, zipfile
import pandas as pd
from pyproj import Transformer
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(os.path.dirname(HERE), "results", "final_0.75pc_SC1-SC4"); c = sys.argv[1]
P = pd.read_csv(os.path.join(R, c, "split", f"pipes_{c}.csv")); P = P[P.kind.isin(["pipe", "join"])]
K = pd.read_csv(os.path.join(R, c, "named", "links.csv")).set_index("old").new; N = pd.read_csv(os.path.join(R, c, "named", "nodes.csv")).set_index("id")
lo, la = Transformer.from_crs(32640, 4326, always_xy=True).transform(N.x.values, N.y.values); N["lon"], N["lat"] = lo, la
cls = [("DN200", 0, 200, "ff888888", 1.5), ("DN250-355", 201, 355, "ffd8a028", 2.5), ("DN450-630", 356, 630, "ff28b428", 3.5), ("DN710-900", 631, 900, "ff1e8cff", 4.5), ("DN1000 and above", 901, 9999, "ff2828dc", 6)]
o = ['<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>' + c + ' sewer network</name>']
o += [f'<Style id="p{i}"><LineStyle><color>{k[3]}</color><width>{k[4]}</width></LineStyle></Style>' for i, k in enumerate(cls)]
ic = "http://maps.google.com/mapfiles/kml/"
for s, i, z, l in (("m", "shapes/placemark_circle.png", 0.25, 0), ("l", "paddle/ylw-circle.png", 0.9, 0.9), ("s", "paddle/red-circle.png", 1.1, 1.0)):
    o.append(f'<Style id="{s}"><IconStyle><scale>{z}</scale><Icon><href>{ic}{i}</href></Icon></IconStyle><LabelStyle><scale>{l}</scale></LabelStyle></Style>')
for i, k in enumerate(cls):
    o.append(f"<Folder><name>{k[0]}</name>")
    for r in P[(P.dn_mm >= k[1]) & (P.dn_mm <= k[2])].itertuples():
        a, b = N.loc[r.up_id], N.loc[r.dn_id]
        o.append(f"<Placemark><name>{escape(str(K.get(r.label, r.label)))}</name><description>DN{int(r.dn_mm)}, {r.length_m:.1f} m, {r.s_new_pc:.2f} %, depth {r.depth_up_m:.2f} to {r.depth_dn_m:.2f} m</description><styleUrl>#p{i}</styleUrl>"
                 f"<LineString><tessellate>1</tessellate><coordinates>{a.lon:.6f},{a.lat:.6f} {b.lon:.6f},{b.lat:.6f}</coordinates></LineString></Placemark>")
    o.append("</Folder>")
for nm, kd, s, vis in (("Pumping stations", ["pump", "plant inlet"], "s", 1), ("Lift stations", ["lift"], "l", 1), ("Manholes", ["manhole"], "m", 0)):
    o.append(f"<Folder><name>{nm}</name><visibility>{vis}</visibility>")
    o += [f"<Placemark><name>{escape(str(r.new))}</name><visibility>{vis}</visibility><description>ground {r.ground:.2f} m, depth {r.depth:.2f} m</description><styleUrl>#{s}</styleUrl><Point><coordinates>{r.lon:.6f},{r.lat:.6f}</coordinates></Point></Placemark>" for r in N[N.kind.isin(kd)].itertuples()]
    o.append("</Folder>")
o.append("</Document></kml>"); d = os.path.join(R, c, "client"); os.makedirs(d, exist_ok=True); f = os.path.join(d, f"{c}_network.kmz")
with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z: z.writestr("doc.kml", "\n".join(o))
print(f, round(os.path.getsize(f) / 1e6, 2), "MB", len(P), "pipes", len(N), "nodes")
