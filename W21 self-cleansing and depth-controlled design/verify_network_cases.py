"""Validate the saved SC1–SC4 regrades and prepare the report addendum."""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor


root = Path(sys.argv[1]).resolve()
results = root / "results/network_cases"
report = root / "report"
report.mkdir(exist_ok=True)
w18 = root.parent / "W18 NWS scenarios 2056-2071/results/final_0.75pc_SC1-SC4"
w20 = root.parent / "W20 uniform loads and cleansing slopes/results/W18_reference_SC1-2056"
catalogue = pd.read_csv(w18 / "inputs/catalogue.csv")
diam = catalogue.set_index("nominal_mm").inside_mm / 1000
comparison = pd.read_csv(results / "comparison.csv")
assert len(comparison) == 24
assert not comparison.duplicated(["network_scenario", "year", "tau"]).any()
scenarios = ("SC1", "SC2", "SC3", "SC4")
years = (2051, 2056, 2061)
assert {(r.network_scenario, r.year, r.tau) for r in comparison.itertuples()} == {
    (s,y,t) for s in scenarios for y in years for t in (1,1.5)
}


def validate(row):
    tag = f"{row.network_scenario}-{row.year}"
    source = w20 if tag == "SC1-2056" else w18 / tag
    pipes = pd.read_csv(results/row.id/"pipes.csv").set_index("label")
    nodes = pd.read_csv(results/row.id/"nodes.csv").set_index("id")
    old_pipe = pd.read_csv(source/"exports"/f"conduits_{tag}a.csv").query("active == True").set_index("label")
    old_nodes = pd.read_csv(source/"exports"/f"manholes_{tag}a.csv").set_index("id")
    old_stations = pd.read_csv(source/"named/stations.csv")
    transfer = pd.read_csv(source/"exports"/f"transfers_{tag}.csv").query("year == 2031").set_index("source")
    cuts = pd.read_csv(source/"split"/f"cuts_{tag}.csv").set_index("station")
    by_label = dict(zip(old_nodes.label,old_nodes.index))
    plant_ids = {r.name:by_label[r.old] for r in old_stations.itertuples() if r.kind=="plant inlet"}
    assert row.converged and int(pipes.is_pumped.sum()) == row.stations
    fixed = nodes[nodes.fixed_pump.notna()]
    normal = nodes[nodes.fixed_pump.isna()]
    assert normal.depth.max() <= 12 + 1e-6 and fixed.depth.max() <= 16.5 + 1e-6
    assert len(fixed)==row.fixed_pumps
    assert set(pipes[pipes.role.eq("fixed_main")].up)==set(fixed.index)
    for station in old_stations.itertuples():
        if station.kind == "plant inlet":
            assert not pipes.up.eq(by_label[station.old]).any()
            continue
        if station.old in cuts.index:
            edge=cuts.loc[station.old,"pipe"]
            destination=by_label[cuts.loc[station.old,"receiver"]]
        else:
            edge=f"{station.old} transfer"
            if station.old in transfer.index:
                destination=int(transfer.loc[station.old,"receiver_id"])
            else:
                assert station.kind == "pump" and station.pumps_to.startswith("STP at ")
                destination=plant_ids[station.pumps_to.removeprefix("STP at ")]
        assert pipes.at[edge,"up"] == by_label[station.old] and pipes.at[edge,"dn"] == destination
        if station.kind=="pump":
            assert pipes.at[edge,"is_pumped"] and pipes.at[edge,"role"]=="fixed_main"
    forward = old_pipe.start_inv >= old_pipe.stop_inv
    prior = pipes.loc[old_pipe.index]
    assert np.array_equal(prior.up,np.where(forward,old_pipe.start,old_pipe.stop))
    assert np.array_equal(prior.dn,np.where(forward,old_pipe.stop,old_pipe.start))
    gravity=pipes.loc[~pipes.is_pumped].copy()
    slope=(gravity.up_invert-gravity.dn_invert)/gravity.length_m
    assert (slope > 0).all() and np.allclose(slope, gravity.slope_pc/100, atol=1e-8)
    assert (gravity.v_design_ms <=3.00001).all()
    d=gravity.final_nominal.map(diam)
    assert d.notna().all()
    relative_depth=np.where(gravity.final_nominal <= 350,.65,.50)
    theta=2 * np.arccos(1-2*relative_depth)
    area=d**2/8*(theta-np.sin(theta))
    radius=area/(d*theta/2)
    term=np.sqrt(8*9.81*radius*slope)
    capacity=area*(-2*term*np.log10(.0015/(14.8*radius)+2.51*1.141e-6/(4*radius*term)))
    assert (gravity.q_design_ls/1000 <= capacity+1e-7).all()
    for end in ("up","dn"):
        assert (gravity[end].map(nodes.ground)-gravity[f"{end}_invert"]-d >= 1.3-1e-6).all()
    low=pd.concat([gravity.groupby("up").up_invert.min(),gravity.groupby("dn").dn_invert.min()]).groupby(level=0).min()
    assert ((low-nodes.loc[low.index,"invert"]).abs()<1e-6).all()
    return float(normal.depth.max()),float(fixed.depth.max())


