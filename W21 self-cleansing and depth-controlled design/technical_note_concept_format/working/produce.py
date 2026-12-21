from pathlib import Path
from win32com.client import Dispatch
import json,math,traceback
from PIL import Image
w=Path('working/motion').resolve()
src=Path('Route_details/Ibri_SC1_1Pa.pptx').resolve()
out=src.with_name('Ibri_SC1_Visual_Guide.pptx')
app=Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(src),True,False,False)
W=deck.PageSetup.SlideWidth;H=deck.PageSetup.SlideHeight
nav='244B54';teal='00777D';blue='165B79';rust='AB4129';gold='EC9C28';grey='51666B'
def rgb(v):return int.from_bytes(bytes.fromhex(v),'little')
def get(i):return s.Shapes('TextBox '+str(i) if type(i)==int else i)
def label(n,t,x,y,width,h,size=30,c=nav,b=True,align=1):
 o=s.Shapes.AddTextbox(1,x,y,width,h);o.Name=n
 f=o.TextFrame;f.AutoSize=0;f.MarginLeft=f.MarginTop=f.MarginRight=f.MarginBottom=0;f.VerticalAnchor=3;f.WordWrap=-1
 r=f.TextRange;r.Text=t;r.Font.Name='Calibri';r.Font.Bold=-int(b);r.Font.Color.RGB=rgb(c);r.Font.Size=size;r.ParagraphFormat.Alignment=align
 if r.BoundHeight>h+3:print('wrap',n,r.BoundHeight,h)
 return o
def shape(n,x,y,width,h,c,k=1):
 o=s.Shapes.AddShape(k,x,y,width,h);o.Name=n;o.Line.Visible=0;o.Fill.Solid();o.Fill.ForeColor.RGB=rgb(c);return o
def dot(n,x,y,r,c):
 return shape(n,x-r,y-r,r*2,r*2,c,9)
def ln(n,x,y,X,Y,c,width=3,arrow=False):
 o=s.Shapes.AddLine(x,y,X,Y);o.Name=n;o.Line.ForeColor.RGB=rgb(c);o.Line.Weight=width
 if arrow:o.Line.EndArrowheadStyle=2
 return o
def pic(n,x,y,width,h):
 o=s.Shapes.AddPicture(str(w/(n+'.png')),0,-1,x,y,width,h);o.Name=n;return o
def effect(o,tr=2,dur=.36,delay=0,kind=10,exit=False,index=-1):
 seq=s.TimeLine.MainSequence
 e=seq.AddEffect(o,kind,0,tr,index)
 if kind==22:e.EffectParameters.Direction=2
 if exit:e.Exit=-1
 e.Timing.Duration=dur;e.Timing.TriggerDelayTime=delay
 return e
def move(o,points,dur,delay=0,tr=2):
 e=effect(o,tr,dur,delay,120)
 x0,y0=points[0]
 e.Behaviors(1).MotionEffect.Path='M 0 0 '+''.join('L %.8f %.8f '%((x-x0)/W,(y-y0)/H) for x,y in points[1:])+'E'
 e.Timing.Accelerate=0;e.Timing.Decelerate=0
 return e
def note(t):
 for ob in s.NotesPage.Shapes:
  if ob.HasTextFrame and 'Sources' in ob.TextFrame.TextRange.Text:
   ob.TextFrame.TextRange.Text=t
def group(n,os):
 a=s.Shapes.Range([o.Name for o in os]).Group();a.Name=n;return a
def clean(i,title):
 a=deck.Slides(i).Duplicate().Item(1)
 for o in list(a.Shapes)[::-1]:
  if o.Top>155 and o.Top<1020:o.Delete()
 a.Shapes('TextBox 3').TextFrame.TextRange.Text=title
 return a
