from pathlib import Path
from zipfile import ZipFile
from win32com.client import Dispatch
from lxml import etree as E
w=Path('working').resolve()
img=w/'SC1_2056.png'
img.write_bytes(ZipFile('Ibri_Station_Maps.docx').read('word/media/image11.png'))
src=Path('Ibri_Self_Cleansing_Icons.pptx').resolve()
out=src.with_name('Ibri_Self_Cleansing_SC1_2056.pptx')
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(src),True,False,False)
try:
 s=d.Slides(17).Duplicate().Item(1)
 for i in range(s.Shapes.Count,17,-1):s.Shapes(i).Delete()
 s.Shapes('TextBox 3').TextFrame.TextRange.Text='SC1 2056 WASTEWATER NETWORK'
 s.Shapes.AddPicture(str(img),0,-1,42,164,1201,840)
 def label(y,t,sz,b=False):
  o=s.Shapes.AddTextbox(1,1290,y,578,90)
  r=o.TextFrame.TextRange;r.Text=t;r.Font.Name='Calibri';r.Font.Size=sz;r.Font.Bold=-int(b);r.Font.Color.RGB=0x585230 if not b else 0x797800
 label(293,'Submitted concept design',35,True)
 label(380,'24 stations',62,True)
 label(535,'14 pumping stations',32)
 label(604,'9 lift stations',32)
 label(673,'1 STP inlet pumping station',32)
 label(908,'Concept Design Report, Figure 7-9',23)
 for o in s.NotesPage.Shapes:
  if o.HasTextFrame and 'Sources' in o.TextFrame.TextRange.Text:o.TextFrame.TextRange.Text='Sources\rIbri Concept Design Report, Figure 7-9 and Sections 7.4 and 7.5.2.'
 d.SaveAs(str(out),24)
finally:d.Saved=True;d.Close()
d=app.Presentations.Open(str(out),True,False,False)
try:
 assert d.Slides.Count==18
 d.Slides(18).Export(str(w/'finalsc1.png'),'PNG',940,532)
finally:d.Close()
a,b=ZipFile(src),ZipFile(out)
for i in range(1,18):
 k=f'ppt/slides/slide{i}.xml'
 assert E.fromstring(a.read(k)).xpath('//*[local-name()="t"]/text()')==E.fromstring(b.read(k)).xpath('//*[local-name()="t"]/text()'),i
