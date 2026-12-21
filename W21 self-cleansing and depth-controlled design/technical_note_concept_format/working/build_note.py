from copy import deepcopy
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt
from docx.text.paragraph import Paragraph
from docx.table import _Row
from openpyxl import load_workbook


project=Path(sys.argv[1])
reference=Document(sys.argv[2])
note=Document(project/"source/Ibri_Self_Cleansing_Technical_Note_Final.docx")
working=project/"working"
blocks=list(note.element.body)
rel_ns="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
media={}
screening=json.loads((working/"screening_2031.json").read_text())
green="#4A5E26"
orange="#DA8900"


def graphics():
    plt.rcParams.update({"font.family":"Calibri","font.size":10,"text.color":"#18251F"})
    fig,ax=plt.subplots(figsize=(7.0,1.88))
    fig.subplots_adjust(left=.015,right=.988,top=.97,bottom=.025)
    ax.set(xlim=(0,10.25),ylim=(0,3.1))
    ax.axis("off")
    items=[
        (0.08,1.58,2.08,"2031 population","133,121"),
        (2.55,1.58,2.08,"Wastewater rate","171 L/person/day"),
        (5.02,1.58,2.1,"Total wastewater flow","22,764 m³/day"),
        (5.02,.16,2.1,"Total plots","71,396"),
        (7.95,.86,2.18,"Average flow per plot","319 L/day\n0.00369 L/s"),
    ]
    for x,y,w,label,result in items:
        ax.add_patch(FancyBboxPatch((x,y),w,1.14,boxstyle="round,pad=0.025,rounding_size=.07",
                                   edgecolor=green,facecolor="#F3F5EC",linewidth=1.15))
        ax.text(x+w/2,y+.83,label,ha="center",va="center",fontsize=9.3)
        ax.text(x+w/2,y+.38,result,ha="center",va="center",fontsize=11,fontweight="bold")
    arrows=[((2.18,2.15),(2.52,2.15)),((4.65,2.15),(4.99,2.15)),
            ((7.14,2.15),(7.92,1.7)),((7.14,.73),(7.92,1.17))]
    for start,end in arrows:
        ax.annotate("",xy=end,xytext=start,arrowprops={"arrowstyle":"-|>","lw":1.6,"color":orange,
                    "shrinkA":0,"shrinkB":0,"mutation_scale":12})
    fig.savefig(working/"design_basis_flow.png",dpi=330,facecolor="white")
    plt.close(fig)

    values=[screening[tau]["below_pct"] for tau in ("1","1.5")]
    fig,ax=plt.subplots(figsize=(6.65,1.05))
    fig.subplots_adjust(left=.30,right=.98,top=.96,bottom=.12)
    ax.set(xlim=(0,100),ylim=(-.5,1.5))
    ax.axis("off")
    for y,label,val,col in zip((1,0),tuple(f"{tau} Pa   {screening[tau]['cutoff']:,} plots" for tau in ("1","1.5")),values,("#175375","#A54129")):
        ax.barh(y,val,color=col,height=.48)
        ax.text(-2,y,label,ha="right",va="center",fontsize=9.5)
        ax.text(val-2,y,f"{val:.1f}%",ha="right",va="center",fontsize=10,color="white",fontweight="bold")
    fig.savefig(working/"screening_only.png",dpi=330,facecolor="white")
    plt.close(fig)


def replace_text(para,value):
    first=next((run for run in para.runs if run.text.strip()),None)
    if first:
        first.text=value
        for run in para.runs:
            if run._r is not first._r:
                run.text=""
    else:
        para.add_run(value)


def set_image(para,path,width,description):
    para.clear()
    para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    f=para.paragraph_format
    f.space_before=Pt(2)
    f.space_after=Pt(3)
    f.line_spacing=1
    picture=para.add_run().add_picture(str(path),width=Mm(width))
    picture._inline.docPr.set("descr",description)


