"""W20: short client note on the self-cleansing slope study, SC1 2056 (2026-12-15). Figures + Word from the trial outputs.
Usage: python build_slope_note.py"""
import os
import geopandas as gpd, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from docx import Document
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "results", "trials")
IMG = os.path.join(HERE, "img"); os.makedirs(IMG, exist_ok=True)
LAD = ["4", "3", "2", "1.5", "1", "0.75", "0.5"]
LADS = {"4": "4 / 3 / 2.5 / 2 / 1.5 / 1 / 0.75", "3": "3 / 2 / 1.5 / 1 / 0.75", "2": "2 / 1.5 / 1 / 0.75",
        "1.5": "1.5 / 1 / 0.75", "1": "1 / 0.75", "0.75": "0.75", "0.5": "0.5"}
ST = {1.5: [1600, 1254, 753, 511, 276, 160, 47], 1.0: [1097, 839, 498, 355, 208, 131, 46]}
DEP = {1.5: [6.8, 6.5, 6.0, 5.5, 4.8, 4.3, 3.5], 1.0: [6.2, 6.1, 5.7, 5.4, 4.7, 4.2, 3.5]}
FLOOR = {1.5: (77, 4.8, "V_tau1.5_q1.5_vcap0.75_fine"), 1.0: (31, 3.6, "V_tau1.0_q1.5_vcap0.75_fine")}
DIR = {1.5: "M_L{}", 1.0: "P1_M_L{}"}

# ---- chart: stations against the top slope of the set
fig, ax = plt.subplots(figsize=(7, 3.6))
x = [float(v) for v in LAD]
for tau, c in ((1.5, "#c0392b"), (1.0, "#1f5f99")):
    ax.plot(x, ST[tau], "o-", color=c, label=f"Tractive force {tau:g} Pa, slope set")
    ax.axhline(FLOOR[tau][0], color=c, ls="--", lw=1, label=f"{tau:g} Pa at a minimum flow of 1.5 L/s: {FLOOR[tau][0]}")
for tau in (1.5, 1.0):
    for xi, yi in zip(x, ST[tau]): ax.annotate(f"{yi:,}", (xi, yi), textcoords="offset points", xytext=(4, 4), fontsize=7)
ax.set_xlabel("Steepest slope of the set at the head of the network (%)"); ax.set_ylabel("Pumping and lift stations")
ax.set_xticks(x); ax.legend(fontsize=7, frameon=False); ax.grid(alpha=0.3); fig.tight_layout()
fig.savefig(os.path.join(IMG, "chart_stations.png"), dpi=200); plt.close(fig)

# ---- flowchart of the study sequence
steps = [f"Set {LADS[k]} %\n{ST[1.5][i]:,} stations" for i, k in enumerate(LAD)]
fig, ax = plt.subplots(figsize=(7.2, 5.2)); ax.axis("off")
for i, s in enumerate(steps):
    y = 1 - i * 0.125
    ax.text(0.27, y, s, ha="center", va="center", fontsize=7.5, bbox=dict(boxstyle="round", fc="#fbe9e7", ec="#c0392b"))
    ax.text(0.73, y, f"Same set at 1 Pa\n{ST[1.0][i]:,} stations", ha="center", va="center", fontsize=7.5,
            bbox=dict(boxstyle="round", fc="#e8f0f8", ec="#1f5f99"))
    ax.annotate("", (0.6, y), (0.42, y), arrowprops=dict(arrowstyle="->"))
    if i < len(steps) - 1:
        ax.annotate("", (0.27, y - 0.085), (0.27, y - 0.04), arrowprops=dict(arrowstyle="->"))
        ax.text(0.29, y - 0.062, "too many stations: milder set", fontsize=6.5, va="center", color="#555")
yb = 1 - len(steps) * 0.125
ax.text(0.5, yb, f"Tractive force at a minimum flow of 1.5 L/s (Mara)\n1.5 Pa: {FLOOR[1.5][0]} stations    1 Pa: {FLOOR[1.0][0]} stations  (proposed)",
        ha="center", va="center", fontsize=8, weight="bold", bbox=dict(boxstyle="round", fc="#eaf5ea", ec="#2e7d32"))
ax.annotate("", (0.5, yb + 0.04), (0.27, yb + 0.09), arrowprops=dict(arrowstyle="->"))
ax.set_ylim(yb - 0.08, 1.07); fig.tight_layout(); fig.savefig(os.path.join(IMG, "flow_study.png"), dpi=200); plt.close(fig)


# ---- maps: one per scenario
def draw(ax, d, title):
    g = gpd.read_file(os.path.join(TR, d, "split_SC1-2056.gpkg"), layer="pipes")
    ax.add_collection(LineCollection([list(l.coords) for l in g.geometry.explode(index_parts=False) if l is not None],
                                     colors="#7f8c8d", linewidths=0.25))
    c = pd.read_csv(os.path.join(TR, d, "cuts_SC1-2056.csv"))
    if len(c): ax.scatter(c.x, c.y, s=3, c="#c0392b", zorder=3)
    ax.autoscale(); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=7)


for tau in (1.5, 1.0):
    fig, axs = plt.subplots(2, 4, figsize=(7.2, 4.4))
    for i, k in enumerate(LAD):
        draw(axs.flat[i], DIR[tau].format(k), f"Set from {k} %: {ST[tau][i]:,}")
    draw(axs.flat[7], FLOOR[tau][2], f"Min. flow 1.5 L/s: {FLOOR[tau][0]}")
    fig.suptitle(f"Tractive force {tau:g} Pa - new pumping and lift stations (red)", fontsize=8); fig.tight_layout()
    fig.savefig(os.path.join(IMG, f"maps_{tau:g}Pa.png"), dpi=220); plt.close(fig)
