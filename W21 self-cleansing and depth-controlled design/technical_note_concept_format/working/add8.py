from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from zipfile import ZipFile
from lxml import etree as E
import pymupdf,sys
pdf=pymupdf.open(sys.argv[1])
s=' '.join(pdf[24].get_text().split())
a=s.index('Steeper gradient')
b=s.index('At the head',a)
c=s.index('Table 8 gives',b)
e=s.index('Table 8:',c)
f=s.index(' Units ',e)
nums=s[s.index('5 30 0.10',f):s.index('6.6.',f)].split()
assert len(nums)==49
d=Document()
p=d.add_paragraph('Self-cleansing velocity and tractive force','Heading 2')
p.paragraph_format.page_break_before=True
for x,y in [(a,b),(b,c),(c,e)]:d.add_paragraph(s[x:y].strip())
d.add_paragraph(s[e:f],'Exhibit' if 'Exhibit' in d.styles else 'Caption').style='Normal'
t=d.add_table(rows=9,cols=7)
t.autofit=False
for j,w in enumerate([1.65,2.65,2.95,2.15,2.8,2.45,2.45]):
 t.columns[j].width=Cm(w)
 for cell in t.columns[j].cells:cell.width=Cm(w)
for j in range(5):t.cell(0,j).merge(t.cell(1,j))
t.cell(0,5).merge(t.cell(0,6))
for i,row in enumerate(t.rows):
 for j,cell in enumerate(row.cells):
  if (i==1 and j<5) or (i==0 and j==6):continue
  val=['Units','Population','Average Flow\n(L/s)','Peak\nFactor','Peak Flow\n(L/s)','Minimum Slope (ST)'][j] if i==0 else ['mm/m','1V:X H'][j-5] if i==1 else nums[(i-2)*7+j]
  cell.vertical_alignment=1
  fill='175375' if i<2 else ('EAF2F6' if i%2==0 else 'F7FAFC')
  cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill}"/>'))
  p=cell.paragraphs[0];p.alignment=1
  pf=p.paragraph_format;pf.space_before=pf.space_after=Pt(6);pf.line_spacing=1
  r=p.add_run(val);r.bold=i<2;r.font.size=Pt(10);r.font.color.rgb=RGBColor.from_string('FFFFFF' if i<2 else '18384A')
d.add_paragraph('Source: Haya Water, Standard Specifications, AM-ENG-WMD-03, Rev. 03 (2016), Section 6.5.3.2, p. 25.')
nodes=list(d._element.body)[:-1]
for n,style in [(nodes[4],'Exhibit'),(nodes[-1],'Notes')]:n.get_or_add_pPr().style=style
frag=b''.join(E.tostring(n) for n in nodes)
with ZipFile('Ibri_Self_Cleansing_Technical_Note.docx') as z,ZipFile('Ibri_Table8.docx','w') as out:
 for k in z.infolist():
  v=z.read(k)
  if k.filename=='word/document.xml':
   idx=v.rindex(b'<w:p ',0,v.index(b'49F13F83'))
   v=v[:idx]+frag+v[idx:]
   E.fromstring(v)
  out.writestr(k,v)
print(nums)
