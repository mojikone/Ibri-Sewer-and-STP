"""Draw windows of a DWG that AutoCAD wrote back to DXF: python look_dwg.py <dxf> <out.png> x y half-width [x y half-width ...]"""
import sys, ezdxf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from ezdxf import select, bbox
d = ezdxf.readfile(sys.argv[1]); m = d.modelspace(); a = list(map(float, sys.argv[3:])); n = len(a) // 3
f, X = plt.subplots(1, n, figsize=(9 * n, 9), facecolor="black"); X = [X] if n == 1 else X
def at(e):
    t = e.dxftype(); return e.dxf.insert if t in ("TEXT", "INSERT") else (e.dxf.start if t == "LINE" else (next(iter(e.get_points())) if t == "LWPOLYLINE" else None))
E = [(e, at(e)) for e in m]
for i, x in enumerate(X):
    cx, cy, r = a[3 * i:3 * i + 3]; c = RenderContext(d); b = MatplotlibBackend(x, adjust_figure=False); F = Frontend(c, b); L = [e for e, p in E if p is not None and abs(p[0] - cx) < r * 1.6 and abs(p[1] - cy) < r * 1.6]; F.draw_entities(L); b.finalize(); x.set_xlim(cx - r, cx + r); x.set_ylim(cy - r, cy + r); x.set_aspect("equal"); x.set_facecolor("black"); x.axis("off"); print(len(L))
f.tight_layout(pad=0.3); f.savefig(sys.argv[2], dpi=90, facecolor="black")