def clone_with_media(node,old_part,new_part):
    clone=deepcopy(node)
    for el in clone.iter():
        for key,old_id in list(el.attrib.items()):
            if not key.startswith(rel_ns):
                continue
            old=old_part.rels[old_id]
            if old.is_external:
                el.set(key,new_part.relate_to(old.target_ref,old.reltype,is_external=True))
                continue
            assert old.reltype.endswith("/image"),old.reltype
            origin=old.target_part
            name=str(origin.partname)
            if name not in media:
                uri=PackURI(f"/word/media/concept_asset_{len(media)+1}{Path(name).suffix}")
                media[name]=Part(uri,origin.content_type,origin.blob,note.part.package)
            el.set(key,new_part.relate_to(media[name],old.reltype))
    return clone


def import_furniture(src,dst):
    dst.is_linked_to_previous=False
    for child in list(dst._element):
        dst._element.remove(child)
    for child in src._element:
        dst._element.append(clone_with_media(child,src.part,dst.part))
    for run in dst._element.iter(qn("w:t")):
        if run.text and "Concept Design Report" in run.text:
            run.text=run.text.replace("Concept Design Report","Self-Cleansing and Tractive Force Technical Note")
    for shade in dst._element.iter(qn("w:shd")):
        if shade.get(qn("w:fill"))=="4F6228":
            for attr in ("themeFill","themeFillShade","themeFillTint"):
                shade.attrib.pop(qn(f"w:{attr}"),None)
    for field in dst._element.iter(qn("w:fldChar")):
        if field.get(qn("w:fldCharType"))=="begin":
            field.set(qn("w:dirty"),"true")


def set_exhibit_size(block,width):
    inline=block.xpath(".//wp:inline")[0]
    extent=inline.find(qn("wp:extent"))
    factor=Mm(width)/int(extent.get("cx"))
    for element in [extent,*inline.xpath(".//a:xfrm/a:ext")]:
        for key in ("cx","cy"):
            element.set(key,str(round(int(element.get(key))*factor)))


graphics()
intro=Paragraph(blocks[9],note)
caption=intro.insert_paragraph_before("2031 wastewater flow per plot","Exhibit")
caption.paragraph_format.keep_with_next=True
caption.paragraph_format.space_before=Pt(5)
figure=intro.insert_paragraph_before(style="Notes")
set_image(figure,working/"design_basis_flow.png",174,
          "2031 population of 133,121 multiplied by 171 L/person/day gives 22,764 m³/day. "
          "Divided by 71,396 plots, this gives 319 L/day or 0.00369 L/s per plot.")
blocks[8].getparent().remove(blocks[8])
intro.paragraph_format.page_break_before=True
Paragraph(blocks[11],note).paragraph_format.page_break_before=False
sheet=load_workbook(project/"Ibri_Minimum_Slope_Calculator_Peak_Flow_Units.xlsx",data_only=True)["Sheet 2"]
count=101
daily_litres=sheet["D3"].value
average=count*daily_litres/86400
conversion=sheet["B41"].value
peak=sheet["B39"].value*(average*conversion)**sheet["B40"].value/conversion
slope=.0055*peak**(-.461)
assert 1.49<peak<1.50 and slope<=.005
screen=note.tables[0]
border_row=deepcopy(screen.rows[10]._tr)
screen.rows[10]._tr.addnext(border_row)
added=_Row(border_row,screen)
vals=[str(count),f"{daily_litres/86400:.5f}",f"{average:.2f}","Merrimack",
      f"{peak/average:.2f}",f"{peak:.2f}","0.0055",f"{slope:.2%}"]
for cell,v in zip(added.cells[1:],vals):
    replace_text(cell.paragraphs[0],v)
for cell in screen.rows[10].cells[1:]:
    for shade in list(cell._tc.iter(qn("w:shd"))):
        shade.getparent().remove(shade)
for row in note.tables[4].rows:
    for item in list(row._tr.iter(qn("w:trHeight"))):
        item.getparent().remove(item)
for i in (33,34,35):
    f=Paragraph(blocks[i],note).paragraph_format
    f.space_before=Pt(2)
    f.space_after=Pt(2)
replace_text(Paragraph(blocks[10],note),
             "Using peak flows, the DN200 plot-count thresholds for a 0.50% gradient are "
             "101 plots (1.50 L/s) at 1 Pa and 277 plots (3.63 L/s) at 1.5 Pa. The screen uses "
             "Peltier through 100 plots and Merrimack above 100.")