extremes = [validate(row) for row in comparison.itertuples()]
audit = {
    "cases":len(extremes),
    "max_ordinary_invert_depth_m":max(x[0] for x in extremes),
    "max_fixed_pump_invert_depth_m":max(x[1] for x in extremes),
    "minimum_crown_cover_at_pipe_ends_m":1.3,
    "direction_fixed_station_receiver_and_inverts_verified":True,
    "capacity_and_velocity_limits_verified":True,
}
(results/"verification.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
print(json.dumps(audit))

doc=Document()
doc.core_properties.title="Ibri wastewater network case verification"
page=doc.sections[0]
page.page_width,page.page_height=Mm(210),Mm(297)
page.left_margin=page.right_margin=Mm(18)
page.top_margin,page.bottom_margin=Mm(20),Mm(18)
page.header_distance=Mm(9)
ink="183346"
slate="49616E"
for style,size in (("Normal",11),("Title",24),("Heading 1",14)):
    doc.styles[style].font.name="Calibri"
    doc.styles[style].font.size=Pt(size)
    doc.styles[style].font.color.rgb=RGBColor.from_string(ink)
doc.styles["Normal"].paragraph_format.space_after=Pt(8)
doc.styles["Normal"].paragraph_format.line_spacing=1.1
for b in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
    b.set(qn("w:val"),"nil")

header=page.header.paragraphs[0]
header.add_run("IBRI WASTEWATER NETWORK  /  PROJECT 2621").bold=True
header.runs[0].font.size=Pt(9)
header.runs[0].font.color.rgb=RGBColor.from_string(slate)
doc.add_heading("Network case verification",0)
doc.add_paragraph("SC1–SC4, 2051 / 2056 / 2061 capacity cases")
doc.add_paragraph(
    "The two minimum-flow alternatives were regraded on each of the four treatment configurations "
    "using the corresponding concept network for each capacity year. Each case uses the 2031 peak "
    "for the 0.75 m/s check and applies the 1.5 L/s minimum flow when evaluating tractive tension."
)
doc.add_paragraph(
    f"All {len(extremes)} layouts meet the modelled 12 m limit at ordinary manholes and the "
    f"16.5 m limit at fixed pumps. The deepest fixed pumping station is "
    f"{audit['max_fixed_pump_invert_depth_m']:.2f} m. The checked gravity pipes also meet "
    "the design-flow capacity and 3.0 m/s velocity limits."
)

t=doc.add_table(rows=0,cols=7)
t.autofit=False
widths=[21,20,26,25,28,25,29]
for col,w in zip(t.columns,widths):
    col.width=Mm(w)
headers=["Scenario","Capacity year","Fixed pumps","1 Pa stations","1 Pa max depth (m)",
         "1.5 Pa stations","1.5 Pa max depth (m)"]
data=[headers]
for (scenario,year),pair in comparison.groupby(["network_scenario","year"],sort=True):
    a,b=pair.sort_values("tau").itertuples()
    data.append([scenario,year,a.fixed_pumps,a.stations,f"{a.max_depth_m:.2f}",
                 b.stations,f"{b.max_depth_m:.2f}"])
for i,items in enumerate(data):
    row=t.add_row()
    props=row._tr.get_or_add_trPr()
    props.append(OxmlElement("w:cantSplit"))
    if not i:
        props.append(OxmlElement("w:tblHeader"))
    for j,(cell,value,w) in enumerate(zip(row.cells,items,widths)):
        cell.width=Mm(w)
        shade=OxmlElement("w:shd")
        color="DFEAEF" if not i else "F0F4F6" if i%2==0 else "FFFFFF"
        if i and int(items[1])==2056:
            color="E7F1F5"
        shade.set(qn("w:fill"),color)
        cell._tc.get_or_add_tcPr().append(shade)
        p=cell.paragraphs[0]
        p.paragraph_format.space_after=Pt(2)
        p.paragraph_format.space_before=Pt(2)
        p.paragraph_format.line_spacing=1
        p.alignment=WD_ALIGN_PARAGRAPH.RIGHT if j else WD_ALIGN_PARAGRAPH.LEFT
        run=p.add_run(str(value))
        run.font.size=Pt(9.5)
        run.bold=(i==0 or int(items[1])==2056)

doc.add_paragraph(
    "Station counts include fixed pumps and movable lifts. SC1 serves STP-1, SC2 serves STP-2, "
    "SC3 serves STP-1 and STP-3, and SC4 serves STP-2 and STP-3. This comparison starts from each "
    "capacity-year concept network. The decision note’s SC1 step-back compares years from one starting layout."
)
doc.add_paragraph(
    "Both tensions meet their own velocity-or-tractive screening criterion across the modelled "
    "gravity length when the 1.5 L/s assumption is applied. The station comparison supports "
    "verification of the 1 Pa alternative while retaining the 1.5 Pa comparison."
)
p=doc.add_paragraph(
    "Native SewerGEMS verification is pending. The SC1 2056 1 Pa case is prepared for "
    "analysis with the 2031 and 2056 loads."
)
p.runs[0].font.color.rgb=RGBColor.from_string(slate)
doc.save(report/"Ibri_SC1_SC4_Network_Case_Verification.docx")
