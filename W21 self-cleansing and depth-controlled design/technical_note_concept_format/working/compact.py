from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from pathlib import Path
from copy import deepcopy as cp
import re
d=Path('Route_details').resolve()
w=Path('working').resolve()
src=d/'Ibri_SC1_Timeline_Pills.pptx'
z=ZipFile(src)
def read(k):return E.fromstring(z.read(k))
rel={a.get('Id'):a.get('Target') for a in read('ppt/_rels/presentation.xml.rels')}
keys={i:'ppt/'+rel[list(el.attrib.values())[-1]] for i,el in enumerate(read('ppt/presentation.xml').find('{*}sldIdLst'),1)}
def shapes(i):return list(read(keys[i]).find('.//{*}spTree'))[2:]
def name(a):return a.find('.//{*}cNvPr').get('name')
from win32com.client import Dispatch
import uuid
out=d/'Ibri_SC1_Seven_Slides.pptx'
changes={}
def relpath(k):return k.replace('slides/','slides/_rels/')+'.rels'
def enc(el):return E.tostring(el,encoding='UTF-8',xml_declaration=True,standalone=True)
def header(a):return name(a) in ['Rounded Rectangle 1','TextBox 2','TextBox 3','Connector 4','Picture 5','TextBox 20','Graphic 30'] or name(a).startswith('Section ')
for target,sources in [(21,[2]),(4,[3,5,6]),(10,[11]),(12,list(range(13,21)))]:
 root=read(keys[target]);tree=root.find('.//{*}spTree');rel=read(relpath(keys[target]))
 for i in sources:
  items=[a for a in shapes(i) if not header(a) and name(a)!='Nama PAM-GUD-203, p. 27']
  ids={a.get('id'):str(20000+i*1000+j) for j,a in enumerate(v for o in items for v in o.findall('.//{*}cNvPr'))}
  other={r.get('Id'):r for r in read(relpath(keys[i]))}
  for j,a in enumerate(items):
   b=a.find('.//{*}cNvPr');b.set('name',f'Layer{i}_{j}_'+b.get('name'))
   for c in a.findall('.//{*}cNvPr'):c.set('id',ids[c.get('id')])
   for typ in ['stCxn','endCxn']:
    for c in a.findall('.//{*}'+typ):c.set('id',ids[c.get('id')])
   for c in a.findall('.//{*}creationId'):
    if c.get('id'):c.set('id','{'+str(uuid.uuid4()).upper()+'}')
   for el in a.iter():
    for attr,v in el.attrib.items():
     if 'relationships}' in attr and v in other:
      r=cp(other[v]);new=f'rId_{i}_{v}'
      r.set('Id',new)
      if not any(e.get('Id')==new for e in rel):rel.append(r)
      el.set(attr,new)
   tree.append(a)
 if target==21:
  src2={name(o):o for o in shapes(2) if header(o)}
  for a in list(tree)[2:]:
   if header(a) and name(a) not in ['Graphic 30','TextBox 3','TextBox 20']:
    tree.replace(a,cp(src2[name(a)]))
  for a in rel:
   if a.get('Id') in ['rId4','rId5']:
    a.set('Target',next(v.get('Target') for v in read(relpath(keys[2])) if v.get('Id')==a.get('Id')))
 if target==12:
  for a in list(tree)[2:]:
   if name(a)=='TextBox 2':a.find('.//{*}t').text='STATION MAPS'
   if name(a).startswith('Section '):
    b=next(v for v in shapes(13) if name(v)==name(a));tree.replace(a,b)
  for a in rel:
   if a.get('Id') in ['rId4','rId5']:
    a.set('Target',next(v.get('Target') for v in read(relpath(keys[13])) if v.get('Id')==a.get('Id')))
 changes[keys[target]]=enc(root);changes[relpath(keys[target])]=enc(rel)
with ZipFile(w/'combine.pptx','w') as dst:
 for item in z.infolist():dst.writestr(item,changes.get(item.filename,z.read(item)))
app=Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(w/'combine.pptx'),True,False,False)
def get(n):return s.Shapes(n)
def title(t):
 o=get('TextBox 3');o.TextFrame.TextRange.Text=t
def page(i,label):
 prefix=f'Layer{i}_'
 stack=[o for o in s.Shapes if o.Name.startswith(prefix)]
 bg=s.Shapes.AddShape(1,5,152,1898,880);bg.Name='Canvas '+str(i);bg.Fill.Solid();bg.Fill.ForeColor.RGB=16777215;bg.Line.Visible=0
 for o in stack:o.ZOrder(0)
 a=s.Shapes.Range([bg.Name]+[o.Name for o in stack]).Group();a.Name=label
 return a
