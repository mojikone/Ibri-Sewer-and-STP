from pathlib import Path
from win32com.client import Dispatch
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import pandas as pd
from copy import deepcopy
w=Path('working').resolve()
src=Path('Route_details/Ibri_SC1_1Pa.pptx').resolve()
out=src.with_name('Ibri_SC1_Timeline.pptx')
sums=pd.read_csv(next(Path('../..').glob('W20*/results/loads/settlement_flows.csv'))).groupby('year').pop_used.sum()
years=list(range(2071,2030,-5))
q=[sums[y]*171*100/71396/86400 for y in years]
rates=[v*min(5,1.5+1/v**.5) for v in q]
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(src),True,False,False)
teal='007A7E';nav='244B54';blue='1B5975';grey='516972'
def color(t):return int.from_bytes(bytes.fromhex(t),'little')
def box(n,x,y,width,h,col,typ=1):
 o=s.Shapes.AddShape(typ,x,y,width,h);o.Name=n;o.Fill.Solid();o.Fill.ForeColor.RGB=color(col);o.Line.Visible=0
 return o
def text(n,t,x,y,width,h,size,c=nav,b=True,align=2):
 o=s.Shapes.AddTextbox(1,x,y,width,h);o.Name=n
 f=o.TextFrame;f.AutoSize=0;f.WordWrap=-1;f.MarginLeft=f.MarginRight=f.MarginTop=f.MarginBottom=0;f.VerticalAnchor=3
 r=f.TextRange;r.Text=t;r.Font.Name='Calibri';r.Font.Size=size;r.Font.Color.RGB=color(c);r.Font.Bold=-int(b);r.ParagraphFormat.Alignment=align
 if r.BoundHeight>h+1:print('wrap',n,r.BoundHeight)
 return o
def fx(o,delay,dur=.33,wipe=False,exit=False):
 e=s.TimeLine.MainSequence.AddEffect(o,22 if wipe else 10,0,2)
 if wipe:e.EffectParameters.Direction=1
 if exit:e.Exit=-1
 e.Timing.Duration=dur;e.Timing.TriggerDelayTime=delay
def line(n,x,y,x2,y2,c,weight=2):
 o=s.Shapes.AddLine(x,y,x2,y2);o.Name=n;o.Line.ForeColor.RGB=color(c);o.Line.Weight=weight;return o
try:
 s=d.Slides(21).Duplicate().Item(1);s.MoveTo(21)
 for o in list(s.Shapes)[::-1]:
  if 155<o.Top<1020:o.Delete()
 s.Shapes('TextBox 3').TextFrame.TextRange.Text='PEAK FLOW FROM 100 PROPERTIES'
 s.Name='2031 self-cleansing reference'
 s.SlideShowTransition.AdvanceOnTime=0;s.SlideShowTransition.AdvanceOnClick=-1
 text('Measure','Peak flow (L/s)',62,181,460,66,38,nav,True,1)
 text('Direction','Design horizon in five-year steps',548,189,554,53,28,grey,False)
 ar=line('Time direction',1115,217,1458,217,'79A5AD',3);ar.Line.EndArrowheadStyle=2
 box('Reference background',1613,178,241,626,'E4F4F1')
 text('Fixed label','FIXED CHECK',1614,204,240,50,24,teal)
 base=705;factor=189
 xs=[155+197.3*j for j in range(9)]
 refy=base-rates[-1]*factor
 line('Flow axis',62,base,1830,base,'A5BABF',2)
 for j,(x,y) in enumerate(zip(xs,years)):
  text('Year '+str(y),str(y),x-87,719,174,66,37,teal if j==8 else nav)
  h=rates[j]*factor
  bar=box('Flow '+str(y),x-52,base-h,104,h,teal if j==8 else '7DA9BB')
  val=text('Rate '+str(y),f'{rates[j]:.2f}',x-92,base-h-74,184,64,46 if j==8 else 39,teal if j==8 else blue)
  if 0<j<8:
   fx(bar,j*1.22,.52,True);fx(val,j*1.22+.25,.28)
  if j<8:
   mark=box('Current year '+str(y),x-53,789,106,7,'D98B25')
   if j:fx(mark,j*1.22,.14)
   fx(mark,(j+1)*1.22,.14,False,True)
 ref=line('2031 reference',61,refy,1789,refy,teal,2.4);ref.Line.DashStyle=4
 fx(box('Arrive at 2031',xs[-1]-53,789,106,7,'D98B25'),8*1.22,.15)
 bg=box('Takeaway background',60,835,1794,108,nav)
 t=text('Takeaway','The self-cleansing check uses the 2031 peak of 1.16 L/s for every design horizon.',84,841,1746,96,38,'FFFFFF')
 r=t.TextFrame.TextRange;sub='2031 peak of 1.16 L/s';r.Characters(r.Text.index(sub)+1,len(sub)).Font.Color.RGB=color('FFDC8A')
 text('Basis','Peltier peak flow for 100 properties, with wastewater distributed equally across 71,396 plots.',64,959,1775,46,24,grey,False,1)
 for o in s.NotesPage.Shapes:
  if o.HasTextFrame and 'Sources' in o.TextFrame.TextRange.Text:
   o.TextFrame.TextRange.Text='The highlighted 2031 value stays fixed. The chart runs automatically from 2071 to 2031. The 2056 SC1 capacity case is one of these horizons.\r\rSources\rIbri technical note, Sections 1 and 3. SC1 settlement forecasts, settlement_flows.csv, total pop_used by year. Equal allocation at 171 L/person/day over 71,396 plots. For 100 properties, apply Peltier to the average flow in L/s before rounding. No minimum flow floor applies.'
 d.SaveAs(str(w/'timeline_stage.pptx'),24)
