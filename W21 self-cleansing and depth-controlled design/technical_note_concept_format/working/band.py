from pathlib import Path
from win32com.client import Dispatch
from zipfile import ZipFile
from lxml import etree as E
w=Path('working').resolve()
src=Path('Route_details/Ibri_SC1_Mara.pptx').resolve()
out=src.with_name('Ibri_SC1_Thresholds.pptx')
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(src),True,False,False)
def rgb(h):return int.from_bytes(bytes.fromhex(h),'little')
try:
 s=d.Slides(4);seq=s.TimeLine.MainSequence;o=s.Shapes('Ibri Table 6');t=o.Table
 def val(r,c):return t.Cell(r,c).Shape.TextFrame.TextRange
 assert val(2,1).Text=='1' and val(2,2).Text=='0.00'
 val(2,2).Text='0.00369'
 for k,(r,c,col,edge,v) in enumerate([(10,6,'33A2E5','00689C','0.51%'),(12,7,'FFAB33','B65C00','0.50%')]):
  assert val(r,c).Text==v
  cell=t.Cell(r,c).Shape
  x=cell.Left;y=cell.Top;ww=cell.Width;hh=cell.Height
  print(x,y,ww,hh)
  for j,(a,b,dx,dy) in enumerate([(o.Left,y,x+ww-o.Left,hh),(x,o.Top,ww,y+hh-o.Top),(x+2,y+2,ww-4,hh-4)]):
   sh=s.Shapes.AddShape(1,a,b,dx,dy)
   sh.Name=['100 plots','277 plots'][k]+' '+['row','column','intersection'][j]
   if j<2:
    sh.Line.Visible=0;sh.Fill.Solid();sh.Fill.ForeColor.RGB=rgb(col);sh.Fill.Transparency=.74
   else:
    sh.Fill.Visible=0;sh.Line.ForeColor.RGB=rgb(edge);sh.Line.Weight=3.2
   e=seq.AddEffect(sh,22 if j<2 else 10,0,1 if not k and not j else 2)
   if j<2:e.EffectParameters.Direction=[2,3][j]
   e.Timing.Duration=.65 if j<2 else .18
   e.Timing.TriggerDelayTime=k*.95+(.65 if j==2 else 0)
 d.Slides(12).MoveTo(20)
 d.SaveAs(str(out),24)
finally:d.Saved=True;d.Close()
d=app.Presentations.Open(str(out),True,False,False)
try:
 s=d.Slides(4);seq=s.TimeLine.MainSequence
 print([(e.Shape.Name,e.Timing.TriggerType,round(e.Timing.TriggerDelayTime,2)) for e in list(seq)[16:]])
 print([d.Slides(i).Shapes('TextBox 3').TextFrame.TextRange.Text for i in [12,20,21]])
 assert s.Shapes('Ibri Table 6').Table.Cell(2,2).Shape.TextFrame.TextRange.Text=='0.00369'
 assert d.Slides(5).TimeLine.MainSequence.Count==5
 for e in seq:e.Shape.Visible=0 if e.Exit else -1
 s.Export(str(w/'bands.png'),'PNG',1060,600)
 for e in list(seq)[16:]:e.Shape.Visible=0
 s.Export(str(w/'beforebands.png'),'PNG',620,351)
finally:d.Saved=True;d.Close()
z=ZipFile(out)
assert E.fromstring(z.read('ppt/slides/slide10.xml')).find('.//{*}oMath') is not None
x=E.fromstring(z.read('ppt/slides/slide4.xml'))
print(x.xpath('//*[local-name()="animEffect"]/@filter')[-6:])