def fade(o,ex=True,index=-1,auto=False):
 e=s.TimeLine.MainSequence.AddEffect(o,10,0,2 if auto else 1,index)
 if ex:e.Exit=-1
 e.Timing.Duration=.32
 return e
def notes(t):
 for o in s.NotesPage.Shapes:
  if o.HasTextFrame and 'Sources' in o.TextFrame.TextRange.Text:o.TextFrame.TextRange.Text=t
def preview(n):s.Export(str(w/f'compact{n}.png'),'PNG',910,515)
try:
 s=deck.Slides(21)
 title('SELF-CLEANSING CRITERIA AND THE 2031 PEAK FLOW')
 a=page(2,'Design criteria')
 # The opening frame must disappear before the automatic timeline starts.
 fade(a,True,1)
 notes('The 2031 peak governs the self-cleansing check. The SC1 pilot uses 2056 for capacity. Click once to compare peak flows for 100 properties in five-year steps.\r\rSources\rNama PAM-GUD-203 Rev. 01, §4.2.2.1. Haya AM-ENG-WMD-03 Rev. 03, §§5.3 and 6.5.3.2. SC1 population forecasts at 171 L/person/day across 71,396 plots, applying Peltier to 100 properties.')
 s=deck.Slides(4)
 title('2031 PLOT FLOWS AND MINIMUM DN200 GRADIENTS')
 get('Ibri TextBox 8').TextFrame.TextRange.Text='100 plots give 1.16 L/s at the 2031 peak. The first passing counts are 101 plots at 1 Pa (1.50 L/s) and 277 at 1.5 Pa (3.63 L/s).'
 get('Ibri TextBox 8').TextFrame.TextRange.Font.Size=23
 maps=page(5,'DN200 network screening')
 route=next(o for o in s.Shapes if o.Name.startswith('Layer6_'))
 route.LockAspectRatio=-1;route.Width=1530;route.Left=(1908-route.Width)/2;route.Top=157
 route=page(6,'Ibri 35 and 277 plots')
 initial=page(3,'Wastewater allocation')
 fade(initial,True,1);fade(maps,False);fade(route,False)
 notes('Compare the existing and proposed plots, Haya Table 8, the Ibri peak flows and the network screening maps. Each new view appears on click. The final map shows one Ibri route. Blue marks the first 35 plots. Orange adds 242 to reach 277. Several plots connect at a single manhole.\rCumulative distances to the 35-plot and 277-plot thresholds respectively are 365 m and 1,543 m in Ibri, 398 m and 1,417 m in Ad Dariz, 354 m and 991 m in Wadi al Mankas and Al Jibayyah, and 0 m and 1,156 m in Bat.\r\rSources\rHaya (2016), Table 8, p. 25. Ibri technical note, Tables 1–3 and Map A1. Peltier applies through 100 plots and Merrimack above 100.')
 s=deck.Slides(10)
 title('MINIMUM DESIGN FLOW AND THE 16 SC1 SCENARIOS')
 a=page(11,'Mara design basis')
 fade(a)
 notes('The 1.5 L/s minimum is an assumption from simplified sewerage. Cases F apply it to the design gradient only. The compliance comparison uses the actual 2031 peak. Click for the full gradient ladders and flow bands.\r\rSources\rMara, Sleigh and Tayler (2001), PC-based Simplified Sewer Design, University of Leeds, pp. 12, 17 and 18. Nama PAM-GUD-203, Rev. 01, §4.2.2.1. Ibri technical note, Tables 4–5.')
 s=deck.Slides(12)
 title('STATION COUNTS AND THE 2031 SELF-CLEANSING CHECK')
 overlays=[]
 for i in range(13,21):
  a=page(i,'Station pair '+str(i-12));overlays.append(a);fade(a,False)
 # Put the results over the map stack in edit view, then fade them together on the first click.
 front=[o for o in s.Shapes if o.Name in ['TextBox 6','TextBox 7','TextBox 8','Chart']]
 bg=s.Shapes.AddShape(1,5,152,1898,880);bg.Name='Results background';bg.Fill.Solid();bg.Fill.ForeColor.RGB=16777215;bg.Line.Visible=0
 for o in front:o.ZOrder(0)
 for o in [bg]+front:fade(o,True,2,True)
 notes('Click through the station maps from 4% to 0.50%, followed by the minimum flow cases. Each pair shows 1 Pa on the left and 1.5 Pa on the right. Totals exclude the STP inlet. The percentages use gravity length satisfying velocity or tractive tension at the actual 2031 peak.\r\rSources\rIbri technical note, Figure 1, Table 6 and Maps A2–A4.')
 for i in range(23,0,-1):
  if i not in [1,21,4,10,12,22,23]:deck.Slides(i).Delete()
 deck.Slides(5).MoveTo(2)
 deck.SaveAs(str(out),24)
finally:deck.Saved=True;deck.Close()