finally:d.Saved=True;d.Close()
# Keep every prior slide and its relationships intact, insert the new slide by ID.
def xml(a):return E.tostring(a,encoding='UTF-8',xml_declaration=True,standalone=True)
with ZipFile(src) as old,ZipFile(w/'timeline_stage.pptx') as new,ZipFile(out,'w',ZIP_DEFLATED) as dst:
 files={}
 for part in ['slides/slide','notesSlides/notesSlide']:
  a='ppt/'+part+'21.xml';b=a.replace('21.xml','23.xml')
  files[b]=new.read(a)
  a=a.replace('/'+part.split('/')[1]+'21.xml','/_rels/'+part.split('/')[1]+'21.xml.rels')
  files[a.replace('21.xml','23.xml')]=new.read(a).replace(b'Slide21.xml',b'Slide23.xml').replace(b'slide21.xml',b'slide23.xml')
 k='ppt/presentation.xml';root=E.fromstring(old.read(k));lst=root.find('{*}sldIdLst')
 obj=deepcopy(lst[20]);obj.set('id','901');obj.set('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id','rIdTimeline');lst.insert(20,obj)
 for a in root.xpath('//*[local-name()="sldId" and @id="538"]'):
  if a.getparent()!=lst:
   tmp=deepcopy(a);tmp.set('id','901');a.addprevious(tmp)
 files[k]=xml(root)
 k='ppt/_rels/presentation.xml.rels';root=E.fromstring(old.read(k));obj=deepcopy(next(x for x in root if x.get('Target')=='slides/slide21.xml'));obj.set('Id','rIdTimeline');obj.set('Target','slides/slide23.xml');root.append(obj);files[k]=xml(root)
 k='[Content_Types].xml';root=E.fromstring(old.read(k))
 for a in list(root):
  if a.get('PartName','').endswith(('slide21.xml','notesSlide21.xml')):
   obj=deepcopy(a);obj.set('PartName',a.get('PartName').replace('21.xml','23.xml'));root.append(obj)
 files[k]=xml(root)
 for item in old.infolist():
  if item.filename not in files:dst.writestr(item,old.read(item))
 for k,v in files.items():dst.writestr(k,v)
with ZipFile(src) as old,ZipFile(out) as result:
 assert all(old.read(k)==result.read(k) for k in old.namelist() if k.startswith('ppt/slides/'))
 print(result.read('ppt/slides/_rels/slide23.xml.rels')[:700])
d=app.Presentations.Open(str(out),True,False,False)
try:
 print(d.Slides.Count)
 s=d.Slides(21);print(s.Shapes('TextBox 3').TextFrame.TextRange.Text)
 print([(e.Shape.Name,e.Timing.TriggerType,round(e.Timing.TriggerDelayTime,2)) for e in s.TimeLine.MainSequence])
 for o in s.Shapes:
  if o.Name.startswith('Current year'):o.Visible=0
 s.Export(str(w/'tlend.png'),'PNG',1050,595)
 for e in s.TimeLine.MainSequence:
  if not e.Exit:e.Shape.Visible=0
 s.Shapes('Current year 2071').Visible=-1
 s.Export(str(w/'tlstart.png'),'PNG',850,481)
finally:d.Saved=True;d.Close()