def run():
 global s
 s=deck.Slides(2)
 label('Sediment caption','Sediment movement along the pipe invert',111,645,747,48,25,teal)
 shape('Wastewater',111,732,747,60,'B5DFE6')
 ln('Invert',110,793,859,793,nav,6)
 for i in range(3):effect(ln('Flow '+str(i),155+230*i,751,289+230*i,751,teal,4,True),1 if i==0 else 2,.55,.07*i,22)
 for i in range(11):
  x=145+i*21;y=782-(i%3)*3;v=dot('Particle '+str(i),x,y,5+i%3,'926033')
  move(v,[(x,y),(x+100,774),(x+202,780),(x+336,769),(x+455,779)],1.52,.2+.036*i)
 s=deck.Slides(3)
 base=pic('existing',39,394,988,611);base.ZOrder(1)
 for j,name in enumerate(['Flow connector 0','Wastewater rate','Flow connector 1','Total wastewater flow']):effect(get(name),1 if not j else 2,.36,j*.18)
 effect(get('Picture 7'),1,1.05,0,22)
 for j,name in enumerate(['Total plots','Flow connector 2','Flow connector 3','Average flow per plot',10,11,19]):effect(get(name),2,.36,[0,.45,.45,.75,1.1,1.23,1.45][j])
 s=deck.Slides(5)
 get('Nama PAM-GUD-203, p. 27').ZOrder(1)
 mask=shape('Map backdrop',965,168,930,695,'FFFFFF');mask.ZOrder(1)
 get('Nama PAM-GUD-203, p. 27').ZOrder(1)
 for j in range(2):
  pic(f'screen{j}1',55+925*j,271,864,486)
  pic(f'screen{j}0',55+925*j,271,864,486)
 for k,n in enumerate(['screen00','screen10','screen01','screen11']):
  effect(get(n),1 if k==0 else 2,.8,.96 if k>1 else 0,22,True,k+1)
 effect(mask,2,.01,0,10,True,6)
 data=json.load(open(w/'paths.json'))
 for i,r in enumerate(data,1):
  s=deck.Slides(5+i)
  final=s.Shapes(1)
  for j in range(5):
   o=pic(f'detail{i}',W*900/1800,H*117/1012,W*880/1800,H*883/1012) if j==1 else pic(f'r{i}_{j}',0,0,W,H)
   if j==1:effect(o,1,.53,0,48)
   if j==2:effect(o,2,.45,.58)
   if j in [3,4]:effect(o,1 if j==3 else 2,.42,0 if j==3 else .65)
  final.ZOrder(0);effect(final,2,.45,1.28)
  coords=[(x*W/1800,y*H/1012) for x,y in r['pts']]
  p=r['nodes'][1];k=min(range(len(coords)),key=lambda u:math.dist(r['pts'][u],p))
  coords=coords[k:]
  pin=dot('Flow along selected sewer',*coords[0],10,'FFFFFF');pin.Line.Visible=-1;pin.Line.Weight=4;pin.Line.ForeColor.RGB=rgb(nav)
  effect(pin,2,.12);move(pin,coords,1.66,.05);effect(pin,2,.2,1.76,10,True)
  print('route',i,flush=True)
 s=deck.Slides(10)
 for j,n in enumerate([6,'Table 8',7,'Table 9',10]):
  effect(get(n),1 if j in [0,2,4] else 2,.42,0 if j in [0,2,4] else .09)
 s=deck.Slides(11)
 wc=pic('wc',176,873,64,64);wc.Top=197;wc.Left=707;wc.Width=56;wc.Height=56
 wc.Left=1798;wc.Top=158;wc.Width=62;wc.Height=62
 effect(wc,2,.4,0,10,False,2)
 s=deck.Slides(12)
 for j,o in enumerate([o for o in s.Shapes if o.HasChart]):effect(o,1 if not j else 2,2.4,0,22)
 effect(get(8),1)
 for i in range(13,21):
  s=deck.Slides(i);s.SlideShowTransition.EntryEffect=3849;s.SlideShowTransition.Duration=.7
 s=deck.Slides(21)
 effect(get(12),1,.42)
 s=deck.Slides(22)
 final=get('Picture 13')
 for j in range(4):
  o=pic('concept'+str(j),42,164,1201,840)
  if j:
   effect(o,1,.42)
   effect(get([0,19,21,22][j]),2,.42)
   effect(dot('Station class '+str(j),1271,[0,555,624,693][j],8,[nav,'BF3F2C','E69E2E','003C50'][j]),2,.32)
 final.ZOrder(0);effect(final,1,.56);effect(get(18),2,.39);effect(get(23),2,.4)
 for j in range(1,4):effect(get('Station class '+str(j)),2,.25,0,10,True)
 print('maps ready',flush=True)
 s=clean(21,'SELF-CLEANSING AND THE DESIGN HORIZON')
 s.MoveTo(21)
 note('Notes\rThe 2031 peak is the common test flow. The dates show alternative capacity horizons and do not predict saturation.\rSources\rIbri technical note, Sections 1 and 6.')
 label('Caption','The same 2031 peak flow applies to every capacity horizon.',85,192,1750,90,43,nav)
 label('Left label','Self-cleansing check',86,347,490,64,34,teal)
 label('Right label','Capacity horizon',1055,347,800,64,34,blue,True,2)
 X=[190+198.75*k for k in range(9)]
 ln('Axis',X[0],521,X[-1],521,'B1C4CA',6)
 for j,x in enumerate(X):
  dot('Year '+str(j),x,521,13,teal if not j else '8CA7AD')
  label('Date '+str(j),str(2031+5*j),x-90,560,180,67,39 if j==0 or j>=5 else 30,teal if j==0 else blue if j>=5 else grey,True,2)
 ring=dot('Fixed year',190,521,35,teal);ring.Fill.Visible=0;ring.Line.Visible=-1;ring.Line.Weight=6;ring.Line.ForeColor.RGB=rgb(teal)
 ln('Reference line',190,416,190,482,teal,4)
 label('Capacity note','SC1 uses 2056 for capacity, 25 years after the assumed start in 2031.',86,662,1740,77,32,nav,False)
 pin=dot('Alternative capacity horizons',X[5],521,30,blue);pin.Line.Visible=-1;pin.Line.ForeColor.RGB=rgb('FFFFFF');pin.Line.Weight=5
 move(pin,[(X[5],521),(X[6],521),(X[7],521),(X[8],521)],2.4,0,1)
 panel=label('Saturation','Population growth, occupancy and available land determine when each settlement reaches saturation.',64,810,1780,154,34,'FFFFFF',True,2)
 panel.Fill.Solid();panel.Fill.ForeColor.RGB=rgb(nav);panel.TextFrame.MarginLeft=panel.TextFrame.MarginRight=95
 effect(panel,2,.5,2.4)
 s=clean(10,'HOW GRADIENT AFFECTS SEWER DEPTH')
 s.MoveTo(12)
 note('Notes\rThis example assumes level ground, a 2 m initial invert depth and a 12 m depth limit. Each illustrative lift returns the invert to 2 m. The station counts in the results come from the network model.\rSources\rFall = length × gradient. Ibri technical note, Design cases.')
 label('Profile introduction','Illustrative 600 m sewer on level ground, starting at 2 m depth',60,172,1795,70,38)
 label('Profile method','Each lift returns the flow to a depth of 2 m when the sewer reaches 12 m. The vertical scale is exaggerated.',60,252,1795,59,28,grey,False)
 for j,slope in enumerate([.005,.01,.02,.04]):
  y=350+160*j;x=305;size=1110;scale=9
  arr=[]
  def add(o):arr.append(o)
  def name(t):return str(j)+' '+t
  add(label(name('slope'),['0.50%','1.00%','2.00%','4.00%'][j],53,y+12,200,83,46,teal))
  add(ln(name('ground'),x,y,x+size,y,'83938D',3))
  add(ln(name('depth limit'),x,y+108,x+size,y+108,'D8B3A5',1.7))
  arr[-1].Line.DashStyle=4
  start=0;count=0
  while start<600:
   end=min(600,start+10/slope);p1=x+start/600*size;p2=x+end/600*size
   depth=2+(end-start)*slope
   add(ln(name('pipe'+str(count)),p1,y+18,p2,y+depth*scale,blue,6))
   if end<600:
    add(ln(name('pump'+str(count)),p2,y+108,p2,y+18,rust,6,True))
    add(dot(name('lift'+str(count)),p2,y+108,9,rust));count+=1
   start=end
  add(label(name('count'),['No lift','No lift','1 lift','2 lifts'][j],1495,y+3,343,53,34,teal if j<2 else rust))
  add(label(name('level'),['5 m end depth','8 m end depth','First lift at 500 m','First lift at 250 m'][j],1495,y+54,360,58,28,grey,False))
  obj=group('Profile '+str(j+1),arr)
  if j:effect(obj,1,.68,0,22)
 label('Geometry note','With 10 m of available fall, a sewer can run 2,000 m at 0.50% or 250 m at 4% before the first lift.',60,961,1780,57,28,nav,True,2)
 print('profiles ready',flush=True)
 deck.SaveAs(str(out),24)
try:run()
finally:deck.Saved=True;deck.Close()
d=app.Presentations.Open(str(out),True,False,False)
try:
 for i,s in enumerate(d.Slides,1):
  print(i,s.TimeLine.MainSequence.Count,flush=True)
  s.Export(str(w/f'check{i}.png'),'PNG',930,526)
finally:d.Close()

