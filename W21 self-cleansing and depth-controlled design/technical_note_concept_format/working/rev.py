from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from win32com.client import Dispatch
import re,sys
w=Path('working').resolve()
src=Path('Route_details/Ibri_SC1_Cumulative.pptx').resolve()
target=src.with_name('Ibri_SC1_Presentation.pptx')
with ZipFile(src) as z,ZipFile(w/'paired.pptx','w') as dest:
 k='ppt/slides/slide4.xml';rk='ppt/slides/_rels/slide4.xml.rels'
 x=E.fromstring(z.read(k));y=E.fromstring(z.read(k.replace('4','5')))
 rel=E.fromstring(z.read(rk));rel.append(next(a for a in E.fromstring(z.read(rk.replace('4','5'))) if a.get('Id')=='rId6'))
 for j,o in enumerate(list(y.find('.//{*}spTree'))[2:]):
  a=o.find('.//{*}cNvPr');n=a.get('name')
  if n in ['TextBox 3','Table 6','TextBox 7','TextBox 8','TextBox 9','Chart']:
   a.set('name','Ibri '+n);a.set('id',str(1200+j));x.find('.//{*}spTree').append(o)
 for inf in z.infolist():
  if inf.filename==k.replace('4','5'):dest.writestr(inf,E.tostring(y));continue
  if inf.filename==rk.replace('4','5'):
   rr=E.fromstring(z.read(inf));rr.remove(next(a for a in rr if a.get('Id')=='rId6'));dest.writestr(inf,E.tostring(rr));continue
  dest.writestr(inf,E.tostring(x if inf.filename==k else rel,encoding='UTF-8',xml_declaration=True) if inf.filename in [k,rk] else z.read(inf))
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(w/'paired.pptx'),True,False,False)
nav='204750';teal='007B80';blue='165B79';rust='AD472D';ink='29454C';white='FFFFFF';grey='758789'
def rgb(t):return int.from_bytes(bytes.fromhex(t),'little')
def place(o,x,y,width,h):
 o.Left=x;o.Top=y;o.Width=width;o.Height=h;return o
def style(o,sz,c=ink,b=False,align=1):
 f=o.TextFrame;f.AutoSize=0;f.WordWrap=-1
 f.MarginLeft=f.MarginRight=f.MarginTop=f.MarginBottom=0
 t=f.TextRange;t.Font.Name='Calibri';t.Font.Size=sz;t.Font.Bold=-int(b);t.Font.Color.RGB=rgb(c)
 t.ParagraphFormat.Alignment=align;t.ParagraphFormat.SpaceAfter=0;t.ParagraphFormat.SpaceBefore=0
 return o
def T(i):return s.Shapes('TextBox '+str(i))
def put(i,x,y,width,h,sz,c=ink,b=False,align=1):
 o=T(i) if isinstance(i,int) else i
 style(o,sz,c,b,align);place(o,x,y,width,h)
 return o
def hi(o,word,c=teal):
 t=o.TextFrame.TextRange;k=t.Text.find(word)
 if k>=0:
  a=t.Characters(k+1,len(word));a.Font.Bold=-1;a.Font.Color.RGB=rgb(c)
def bg(x,y,W,H,color,n='Background'):
 o=s.Shapes.AddShape(1,x,y,W,H);o.Fill.Solid();o.Fill.ForeColor.RGB=rgb(color);o.Line.Visible=0;o.Name=n;o.ZOrder(1);return o
def cap(o,c):
 o.Fill.Solid();o.Fill.ForeColor.RGB=rgb(c);f=o.TextFrame;f.VerticalAnchor=3;f.MarginLeft=f.MarginRight=27
def show(i,name):
 s.Export(str(w/(name+'.png')),'PNG',960,544)
def focus(o,words):
 for a in words:hi(o,a)
