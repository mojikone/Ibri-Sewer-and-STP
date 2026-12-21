from pathlib import Path
from win32com.client import Dispatch
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import pandas as pd
from copy import deepcopy
w=Path('working').resolve()
src=Path('Route_details/Ibri_SC1_1Pa.pptx').resolve()
out=src.with_name('Ibri_SC1_Timeline_Pills.pptx')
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
 amber='CC5B13';Y=584
 def dot(n,x,y,r,c):return box(n,x-r,y-r,2*r,2*r,c,9)
 def pill(n,x,h,c):
  a=box(n,x-59,Y+59-h,118,h,c,5)
  a.Adjustments._oleobj_.Invoke(0,0,4,0,1,0.5)
  return a
 def effect(o,typ,start,duration):
  e=s.TimeLine.MainSequence.AddEffect(o,typ,0,2)
  e.Timing.Duration=duration;e.Timing.TriggerDelayTime=start
  return e
 def beat(o,start):
  e=effect(o,59,start,.19)
  e.Behaviors(1).ScaleEffect.ByX=109;e.Behaviors(1).ScaleEffect.ByY=105;e.Timing.AutoReverse=-1
 def rate(n,x,y,v,c):
  a=text(n,f'{v:.2f}'+chr(13)+'L/s',x-58,y-55,116,110,40,c)
  a.TextFrame.TextRange.Paragraphs(2).Font.Size=25
  return a
 xs=[1754-200*j for j in range(9)]
 line('Timeline',154,Y,1754,Y,'B9CBCE',5)
 for i,(x,c,st) in enumerate([(427,teal,'Self-cleansing check'),(912,amber,'Design horizon'),(1316,'CDD7DB','Earlier steps')]):
  dot('Key '+str(i),x,218,13,c)
  text('Legend '+str(i),st,x+28,186,364,64,29,nav,True,1)
 for j,x in enumerate(xs):
  dot('Marker '+str(j),x,Y,19,'C9D5D9')
  text('Year '+str(years[j]),str(years[j]),x-95,661,190,64,40,teal if j==8 else grey)
 dot('Fixed 2031',154,Y,59,teal)
 text('Reference','1.16 L/s',56,324,196,75,44,teal)
 line('Reference guide',154,409,154,515,'71B5B4',3)
 for j,x in enumerate(xs[:-1]):
  start=1.2*j;v=rates[j];h=round(165*v);center=Y+59-h/2
  tag=str(years[j])
  a=pill('Active '+tag,x,h,amber)
  b=rate('Value '+tag,x,center,v,'FFFFFF')
  if j:
   fx(a,start,.26,True);fx(b,start+.16,.15)
  beat(a,start+.34)
  gr=pill('Grey '+tag,x,h,'E0E7E9')
  val=rate('Retained '+tag,x,center,v,nav)
  fx(gr,start+1.01,.19);fx(val,start+1.01,.19)
  fx(a,start+1.01,.19,exit=True);fx(b,start+1.01,.19,exit=True)
 h=round(165*rates[-1]);top=Y+118-h
 body=box('2031 vertical stem',95,top,118,Y-top,amber)
 cap=dot('2031 moving end',154,top,59,amber)
 base=dot('2031 colour change',154,Y,59,amber)
 for o in (body,base,cap):fx(o,9.6,.2)
 beat(base,9.87)
 e=effect(cap,120,10.32,.44)
 e.Behaviors(1).MotionEffect.Path=f'M 0 0 L 0 {(Y-top)/1080.125:.8f} E'
 e.Timing.Accelerate=0;e.Timing.Decelerate=0
 e=effect(body,22,10.32,.44);e.Exit=-1;e.EffectParameters.Direction=3;e.Timing.Duration=.44
 for o in (cap,base):fx(o,10.76,.24,exit=True)
 dot2=dot('Final teal circle',154,Y,59,teal);fx(dot2,10.76,.24)
 bg=box('Takeaway background',60,767,1788,152,nav)
 take=text('Takeaway','Regardless of the design horizon, the 2031 peak flow governs the self-cleansing assessment.',97,775,1714,136,36,'FFFFFF')
 r=take.TextFrame.TextRange;sub='2031 peak flow';r.Characters(r.Text.index(sub)+1,len(sub)).Font.Color.RGB=color('FFDC8A')
 fx(bg,11,.42);fx(take,11.08,.42)
 text('Basis','Peltier peak flow for 100 properties, with wastewater distributed equally across 71,396 plots.',64,951,1775,46,24,grey,False,1)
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
 seq=s.TimeLine.MainSequence
 assert all(e.Timing.TriggerType==2 for e in seq)
 print('effects',seq.Count)
 for year in [2071,2056,2031]:
  for o in s.Shapes:
   if o.Name.startswith(('Active ','Value ')):o.Visible=-int(o.Name.endswith(str(year)))
   if o.Name.startswith(('Grey ','Retained ')):o.Visible=-int(int(o.Name[-4:])>year)
   if o.Name.startswith('Takeaway'):o.Visible=-int(year==2031)
   if o.Name.startswith('2031 '):o.Visible=0
  s.Export(str(w/f'pills{year}.png'),'PNG',830,470)
finally:d.Saved=True;d.Close()
