from pathlib import Path
from win32com.client import Dispatch
from zipfile import ZipFile
from lxml import etree as E
import pymupdf as m
w=Path('working').resolve()
d=Path('Route_details').resolve()
pdf=m.open('Mara_2001/PC_based_Simplified_Sewer_Design_2001.pdf')
src=d/'Ibri_SC1_Navigation.pptx';out=d/'Ibri_SC1_Mara_Reference.pptx'
def extract(name,index,rect=None,marks=[]):
 p=pdf[index]
 for box in marks:
  a=p.add_highlight_annot(m.Rect(box));a.set_colors(stroke=(1,.65,.48));a.update()
 p.get_pixmap(clip=m.Rect(rect) if rect else None,dpi=310).save(str(w/(name+'.png')))
extract('fullcover',0);extract('fulltitle',1)
extract('ref12',23,(65,302,535,406),[(316,321,526,334),(72,348,423,361)])
extract('ref17a',28,(65,152,431,176),[(72,157,386,171)])
extract('ref17b',28,(65,378,535,429),[(72,383,357,397),(73,411,338,425)])
extract('ref17c',28,(204,437,396,517),[(235,468,375,481),(235,482,375,495),(235,496,375,509)])
extract('ref18',29,(65,109,535,174),[(108,114,526,127),(108,127,459,141),(108,155,343,169)])
app=Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(src),True,False,False)
try:
 s=deck.Slides(10).Duplicate().Item(1)
 for i in range(s.Shapes.Count,17,-1):s.Shapes(i).Delete()
 s.Shapes('TextBox 3').TextFrame.TextRange.Text='Technical basis for the 1.5 L/s minimum design flow'
 def rgb(t):return int.from_bytes(bytes.fromhex(t),'little')
 def label(name,t,x,y,width,h,size=28,c='007B80',align=1):
  a=s.Shapes.AddTextbox(1,x,y,width,h);a.Name=name
  f=a.TextFrame;f.AutoSize=0;f.MarginLeft=f.MarginTop=f.MarginRight=f.MarginBottom=0;f.WordWrap=-1;f.VerticalAnchor=3
  r=f.TextRange;r.Text=t;r.Font.Name='Calibri';r.Font.Bold=-1;r.Font.Size=size;r.Font.Color.RGB=rgb(c);r.ParagraphFormat.Alignment=align
  if r.BoundHeight>h:print(name,r.BoundHeight)
  return a
 def pic(name,x,y,width,frame=False):
  o=s.Shapes.AddPicture(str(w/(name+'.png')),0,-1,x,y,-1,-1);o.LockAspectRatio=-1;o.Width=width;o.Name=name
  if frame:o.Line.Visible=-1;o.Line.ForeColor.RGB=rgb('BBCFD1');o.Line.Weight=1.5
  return o
 label('Publication title','PC-based Simplified Sewer Design',38,202,720,68,37,'264C51',2)
 pic('fullcover',36,300,345,True);pic('fulltitle',401,300,345,True)
 label('Authors','Mara, Sleigh and Tayler (2001)',35,800,710,52,26,'426368',2)
 label('Head12','Page 12     Minimum daily peak flow',790,157,1050,42)
 pic('ref12',790,201,997)
 label('Head17','Page 17     Choice of tractive tension',790,432,1050,42)
 pic('ref17a',790,477,660);pic('ref17b',790,541,749);pic('ref17c',1538,477,322)
 label('Head18','Page 18     Minimum flow for the gradient calculation',790,652,1065,43)
 pic('ref18',790,706,1058)
 o=label('Takeaway','Mara et al. recommend 1.5 L/s as the minimum peak design flow and identify 1 Pa as a suitable tractive tension for simplified sewerage.',46,885,1814,118,32,'FFFFFF',2)
 o.Fill.Solid();o.Fill.ForeColor.RGB=rgb('204750');o.TextFrame.MarginLeft=o.TextFrame.MarginRight=65
 for word in ['1.5 L/s','1 Pa']:
  t=o.TextFrame.TextRange;t.Characters(t.Text.index(word)+1,len(word)).Font.Color.RGB=rgb('FFD77D')
 for n,shapes in [(12,['Head12','ref12']),(17,['Head17','ref17a','ref17b','ref17c']),(18,['Head18','ref18'])]:
  group=s.Shapes.Range(shapes).Group();group.Name='Page '+str(n)
  s.TimeLine.MainSequence.AddEffect(group,10,0,1).Timing.Duration=.35
 s.TimeLine.MainSequence.AddEffect(o,10,0,1).Timing.Duration=.35
 for ob in s.NotesPage.Shapes:
  if ob.HasTextFrame and 'Sources' in ob.TextFrame.TextRange.Text:
   ob.TextFrame.TextRange.Text='Notes\rThe F cases apply the 1.5 L/s floor to initial peak flows below that value. The manual uses equation 2.25 for 1 Pa and equation 2.23 for higher tractive tensions. This is guidance for simplified sewerage.\r\rSources\rD. Mara, A. Sleigh and K. Tayler (2001), PC-based Simplified Sewer Design, University of Leeds, sections 2.1.1, 2.5 and 2.6, pp. 12, 17 and 18.'
 deck.SaveAs(str(out),24)
finally:deck.Saved=True;deck.Close()
deck=app.Presentations.Open(str(out),True,False,False)
try:
 s=deck.Slides(11)
 print(deck.Slides.Count,[(e.Shape.Name,e.Timing.TriggerType) for e in s.TimeLine.MainSequence])
 print([deck.Slides(i).TimeLine.MainSequence.Count for i in (4,5)],deck.Slides(21).Shapes('TextBox 3').TextFrame.TextRange.Text)
 s.Export(str(w/'maraview.png'),'PNG',1240,702)
finally:deck.Close()
with ZipFile(out) as z:assert E.fromstring(z.read('ppt/slides/slide10.xml')).find('.//{*}oMath') is not None
