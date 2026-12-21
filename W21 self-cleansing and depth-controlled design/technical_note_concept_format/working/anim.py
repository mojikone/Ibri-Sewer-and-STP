from win32com.client import Dispatch
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
app=Dispatch('PowerPoint.Application')
src=Path('Ibri_Self_Cleansing_SC1_2056.pptx').resolve()
out=src.with_name('Ibri_Self_Cleansing_Animated.pptx')
d=app.Presentations.Open(str(src),True,False,False)
try:
 s=d.Slides(6);seq=s.TimeLine.MainSequence
 def effect(o,k,tr):
  e=seq.AddEffect(o,k,0,tr)
  e.Timing.Duration=.8;e.Timing.TriggerDelayTime=0
  e.Timing.Accelerate=.18;e.Timing.Decelerate=.18
  return e
 groups=[]
 for j,ii in enumerate([[6,8,9,10],[12,14,15,16]]):
  names=[('Picture ' if i in [8,14] else 'TextBox ')+str(i) for i in ii]
  g=s.Shapes.Range(names).Group();g.Name=['1 Pa map','1.5 Pa map'][j]
  dx=267+518*j-g.Left-g.Width/2
  e=effect(g,120,j+1)
  e.Behaviors(1).MotionEffect.Path=f'M 0 0 L {dx/d.PageSetup.SlideWidth:.8f} 0 E'
  e=effect(g,59,2);sc=e.Behaviors(1).ScaleEffect;sc.ByX=77;sc.ByY=77
  groups.append((g,dx))
 pic=s.Shapes.AddPicture(str(Path('working/Clause.png').resolve()),0,-1,1056,220,824,599)
 pic.Name='Nama PAM-GUD-203, p. 27'
 e=effect(pic,2,2);e.EffectParameters.Direction=2;e.Timing.Duration=.8
 d.SaveAs(str(out),24)
 for g,dx in groups:
  g.ScaleWidth(.77,0,1);g.ScaleHeight(.77,0,1);g.Left+=dx
 s.Export(str(Path('working/end6.png').resolve()),'PNG',1030,583)
finally:d.Saved=True;d.Close()
d=app.Presentations.Open(str(out),True,False,False)
try:
 seq=d.Slides(6).TimeLine.MainSequence
 print([(e.EffectType,e.Timing.TriggerType,e.Timing.Duration) for e in seq])
 assert d.Slides.Count==18
finally:d.Close()
x=E.fromstring(ZipFile(out).read('ppt/slides/slide6.xml'))
print(x.xpath('//*[local-name()="animMotion"]/@path'),[a.attrib for a in x.xpath('//*[local-name()="animScale"]/*[local-name()="by"]')])
print(x.xpath('//*[local-name()="strVal"]/@val')[-5:])

