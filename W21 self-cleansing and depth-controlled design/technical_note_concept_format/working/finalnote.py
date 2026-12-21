import docx,io
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile
root=Path('Route_details')
d=docx.Document('Ibri_Plot_and_Station_Maps.docx')
p=d.paragraphs
def para(ix,t='',style='Normal',br=False):
 a=p[ix].insert_paragraph_before(t,style);a.paragraph_format.page_break_before=br;return a
def img(ix,f,w=17.4):
 a=para(ix);a.alignment=1;pf=a.paragraph_format;pf.space_before=Pt(0);pf.space_after=Pt(4);pf.line_spacing=1
 a.add_run().add_picture(str(f),width=Cm(w));return a
def hd(ix,t,br=False):
 a=para(ix,t,'Exhibit',br);a.alignment=0;a.paragraph_format.keep_with_next=True;return a
def call(ix,t):
 a=para(ix);a._p.replace(a._p.pPr,deepcopy(p[43]._p.pPr));a.add_run(t).bold=True;return a
def shade(c,color):
 pr=c._tc.get_or_add_tcPr();sh=pr.find(qn('w:shd'))
 if sh is None:sh=OxmlElement('w:shd');pr.append(sh)
 sh.set(qn('w:fill'),color)
for i in [39,40]:p[24]._p.addprevious(p[i]._p)
hd(24,'Minimum gradient at the head of a sewer')
import pymupdf as m
a=m.open('working/Clause.png')
# Use the highlighted extract from the original standard.
f=Path('working/headtext.png')
from PIL import Image
im=Image.open('working/Clause.png');im.crop((8,1100,1895,1460)).save(f)
img(24,f,16.7)
para(24,'Nama Water Services, PAM-GUD-203, Rev. 01, §4.2.2.1, p. 27.','Notes')
for i,row in enumerate(d.tables[1].rows):
 if i<2:continue
 c=row.cells
 if c[1].text=='1':c[3].paragraphs[0].runs[0].text='0.00369'
 if (c[0].text,c[1].text) in [('1 Pa','100'),('1.5 Pa','277')]:
  for j in range(1,9):
   shade(c[j],('AED8EC' if j==8 else 'E3F2F8') if i==10 else ('FFD394' if j==8 else 'FFF0D9'))
   if j in (1,6,8):
    for r in c[j].paragraphs[0].runs:r.bold=True
hd(38,'Map A1. DN200 sewers by upstream plot count')
tbl=d.add_table(rows=3,cols=2);tbl.autofit=False;tbl.alignment=1
for j in range(2):
 tbl.columns[j].width=Cm(8.82)
 for i in range(3):
  c=tbl.cell(i,j);c.width=Cm(8.82);a=c.paragraphs[0];a.alignment=1;a.paragraph_format.space_after=Pt(1);a.paragraph_format.space_before=Pt(1);a.paragraph_format.line_spacing=1
  if i==1:a.add_run().add_picture('working/zoom%d.png'%j,width=Cm(8.3))
  else:
   for k,v in enumerate(([['1 Pa'],['1.5 Pa']][j] if i==0 else [['1–100 plots     ','101 or more'],['1–276 plots     ','277 or more']][j])):
    r=a.add_run(v);r.bold=True;r.font.size=Pt(10 if i==0 else 8);r.font.color.rgb=RGBColor.from_string('175375' if i==0 or k else 'AD4128')
p[38]._p.addprevious(tbl._tbl);p[38]._p.getparent().remove(p[38]._p)
para(41,'Grey lines indicate DN200 pipes with no contributing plots. Both maps use the same scale.','Notes')
p[43].runs[0].text='At the DN200 minimum gradient of 0.50%, 81.6% of sewer length serves 100 plots or fewer (up to 1.16 L/s). At 1.5 Pa, 92.6% serves fewer than the 277 plots needed to reach 3.63 L/s.'
p[43].runs[0].text=p[43].runs[0].text.replace('81.6% of sewer length','the 1 Pa screen shows that 81.6% of DN200 length')
for j in range(2):
 hd(44,'Contributing plots along a single sewer route at 1.5 Pa' if not j else 'Contributing plots at 1.5 Pa in Wadi al Mankas, Al Jibayyah and Bat',True)
 para(44,['Both distances start at the same upstream manhole. Blue marks the first 35 plots. The additional 242 plots shown in orange bring the total to 277. All coloured plots drain to the orange marker.','In Bat, 35 plots connect at the first manhole. The distance to the 35-plot threshold is therefore zero.'][j])
 for k in [1,2]:img(44,root/f'Simple_{j*2+k}.png',17.35)
 para(44,['The first manhole to reach the 277-plot threshold receives 281 plots on both routes.','The first manhole to reach the 277-plot threshold receives 279 plots on both routes.'][j]+' Several plots connect at the same manhole.','Notes')
p[44].paragraph_format.page_break_before=True
p[48].runs[0].text='Cases F use the greater of the 2031 peak flow and 1.5 L/s to calculate the tractive gradient. At 1.5 L/s, the Nama equation gives 0.456% at 1 Pa and 0.751% at 1.5 Pa. The corresponding DN200 design grades are 0.50% and 0.80%, respectively.'
hd(51,'Technical basis for the 1.5 L/s minimum design flow',True)
para(51,'Mara, Sleigh and Tayler (2001) use 1.5 L/s as the minimum daily peak flow for simplified sewerage. This approximates the peak discharge from one WC flush. Cases F test this assumption for Ibri.')
hd(51,'Minimum daily peak flow (p. 12)')
img(51,'working/ref12.png',16.4)
hd(51,'Selection of tractive tension (p. 17)')
img(51,'working/ref17a.png',13.0)
img(51,'working/ref17b.png',16.4)
img(51,'working/ref17c.png',6.8)
para(51,'The published gradients use Mara’s coefficients. The Ibri calculations use K = 0.0055 for flow in L/s, as specified in PAM-GUD-203.','Notes')
hd(51,'Application to initial flow (p. 18)')
img(51,'working/ref18.png',16.4)
call(51,'The 1.5 L/s floor affects the design gradient in cases F. Table 6 assesses every case at the actual 2031 peak flow.')
para(51,'D. Mara, A. Sleigh and K. Tayler (2001), PC-based Simplified Sewer Design, University of Leeds, §§2.1.1, 2.5 and 2.6.','Notes')
for ix,t in [(61,'The 2031 peak governs self-cleansing'),(62,'Proposed tractive tension of 1 Pa')]:hd(ix,t)
r=p[62].runs;tail=r[0].text.split('The submitted')[1]+r[1].text+r[2].text
r[0].text=r[0].text.split('The submitted')[0].strip()
r[1].text='';r[2].text=''
hd(63,'Submitted SC1–2056 concept')
call(63,'The submitted'+tail)
para(63,'Table 6 excludes the STP inlet pumping station from the scenario totals. The submitted concept total includes it.','Notes')
buf=io.BytesIO();d.save(buf)
with ZipFile(buf) as src,ZipFile(root/'Ibri_Technical_Note_Updated.docx','w') as dst:
 for item in src.infolist():dst.writestr(item,Path('qgis/Flow2031_Fills.png').read_bytes() if item.filename=='word/media/image3.png' else src.read(item))