def make():
 global s
 s=d.Slides(2)
 for j,x in enumerate([60,976]):
  c=[teal,blue][j]
  bg(x,194,872,97,c,'Criterion header '+str(j))
  bg(x,291,872,550,['EDF6F5','EFF4F8'][j],'Criterion panel '+str(j))
  put(6+j*3,x+36,214,804,69,42,white,True)
  put(7+j*3,x+36,335,801,124,76 if j==0 else 54,c,True)
  o=put(8+j*3,x+36,465,798,198,33,ink)
  focus(o,['2031 peak flow','1 Pa and 1.5 Pa'])
 put(12,1012,675,799,108,26,ink)
 focus(T(12),['Sₘᵢₙ','τ','Q'])
 s=d.Slides(3);s.Shapes('Picture 9').Delete()
 mp=s.Shapes('Picture 7');mp.LockAspectRatio=-1;mp.Width=988;mp.Left=39;mp.Top=394
 def block(name,x,y,W,h,label,value,active=False):
  o=s.Shapes.AddShape(1,x,y,W,h);o.Name=name;o.Fill.Solid();o.Fill.ForeColor.RGB=rgb(teal if active else 'EDF5F5');o.Line.Visible=0
  f=o.TextFrame;f.TextRange.Text=label+'\r'+value;style(o,24,white if active else ink,False,2);f.VerticalAnchor=3
  r=f.TextRange.Paragraphs(2);r.Font.Size=29;r.Font.Bold=-1;r.Font.Color.RGB=rgb(white if active else nav)
  return o
 nodes=[block('Population',153,180,280,98,'2031 population','133,121'),block('Wastewater rate',503,180,315,98,'Wastewater rate','171 L/person/day'),block('Total wastewater flow',888,180,354,98,'Total wastewater flow','22,764 m³/day'),block('Total plots',888,303,354,94,'Total plots','71,396'),block('Average flow per plot',1340,221,413,134,'Average flow per plot','319 L/day\r0.00369 L/s',True)]
 nodes[-1].TextFrame.TextRange.Paragraphs(3).Font.Bold=-1;nodes[-1].TextFrame.TextRange.Paragraphs(3).Font.Size=29
 for i,(a,b) in enumerate([(0,1),(1,2),(2,4),(3,4)]):
  l=s.Shapes.AddConnector(1,0,0,10,10);l.Name='Flow connector '+str(i)
  l.ConnectorFormat.BeginConnect(nodes[a],4);l.ConnectorFormat.EndConnect(nodes[b],2)
  l.Line.ForeColor.RGB=rgb(teal);l.Line.Weight=3;l.Line.EndArrowheadStyle=2
 t=T(11).TextFrame.TextRange.Text
 desc,foot=re.split('-{6,}',t)
 T(11).TextFrame.TextRange.Text=desc.strip()
 put(10,1090,480,765,92,49,teal,True)
 put(11,1090,605,716,225,32,ink)
 focus(T(11),['1.11','4.26','319 L/day'])
 o=s.Shapes.AddTextbox(1,1090,850,730,115);o.TextFrame.TextRange.Text=foot.strip()
 put(o,1090,857,720,117,26,nav);o.TextFrame.TextRange.Font.Italic=0
 focus(o,['71,396','16,752','54,644'])
 bg(1090,829,700,2,'99C5C4')
 s=d.Slides(4)
 def I(v):return s.Shapes('Ibri '+str(v))
 old=[T(6),s.Shapes('Table 7'),T(12)]
 new=[I('TextBox 3'),I('Table 6'),I('TextBox 9')]
 put(old[0],57,180,1038,53,33,teal,True)
 put(new[0],57,180,1055,53,29,teal,True)
 old[1].Top=250;old[1].Left=55
 new[1].Top=250;new[1].Left=55;new[1].Width=1055
 for row in new[1].Table.Rows:row.Height=54
 for row in old[1].Table.Rows:row.Height=81
 for v in [old[2],new[2]]:put(v,57,925,1064,80,22,ink)
 put(I('TextBox 7'),1145,599,726,79,27,nav,True)
 place(I('Chart'),1150,669,692,215)
 I('TextBox 8').TextFrame.TextRange.Text=I('TextBox 8').TextFrame.TextRange.Text.replace('1. 16','1.16')
 put(I('TextBox 8'),1155,907,692,108,24,ink)
 for j,y in enumerate([186,411]):
  for t in range(2):
   v=T(8+j*2+t)
   v2=v.Duplicate().Item(1);v2.Name='Second state '+v.Name
   for k,o in enumerate([v,v2]):
    active=j==k
    put(o,1155,y+60*t,704,105 if t else 59,27 if t else 38,(ink if t else teal) if active else '829395',not t)
    if t and active:focus(o,['3.40 L/s','0.51%','3.63 L/s','0.50%'])
   old.append(v);new.append(v2)
 bg(1155,578,691,2,'C5D4D6')
 notes=s.NotesPage.Shapes
 for o in notes:
  if o.HasTextFrame and 'Sources' in o.TextFrame.TextRange.Text:o.TextFrame.TextRange.Text+='\rIbri technical note, Tables 2 and 3. Peltier applies through 100 plots and Merrimack above 100.'
 for v in new:
  v.ZOrder(0)
  if not v.HasTable:
   v.Fill.Solid();v.Fill.ForeColor.RGB=rgb(white)
 seq=s.TimeLine.MainSequence
 for i,o in enumerate(old+new):
  e=seq.AddEffect(o,10,0,1 if i==0 else 2)
  if i<len(old):e.Exit=-1
  e.Timing.Duration=.28;e.Timing.TriggerDelayTime=0 if i<len(old) else .28
 print('animation',seq.Count,flush=True)
 s=d.Slides(6)
 cap(put(18,58,876,1792,122,31,nav,True,2),'EDF6F5')
 for i in [11,12]:
  s=d.Slides(i)
  if i==11:
   cap(put(10,47,853,1805,139,29,ink),'EDF6F5');focus(T(10),['Cases F','1.5 L/s'])
  else:
   cap(put(8,51,822,1801,163,30,ink),'EDF6F5');focus(T(8),['1,080','1,848','27 and 28','31.7%','19.2%'])
 s=d.Slides(13)
 for j,x in enumerate([55,973]):
  color=[teal,blue][j]
  bg(x,201,877,128,color);bg(x,329,877,450,['EFF7F6','EFF4F8'][j])
  o=put(6+3*j,x+21,204,835,120,42,white,True,2);o.TextFrame.VerticalAnchor=3
  v=put(7+3*j,x+39,371,799,195,32,ink)
  u=put(8+3*j,x+39,595,799,170,31,ink)
  for ob in [u,v]:
   for needle in ['2031 peak flow','cannot establish','Estimate saturation','0.50%','3.0 m/s','0.75%']:hi(ob,needle,color)
  bg(x+38,563,799,2,'C1D4D6').ZOrder(0)
 T(12).TextFrame.TextRange.Text=T(12).TextFrame.TextRange.Text.replace("total, comprising","total,\rcomprising")
 o=put(12,55,821,1795,155,34,white,True,2);cap(o,nav);hi(o,'24 stations in total','FFD77D')
 for i in range(14,22):
  s=d.Slides(i)
  for j,x in enumerate([43,972]):
   c=[blue,rust][j]
   bg(x,208,895,95,['EAF2F7','FBEEE9'][j]);bg(x,303,895,5,c)
   put(6+5*j,x+19,236,239,62,30,c,True)
   put(7+5*j,x+250,221,395,79,47,c,True,2)
   put(10+5*j,x,849,895,70,28,nav,True,2)
  put(16,45,947,1815,60,23,ink,False,2)
 s=d.Slides(22)
 bg(1255,237,600,604,'EDF6F5')
 for j in [19,21,22]:
  o=T(j);hi(o,o.TextFrame.TextRange.Text.split(' ')[0])
 d.Slides(5).Delete()
 d.SaveAs(str(target),24)
 for i in [2,3,5,10,11,12,13,21]:
  s=d.Slides(i);show(i,'rev'+str(i))
  for o in s.Shapes:
   if o.HasTextFrame and o.TextFrame.HasText and o.Top>155 and o.TextFrame.TextRange.BoundHeight>o.Height+2:print(i,o.Name,'overflow',o.TextFrame.TextRange.BoundHeight,o.Height)
 s=d.Slides(4)
 show(4,'edit4')
 for o in new:o.Visible=0
 show(4,'state1')
 for o in new:o.Visible=-1
 for o in old:o.Visible=0
 show(4,'state2')
try:make()
finally:d.Saved=True;d.Close()