replace_text(Paragraph(blocks[13],note),
             "The reference network contains 1,498 km of gravity sewer, including 1,346 km of DN200 (90%). "
             "Table 2 and Map A1 apply the peak-flow screening thresholds to the reference network.")
comparison=note.tables[1]
for r,tau in enumerate(("1","1.5"),1):
    row=screening[tau]
    vals=[f"{tau} Pa",f'{row["cutoff"]:,}',
          f'{row["at_or_above_km"]:,.2f} ({row["at_or_above_pct"]:.1f}%)',
          f'{row["below_km"]:,.2f} ({row["below_pct"]:.1f}%)']
    for cell,v in zip(comparison.rows[r].cells,vals):
        p=cell.paragraphs[0]
        replace_text(p,v)
        for extra in cell.paragraphs[1:]:
            extra._p.getparent().remove(extra._p)
replace_text(Paragraph(blocks[18],note),"DN200 sewer length below the peak-flow screening thresholds")
set_image(Paragraph(blocks[17],note),working/"updated_plot_map.png",154,
          "Map A1. DN200 sewers by upstream plot count at the 101-plot and 277-plot screening thresholds.")
set_image(Paragraph(blocks[19],note),working/"screening_only.png",168,
          "81.6% of DN200 length is below 101 upstream plots at 1 Pa and 92.6% is below 277 at 1.5 Pa.")
replace_text(Paragraph(blocks[20],note),
             "The plot-count screen identifies 81.6% of DN200 sewer length below the 1 Pa threshold and "
             "92.6% below the 1.5 Pa threshold. These percentages are based on plot counts. "
             "Table 5 presents the separate network hydraulic checks.")

# Keep the reference cover drawing and editable text box. The cover has no running furniture.
for i in range(3):
    src=deepcopy(reference.element.body[i])
    for sub in src.iter(qn("w:sectPr")):
        for el in list(sub):
            if el.tag in (qn("w:headerReference"),qn("w:footerReference"),qn("w:pgNumType")):
                sub.remove(el)
    cover=clone_with_media(src,reference.part,note.part)
    for text in cover.iter(qn("w:t")):
        if text.text and "CONCEPT DESIGN REPORT" in text.text:
            text.text=text.text.replace("CONCEPT DESIGN REPORT","SELF-CLEANSING NOTE")
    blocks[0].addprevious(cover)
cover,main,results,conclusions,maps,concept_map=note.sections
cover.different_first_page_header_footer=True

for i,s in enumerate((main,results,conclusions,maps,concept_map)):
    land=s.orientation==WD_ORIENT.LANDSCAPE
    src=reference.sections[2 if land else 1]
    s.page_width,s.page_height=(Mm(420),Mm(297)) if i==4 else (Mm(297),Mm(420)) if i==3 else (src.page_width,src.page_height)
    s.left_margin,s.right_margin=src.left_margin,src.right_margin
    s.top_margin=Mm(31)
    s.bottom_margin=Mm(15.5)
    s.header_distance,s.footer_distance=src.header_distance,src.footer_distance
    s.different_first_page_header_footer=False
    import_furniture(src.header,s.header)
    import_furniture(src.footer,s.footer)
    for item in s._sectPr.findall(qn("w:pgNumType")):
        s._sectPr.remove(item)
    if i==0:
        counter=OxmlElement("w:pgNumType")
        counter.set(qn("w:start"),"1")
        s._sectPr.insert_element_before(counter,"w:cols","w:formProt","w:vAlign","w:titlePg")

# Letter-size settings from the input would otherwise cover or clip the new furniture.
for index in (44,45,46):
    set_image(Paragraph(blocks[index],note),working/f"stations_{index-43}.png",255,
              f"Map A{index-42}. Station comparisons at 1 Pa and 1.5 Pa.")
set_exhibit_size(blocks[49],322)
p=Paragraph(blocks[48],note)
p.paragraph_format.keep_with_next=True
for size in (note.tables[0],):
    assert len(size.rows)==34

settings=note.settings.element
update=settings.find(qn("w:updateFields"))
if update is None:
    update=OxmlElement("w:updateFields")
    settings.append(update)
update.set(qn("w:val"),"true")
note.core_properties.title="Self-cleansing and tractive force technical note"
note.save(project/"Ibri_Self_Cleansing_Technical_Note.docx")

