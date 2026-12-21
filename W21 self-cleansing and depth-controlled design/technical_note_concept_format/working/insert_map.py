import docx
from docx.shared import Cm,Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from zipfile import ZipFile
from lxml import etree as E
from io import BytesIO
src='Ibri_Table8_Comparison_Auto.docx'
d=docx.Document(src)
for i in [23,31]:d.paragraphs[i].paragraph_format.page_break_before=True
anchor=d.paragraphs[23]
assert anchor.text.startswith('Comparing Haya')
p=anchor.insert_paragraph_before('Map ',style='Exhibit')
p.alignment=1
def fld(x):
 e=OxmlElement('w:fldChar');e.set(qn('w:fldCharType'),x);p.add_run()._r.append(e)
fld('begin')
e=OxmlElement('w:instrText');e.text=r' SEQ ProjectMap \* ARABIC ';e.set(qn('xml:space'),'preserve');p.add_run()._r.append(e)
fld('separate');p.add_run('1');fld('end')
p.add_run('. Existing and proposed plots included in the 2031 flow allocation')
p.paragraph_format.keep_with_next=True
p=anchor.insert_paragraph_before();p.alignment=1
p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True
p.add_run().add_picture('qgis/Flow2031.png',width=Cm(17.7))
p=anchor.insert_paragraph_before('Distributing the 2031 wastewater flow equally across all 71,396 plots gives an average of 0.00369 L/s per plot. At the minimum DN200 gradient of 0.50%, it takes 277 upstream plots to generate the peak flow of 3.63 L/s needed to achieve 1.5 Pa.')
p.paragraph_format.keep_with_next=True
p=anchor.insert_paragraph_before('The guideline refers to low flows “at the head of the sewerage systems”. Under this allocation, the tractive tension can remain below 1.5 Pa well beyond the first few connections, even where a sewer serves hundreds of plots.')
p.paragraph_format.keep_together=True
buf=BytesIO();d.save(buf)
with ZipFile(src) as a,ZipFile(buf) as b,ZipFile('Ibri_2031_Plot_Map.docx','w') as out:
 for x in b.infolist():
  k=x.filename
  out.writestr(x,b.read(k) if k not in a.namelist() or k in ['word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'] else a.read(k))
o=docx.Document(src);r=docx.Document('Ibri_2031_Plot_Map.docx')
assert [p.text for p in o.paragraphs]==[p.text for p in r.paragraphs[:23]+r.paragraphs[27:]]
assert [t._tbl.xml for t in o.tables]==[t._tbl.xml for t in r.tables]