fig, ax = plt.subplots(figsize=(7, 6.2)); draw(ax, FLOOR[1.0][2], "Proposed: 1 Pa at a minimum flow of 1.5 L/s")
fig.tight_layout(); fig.savefig(os.path.join(IMG, "map_proposed.png"), dpi=220); plt.close(fig)

# ---- document
D = Document(); st = D.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)
P = lambda t: D.add_paragraph(t)
def fig(f, cap, w=16):
    D.add_picture(os.path.join(IMG, f), width=Cm(w)); D.add_paragraph(cap).runs[0].italic = True

D.add_heading("Self-cleansing gradients and their effect on pumping", 0)
P("Ibri Wastewater Network - Scenario SC1, 2056 horizon")
D.add_heading("1. Purpose", 1)
P("This note tests how the self-cleansing gradient rule changes the number of pumping and lift stations in the "
  "network. Every pipe of every size is checked at the 2031 peak flow, with the flow of each year spread equally "
  "over all plots.")
D.add_heading("2. Basis", 1)
P("PAM-GUD-203 (p26-27) requires 0.75 m/s at peak flow. Where this cannot be reached, mainly at the heads of the "
  "network, the minimum gradient is set by tractive force, using the relationship of Mara, Sleigh and Tayler:")
P("Smin = K · τ^1.23 · Q^-0.461     (K = 2.33 × 10⁻⁴, Q in m³/s, τ in Pa)")
P("Gradients are capped at 4 % and never laid flatter than the PAM-GUD-203 Table 11 minimum. A station is needed "
  "wherever a sewer would exceed about 12 m cover.")
P("The equation has no lower limit on flow: as Q falls the required slope rises without bound. Mara, Sleigh and "
  "Tayler (PC-based Simplified Sewer Design, University of Leeds, p12 and p18) therefore apply a minimum design flow "
  "of 1.5 L/s, the peak flow from flushing a WC. At 1.5 L/s the equation gives 0.47 % at 1 Pa and 0.77 % at 1.5 Pa "
  "(same source, p17).")
D.add_heading("3. Scenarios tested", 1)
P("Sixteen scenarios were run: seven slope sets at 1.5 Pa, the same seven at 1 Pa, and the 1.5 L/s minimum flow at "
  "both values. In each set a pipe takes the mildest slope of the set that meets the tractive force at its own flow; "
  "the steepest slope of the set applies at the heads of the network.")
fig("flow_study.png", "Figure 1. Sequence of the study and stations required")
D.add_heading("4. Results", 1)
t = D.add_table(rows=1, cols=5); t.style = "Light Grid Accent 1"
for c, h in zip(t.rows[0].cells, ["Slope set (%)", "Stations 1.5 Pa", "Mean depth 1.5 Pa (m)", "Stations 1 Pa", "Mean depth 1 Pa (m)"]):
    c.text = h
for i, k in enumerate(LAD):
    r = t.add_row().cells; r[0].text = LADS[k]
    r[1].text, r[2].text, r[3].text, r[4].text = f"{ST[1.5][i]:,}", f"{DEP[1.5][i]}", f"{ST[1.0][i]:,}", f"{DEP[1.0][i]}"
r = t.add_row().cells; r[0].text = "Minimum flow 1.5 L/s"
r[1].text, r[2].text, r[3].text, r[4].text = str(FLOOR[1.5][0]), str(FLOOR[1.5][1]), str(FLOOR[1.0][0]), str(FLOOR[1.0][1])
P("")
fig("chart_stations.png", "Figure 2. Stations against the steepest slope of the set")
P("Ibri is flat. Every pipe laid steeper than the ground must go deeper, and that depth is carried to every pipe "
  "downstream until a station lifts the flow. Steep head slopes therefore multiply stations: a 4 % set needs over "
  "1,000 stations, a 1 % set over 200. Station counts are before final rationalisation of station positions. No "
  "pipe exceeds 3 m/s in any scenario.")
fig("maps_1.5Pa.png", "Figure 3. Stations by scenario, 1.5 Pa")
fig("maps_1Pa.png", "Figure 4. Stations by scenario, 1 Pa")
D.add_heading("5. Proposal", 1)
P("Self-cleansing velocity of 0.75 m/s where it can be reached; elsewhere tractive force of 1 Pa at a minimum design "
  "flow of 1.5 L/s, per Mara, Sleigh and Tayler. This meets the PAM-GUD-203 relationship, gives head gradients of "
  "about 0.5 %, and keeps the network at 31 stations before rationalisation, the same order as the concept design. "
  "Any steeper rule adds stations, depth and operating cost that the gain in cleansing does not justify; at the heads "
  "the flow is intermittent, and the steep slopes would be designed for a flow that does not occur as a steady flow.")
fig("map_proposed.png", "Figure 5. Proposed network: 1 Pa at a minimum flow of 1.5 L/s", 14)
out = os.path.join(HERE, "Ibri_self-cleansing_gradients_SC1-2056.docx"); D.save(out)
txt = " ".join(p.text for p in D.paragraphs)
bad = [w for w in ("W18", "W20", "trial", "engine", "script", "0.05", "TBD", "Claude", "we tried") if w in txt]
print("saved", out, "| internal terms:", bad or "none")
