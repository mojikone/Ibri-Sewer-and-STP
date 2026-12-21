from pathlib import Path
import csv
import json
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
from docx import Document
from docx.enum.section import WD_SECTION, WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Mm, Pt, RGBColor


work, source = (Path(p).resolve() for p in sys.argv[1:3])
results = work / "results"
out = work / "report"
qgis = out / "qgis"
stem = "Ibri_Self_Cleansing_and_Tractive_Force_Decision_Note"
ink, slate, blue, rust = "#183346", "#49616e", "#175375", "#a54129"
ref = "https://sleigh-munoz.co.uk/wash/Mara/simpsewdesman/simplified_sewerage_manual_full.pdf#page=24"


def rows(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


cases = rows(results / "scenario_comparison.csv")
years = rows(results / "design_year_check.csv")
loads = json.loads((results / "load_basis.json").read_text())
plot = json.loads((results / "plot_screen.json").read_text())
assert len(cases) == 16 and len(years) == 10
assert all(row["converged"] == "True" for row in cases + years)
assert all(int(r[field])==0 for r in cases+years for field in 
           ("ordinary_over_12","fixed_over_165","design_velocity_over_3","design_capacity_exceedances"))
f1, f15 = cases[-2:]
assert f1["case"] == "F 1.5 L/s 1 Pa" and f15["case"] == "F 1.5 L/s 1.5 Pa"
pairs = list(zip(cases[::2],cases[1::2]))
tops = ["4%","3%","2%","1.5%","1%","0.75%","0.50%"]
groups = [*tops,"1.5 L/s floor"]


def n(row, key):
    return f"{int(row[key]):,}"


def f(row, key, decimals=1):
    return f"{float(row[key]):,.{decimals}f}"


def graphics():
    plt.rcParams.update({"font.family":"Arial","font.size":9,"axes.labelcolor":ink,
                         "xtick.color":slate,"ytick.color":slate,"text.color":ink})
    fig, ax = plt.subplots(figsize=(6.84,1.12))
    ax.set(xlim=(0,9),ylim=(0,2.52))
    ax.axis("off")
    for y,tension,color in [(1.52,1,blue),(.55,1.5,rust)]:
        ax.text(.04,y+.33,f"{tension:g} Pa",fontweight="bold",color=color,va="center")
        for j, group in enumerate(groups):
            x = .89+j
            ax.add_patch(Rectangle((x,y),.81,.66,facecolor=color if j==7 else "#edf2f4",
                                   edgecolor=color if j==7 else "#becbd0",lw=.75))
            text = f"S {group}" if j<7 else "F 1.5 L/s"
            ax.text(x+.405,y+.33,text,ha="center",va="center",color="white" if j==7 else ink,
                    fontsize=8,fontweight="bold")
            if j<7:
                ax.add_patch(FancyArrowPatch((x+.83,y+.33),(x+.994,y+.33),arrowstyle="-|>",
                                             mutation_scale=6,color=slate,lw=.8))
    ax.text(.9,.17,"Successively flatter slope ladders",fontsize=8,color=slate)
    ax.text(7.84,.17,"Minimum-flow test",fontsize=8,color=slate)
    fig.subplots_adjust(0,0,1,1)
    fig.savefig(out/"scenario_sequence.png",dpi=320)
    plt.close(fig)

    fig,(ax,b)=plt.subplots(1,2,figsize=(6.84,2.02),gridspec_kw={"width_ratios":[1.5,1]})
    for a in (ax,b):
        a.spines[["top","right","left"]].set_visible(False)
        a.spines["bottom"].set_color("#a2b3bb")
        a.tick_params(length=0)
        a.set_axisbelow(True)
    ax.grid(axis="y",color="#dce5e8",lw=.65)
    slopes=[float(t.strip("%")) for t in tops]
    for items,c,name in [(cases[::2],blue,"1 Pa"),(cases[1::2],rust,"1.5 Pa")]:
        y=[int(r["stations"]) for r in items[:-1]]
        ax.plot(slopes,y,color=c,marker="o",markersize=3.8,lw=1.7)
        ax.annotate(name,(4,y[0]),xytext=(4,0),textcoords="offset points",va="center",color=c,fontweight="bold")
    ax.set(xlim=(.38,4.78),ylim=(0,2650),xticks=[.5,1,1.5,2,3,4],yticks=[0,600,1200,1800,2400],
           xlabel="Maximum slope in ladder (%)")
    ax.set_yticklabels(["0","600","1,200","1,800","2,400"])
    ax.text(0,1.05,"Slope ladders",transform=ax.transAxes,fontweight="bold")
    b.spines["bottom"].set_visible(False)
    v=[int(f1["stations"]),int(f15["stations"])]
    b.barh([1,0],v,color=[blue,rust],height=.46)
    b.set(xlim=(0,max(v)*1.21),ylim=(-.6,1.6),xticks=[],yticks=[1,0],yticklabels=["1 Pa","1.5 Pa"])
    for y,value,color in zip([1,0],v,[blue,rust]):
        b.text(value+max(v)*.036,y,str(value),va="center",color=color,fontweight="bold")
    b.text(0,1.05,"1.5 L/s minimum flow",transform=b.transAxes,fontweight="bold")
    fig.subplots_adjust(left=.074,right=.99,top=.85,bottom=.22,wspace=.49)
    fig.savefig(out/"station_curves.png",dpi=330)
    plt.close(fig)


graphics()
doc = Document(source)
doc.core_properties.title = "Self-cleansing and tractive force decision note"
doc.core_properties.subject = "Ibri wastewater network, SC1"
# This is a full update of the client's note. Retain the document's template and replace its draft body.
body = doc._element.body
for child in list(body):
    if child.tag != qn("w:sectPr"):
        body.remove(child)
sec = doc.sections[0]
sec.page_width,sec.page_height = Mm(210),Mm(297)
sec.left_margin=sec.right_margin=Mm(17)
sec.top_margin,sec.bottom_margin=Mm(20),Mm(17)
sec.header_distance,sec.footer_distance=Mm(8),Mm(8)


def style(name, size, color=ink, bold=False, before=0, after=0, spacing=1.09):
    x = doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    x.font.name,x.font.size="Calibri",Pt(size)
    x.font.color.rgb,x.font.bold=RGBColor.from_string(color.lstrip("#")),bold
    x.font.italic=False
    p=x.paragraph_format
    p.space_before,p.space_after,p.line_spacing=Pt(before),Pt(after),spacing
    return x


style("Normal",11,after=6)
ts=style("Title",25,bold=True,after=3)
for edge in ts.element.xpath("./w:pPr/w:pBdr/w:bottom"):
    edge.set(qn("w:val"),"nil")
style("Heading 1",17,bold=True,after=6)
style("Heading 2",12,bold=True,before=6,after=4)
style("Project subtitle",11,slate,after=10)
style("Exhibit",10.5,bold=True,before=6,after=3).paragraph_format.keep_with_next=True
style("Notes",9.4,slate,after=5)
style("Cell",9.45,spacing=1.0)
style("Furniture",8.8,slate)
style("Map image",1,spacing=1)


def p(text="",style_name=None):
    return doc.add_paragraph(text,style_name)


def furniture(paragraph,left,right=None):
    paragraph.clear()
    paragraph.style="Furniture"
    paragraph.paragraph_format.tab_stops.add_tab_stop(Mm(176),WD_TAB_ALIGNMENT.RIGHT)
    paragraph.add_run(left).bold=right is not None
    paragraph.add_run("\t")
    if right:
        paragraph.add_run(right)
    else:
        field=OxmlElement("w:fldSimple")
        field.set(qn("w:instr"),"PAGE")
        paragraph._p.append(field)
    wrapper=OxmlElement("w:pBdr")
    edge=OxmlElement("w:bottom" if right else "w:top")
    for key,value in {"val":"single","sz":"5","space":"4","color":"BAC8CD"}.items():
        edge.set(qn("w:"+key),value)
    wrapper.append(edge)
    paragraph._p.get_or_add_pPr().append(wrapper)


furniture(sec.header.paragraphs[0],"IBRI WASTEWATER NETWORK","PROJECT 2621")
furniture(sec.footer.paragraphs[0],"SC1   /   2031 CLEANSING CHECK")


def table(labels, data, widths, split=0, highlight=(), compact=False):
    t=doc.add_table(rows=0,cols=len(labels))
    t.autofit=False
    for c,width in zip(t.columns,widths):
        c.width=Mm(width)

    def put(cell,text,color,bold=False,white=False,right=False):
        tc=cell._tc.get_or_add_tcPr()
        shade=OxmlElement("w:shd")
        shade.set(qn("w:fill"),color)
        tc.append(shade)
        margin=OxmlElement("w:tcMar")
        for key,amount in (("top",23 if compact else 40),("bottom",23 if compact else 40),
                           ("left",70),("right",70)):
            edge=OxmlElement(f"w:{key}")
            edge.set(qn("w:w"),str(amount))
            edge.set(qn("w:type"),"dxa")
            margin.append(edge)
        tc.append(margin)
        para=cell.paragraphs[0]
        para.style="Cell"
        if right:
            para.alignment=WD_ALIGN_PARAGRAPH.RIGHT
        run=para.add_run(str(text))
        run.bold=bold
        if white:
            run.font.color.rgb=RGBColor(255,255,255)

    if split:
        row=t.add_row()
        for c,w in zip(row.cells,widths):
            c.width=Mm(w)
        row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        a=row.cells[1].merge(row.cells[split])
        b=row.cells[split+1].merge(row.cells[-1])
        for c,text,color in ((row.cells[0],"Scenario","DEE8EC"),(a,"1 Pa",blue[1:]),(b,"1.5 Pa",rust[1:])):
            put(c,text,color,True,text!="Scenario")
            c.paragraphs[0].paragraph_format.keep_with_next=True
    for i,values in enumerate([labels,*data]):
        row=t.add_row()
        props=row._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
        if not i:
            props.append(OxmlElement("w:tblHeader"))
        for j,(c,w,text) in enumerate(zip(row.cells,widths,values)):
            c.width=Mm(w)
            pale = ("E9F2F6" if j<=split else "F8EEEB") if split and j else "EFF3F5"
            fill="DEE8EC" if not i and (not split or not j) else pale if not i or i%2==0 else "FFFFFF"
            if i-1 in highlight:
                fill="D7E8EE" if j<=split or not split else "F1DFD9"
            put(c,text,fill,not i or i-1 in highlight,right=j>0)
            if not i:
                c.paragraphs[0].paragraph_format.keep_with_next=True
    return t


def picture(path,width,alt,as_map=False):
    paragraph=p(style_name="Map image" if as_map else "Notes")
    paragraph.alignment=WD_ALIGN_PARAGRAPH.CENTER
    shape=paragraph.add_run().add_picture(str(path),width=Mm(width))
    shape._inline.docPr.set("descr",alt)
    return paragraph


def hyperlink(paragraph,title,url):
    h=OxmlElement("w:hyperlink")
    h.set(qn("r:id"),paragraph.part.relate_to(url,RELATIONSHIP_TYPE.HYPERLINK,is_external=True))
    r=OxmlElement("w:r")
    rp=OxmlElement("w:rPr")
    color=OxmlElement("w:color")
    color.set(qn("w:val"),blue[1:])
    under=OxmlElement("w:u")
    under.set(qn("w:val"),"single")
    rp.extend([color,under])
    txt=OxmlElement("w:t")
    txt.text=title
    r.extend([rp,txt])
    h.append(r)
    paragraph._p.append(h)


doc.add_heading("Self-cleansing and tractive force",0)
p("Ibri wastewater network decision note   /   SC1, STP-1", "Project subtitle")
opening=p()
opening.add_run("Decision requested. ").bold=True
opening.add_run(
    f"Confirm whether to carry forward 1 Pa with a 1.5 L/s minimum design flow. "
    f"The 2056 regrade gives {n(f1,'stations')} pumping and lift stations at 1 Pa and "
    f"{n(f15,'stations')} at 1.5 Pa. Both options meet the modelled depth limits. "
    "The 1.5 Pa case remains the comparison if the client requires the higher tension."
)
p("The modelled result depends on the minimum design flow. At the actual 2031 modelled peak, applying the "
  f"same velocity-or-tractive check without the floor gives {f(f1,'unfloored_pct')}% of gravity length at 1 Pa "
  f"and {f(f15,'unfloored_pct')}% at 1.5 Pa. Client agreement on that assumption is part of the slope decision.")

doc.add_heading("1. Design year and 2031 flow",2)
p("Each design year sets the capacity to be conveyed. We then check every gravity sewer at the 2031 peak for "
  "0.75 m/s. At low-flow heads where the velocity cannot reasonably be achieved, we calculate the tractive "
  "gradient. We tested 2071 first and then stepped back in five-year intervals through 2051. The detailed "
  "comparison uses the 2056 capacity case.")
p(f"At 164 L/person/day of domestic water use, the adopted allowances for non-domestic and government "
  "demand are 22% and 14% of domestic use. Return factors are 85% for domestic use and 54% for both "
  "other uses. This gives about 171 L/person/day of wastewater. The population projection uses an "
  f"occupancy of 4.8 and gives {loads['population_2031']:,} people in 2031.")
p(f"We divided the 2031 population-based flow of {loads['domestic_2031_m3d']:,.0f} m³/day across "
  f"{loads['inside']:,} mapped plots inside the project boundary, including {loads['existing']:,} existing "
  f"and {loads['inside']-loads['existing']:,} future plots. The resulting allowance is "
  f"{loads['unit_2031_lpd']:.0f} L/day or {loads['unit_2031_lpd']/86400:.5f} L/s per plot. "
  f"{loads['connected']:,} plots have an active sewer assignment. The model adds the separate industrial estate "
  "loads and conduit infiltration, then peaks each gravity catchment. Pumped inflows enter at their modelled peak.")

doc.add_heading("2. What a 0.50% gradient means for DN200",2)
p("The concept network has about 1,498 km of gravity sewers, including 1,346 km of DN200. The plot-count "
  "check uses the average allowance per plot. It shows how the number of plots affects the tractive gradient "
  "before applying the model’s 2031 peak factors.")
table(["Tension","Screening plots","DN200 at cutoff or higher","Exact plots for 0.50%","DN200 at exact cutoff or higher"],
      [[f"{tau} Pa",f"{x['cutoff']:,}",f"{x['km_at_cut']:.2f} km ({x['pct_at_cut']:.1f}%)",f"{x['strict']:,}",
        f"{x['km_strict']:.2f} km ({x['pct_strict']:.1f}%)"]
       for tau,x in plot["thresholds"].items()],[24,30,44,36,42])
p("Map A1 shows the pipes up to and including each screening cutoff. At 300 plots, the computed gradient is "
  "about 0.525% at 1 Pa. "
  "At 1,000 plots, it is about 0.496% at 1.5 Pa. The exact cutoffs use whole plots and the unrounded equation.",
  "Notes")

doc.add_page_break()
doc.add_heading("3. How flow sets the gradient",1)
intro=p("PAM-GUD-203 Rev. 01, §4.2.2.1, gives S = K × τ¹·²³ × Q⁻⁰·⁴⁶¹. "
        "Here S is slope in m/m, τ is tractive tension in Pa and Q is in L/s, with K = 0.0055. "
        "The 1.5 L/s minimum is a design assumption from ")
hyperlink(intro,"Mara, Sleigh and Tayler (2001), pp. 12 and 17–18",ref)
intro.add_run(". The guideline calls for the steeper calculated gradient where both the velocity and tractive "
              "methods apply. It uses the tractive method at heads where the velocity cannot be attained.")
p("Table 1. Effect of upstream plot count on tractive gradient", "Exhibit")
plot_examples=[]
for plots in (1,2,5,10,20,30,40,50,100,200,300,400,407,500,1000):
    q=loads["unit_2031_lpd"]*plots/86400
    plot_examples.append([f"{plots:,}",f"{q:.4f}",
                          f"{100*.0055*q**-.461:.3f}%",f"{100*.0055*1.5**1.23*q**-.461:.3f}%"])
table(["Upstream plots","Average flow (L/s)","Gradient at 1 Pa","Gradient at 1.5 Pa"],
      plot_examples,[40,48,44,44],compact=True)
p("The 1.5 L/s design flow gives a calculated slope of 0.456% at 1 Pa and 0.751% at 1.5 Pa, "
  "before applying the pipe minimum or rounding the gradient.", "Notes")
p("Table 2. Peak-flow bands for the full 4% slope ladder", "Exhibit")
ladder=[4,3,2.5,2,1.5,1,.75,.50]
q_bounds={tau:[(.0055*tau**1.23/(s/100))**(1/.461) for s in ladder] for tau in (1,1.5)}
band_rows=[["4% cap, target unmet",*[f"<{q_bounds[t][0]:.3f}" for t in (1,1.5)]]]
for i,s in enumerate(ladder[:-2]):
    band_rows.append([f"{s:g}%",*[f"{q_bounds[t][i]:.3f} to <{q_bounds[t][i+1]:.3f}" for t in (1,1.5)]])
band_rows.extend([["0.75% step or sufficient baseline",*[f"≥{q_bounds[t][-2]:.3f}" for t in (1,1.5)]],
                  ["0.50% check where available",*[f"≥{q_bounds[t][-1]:.3f}" for t in (1,1.5)]]])
table(["Step or condition","2031 peak at 1 Pa (L/s)","2031 peak at 1.5 Pa (L/s)"],band_rows,[68,54,54],compact=True)
p("Select the mildest available step that meets the tractive gradient. Retain a sufficient baseline grade. "
  "The lower ladders limit the maximum target slope, so low-flow pipes can fall short of the tractive check. "
  "Table 11 minimum gradients apply by pipe size.", "Notes")

doc.add_page_break()
doc.add_heading("4. Scenario sequence and results",1)
p("We ran the full 4% ladder at each tension, then lowered its maximum step. The full ladder uses "
  "4%, 3%, 2.5%, 2%, 1.5%, 1% and 0.75%. The 0.50% case uses a single trial step. The final pair uses "
  "the greater of the modelled 2031 peak and 1.5 L/s for tractive tension, with 0.05 percentage-point increments.")
p("The trials apply the velocity check first. The ladder cases use their own gradient cap, and the "
  "minimum-flow cases test velocity up to 0.75%. The tractive rule governs where the velocity check falls short.",
  "Notes")
p("Figure 1. Sequence of the 16 scenarios", "Exhibit")
picture(out/"scenario_sequence.png",176,"Two parallel scenario sequences at 1 Pa and 1.5 Pa. Each runs caps of "
        "4, 3, 2, 1.5, 1, 0.75 and 0.50 percent before testing a 1.5 litre per second minimum flow.")
p("Figure 2. Total pumping and lift stations by scenario", "Exhibit")
picture(out/"station_curves.png",176,"Slope ladder curves compare station counts. The minimum-flow options "
        f"have {n(f1,'stations')} stations at 1 pascal and {n(f15,'stations')} at 1.5 pascals.")
p("Table 3. Stations and manhole depths by scenario", "Exhibit")
table(["Trial",*["Total","Added lifts","Mean (m)","Max (m)"]*2],
      [[name,*[v for r in (a,b) for v in (n(r,"stations"),n(r,"added_lifts"),f(r,"mean_depth_m",2),f(r,"max_depth_m",2))]]
       for name,(a,b) in zip(groups,pairs)],[40,*[17]*8],split=4,highlight=(7,),compact=True)
p("Total includes the 14 fixed pumps and all lifts in each run. The plant inlet is excluded from the station "
  "count. The station maps use the same scenario names and extent. The 12 m limit applies to ordinary manholes "
  "and movable lifts. The 16.5 m limit applies at the fixed pumping stations.", "Notes")

doc.add_page_break()
doc.add_heading("5. Depth and design-year checks",1)
p("We tested replacing each existing short lift main with a gravity connection to its recorded receiving "
  "manhole in the same direction. We used one gradient along a uniform street run and allowed steeper "
  "grades on falling ground, subject to cover and velocity. Where gravity would exceed the depth limit, "
  "we placed a lift upstream and re-laid the affected reach. Fixed pumping locations were used in every case.")
p("We checked each manhole invert against the lowest connected gravity pipe. All 16 runs met the modelled "
  "12 m limit at ordinary manholes and the 16.5 m limit at fixed pumps. The gravity pipes also passed the "
  "modelled capacity and 3.0 m/s maximum-velocity checks at the design flow.")
p("Table 4. Number of manholes by invert depth", "Exhibit")
table(["Depth bands (m)",*["≤3",">3–6",">6–12","12–16.5",">16.5"]*2],
      [[name,*[n(r,k) for r in (a,b) for k in ("depth_0_3","depth_3_6","depth_6_12","depth_12_165","depth_over_165")]]
       for name,(a,b) in zip(groups,pairs)],[40,*([12.5,12.5,13,17,13]*2)],split=5,highlight=(7,),compact=True)
p("Each band above 3 m excludes its lower endpoint. The manholes in the 12–16.5 m band are at fixed "
  "pumping stations.", "Notes")
p("Table 5. Design-year step-back, 1.5 L/s minimum-flow cases", "Exhibit")
year_pairs=[(year,*[next(r for r in years if int(r["year"])==year and float(r["tau"])==t) for t in (1,1.5)])
            for year in (2071,2066,2061,2056,2051)]
table(["Capacity year",*["Stations","2031 at 0.75 m/s (%)"]*2],
      [[year,*[v for r in (a,b) for v in (n(r,"stations"),f(r,"velocity_pct"))]] for year,a,b in year_pairs],
      [44,25,41,25,41],split=2,highlight=(3,),compact=True)
p("Across the years tested, about 13% of the gravity length in the minimum-flow cases reaches 0.75 m/s "
  "at the 2031 peak. Both 2056 minimum-flow options pass their own combined velocity and tractive checks "
  "throughout when the assumed floor is applied. Under the common 1.5 Pa check with that floor, the "
  f"1 Pa layout passes {f(f1,'common_15pa_pct')}% by gravity length.")
p("Confirm the tension and minimum-flow assumption, then verify the selected layout and station duties in "
  "SewerGEMS. The modelled lift counts reflect the depth-controlled layouts and are subject to site and "
  "pumping checks.")
p("Design basis. Ibri Concept Design Report, First Issue 3 December 2026, §3.4.2 and §7.5.2. "
  "PAM-GUD-203 Rev. 01, §§4.2.2, 4.2.3, 4.3 and Table 11.", "Notes")

images=[("plot_counts",True),("stations_1",False),("stations_2",False),("stations_3",False)]
for i,(name,landscape) in enumerate(images):
    s=doc.add_section(WD_SECTION.NEW_PAGE) if i<2 else doc.sections[-1]
    if i<2:
        s.orientation=WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        s.page_width,s.page_height=(Mm(420),Mm(297)) if landscape else (Mm(297),Mm(420))
        s.left_margin=s.right_margin=s.top_margin=s.bottom_margin=Mm(6)
        s.header.is_linked_to_previous=False
        s.footer.is_linked_to_previous=False
    paragraph=picture(qgis/f"{name}.png",405 if landscape else 282,
                      "Map A1, paired DN200 upstream plot counts." if landscape
                      else f"Map A{i+1}, paired pumping and lift station locations.",True)
    if i>=2:
        paragraph.paragraph_format.page_break_before=True
doc.save(out/f"{stem}.docx")
