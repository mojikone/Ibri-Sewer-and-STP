from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
src=Path('Route_details/Ibri_SC1_Fill_Only.pptx').resolve()
z=ZipFile(src)
from win32com.client import Dispatch
w=Path('working').resolve()
out=src.with_name('Ibri_SC1_Focus.pptx')
changes={}
x=E.fromstring(z.read('ppt/slides/slide5.xml'))
for j,g in enumerate(x.findall('.//{*}grpSp')):
 pic=g.find('{*}pic')
 xf=pic.find('{*}spPr/{*}xfrm')
 xf.find('{*}off').attrib.update({'x':str((55+j*925)*12700),'y':str(271*12700)})
 xf.find('{*}ext').attrib.update({'cx':str(864*12700),'cy':str(486*12700)})
 changes[f'ppt/media/image{23+j}.png']=(w/f'zoom{j}.png').read_bytes()
 for k,a in enumerate(g.findall('{*}sp')):
  xf=a.find('{*}spPr/{*}xfrm')
  if k:
   xf.find('{*}off').attrib.update({'x':str((58+j*925+(k-1)*430)*12700),'y':str(784*12700)})
   xf.find('{*}ext').set('cx',str(428*12700))
  else:xf.find('{*}off').set('y',str(190*12700))
  for r in a.findall('.//{*}rPr'):r.set('sz','3200' if k else '3400')
for a in x.findall('.//{*}animScale/{*}by'):a.set('x','58000');a.set('y','58000')
changes['ppt/slides/slide5.xml']=E.tostring(x,encoding='utf-8',xml_declaration=True)
with ZipFile(w/'zoomstage.pptx','w') as dest:
 for k in z.infolist():dest.writestr(k,changes.get(k.filename,z.read(k)))
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(w/'zoomstage.pptx'),True,False,False)
try:
 s=d.Slides(4);seq=s.TimeLine.MainSequence
 for j,points in enumerate([[(33,163),(1880,163),(1880,360),(1130,360),(1130,995),(33,995)],[(33,163),(1130,163),(1130,379),(1880,379),(1880,580),(1130,580),(1130,995),(33,995)]]):
  f=s.Shapes.BuildFreeform(0,*points[0])
  for p in points[1:]+[points[0]]:f.AddNodes(0,0,*p)
  o=f.ConvertToShape();o.Name=['Haya comparison outline','Ibri comparison outline'][j]
  o.Fill.Visible=0;o.Line.Visible=-1;o.Line.Weight=2.8;o.Line.ForeColor.RGB=0x807B00
  e=seq.AddEffect(o,10,0,2);e.Exit=-1 if not j else 0;e.Timing.Duration=.28;e.Timing.TriggerDelayTime=.28*j
 d.SaveAs(str(out),24)
finally:d.Saved=True;d.Close()
d=app.Presentations.Open(str(out),True,False,False)
try:
 s=d.Slides(4);seq=s.TimeLine.MainSequence
 print([(e.Shape.Name,e.Timing.TriggerType,e.Exit,round(e.Timing.TriggerDelayTime,2)) for e in seq])
 for j in range(2):
  for e in seq:e.Shape.Visible=-1 if bool(e.Exit)!=bool(j) else 0
  s.Export(str(w/f'focus{j}.png'),'PNG',950,538)
 s=d.Slides(5);seq=s.TimeLine.MainSequence
 print([(e.Shape.Name,e.EffectType,e.Timing.TriggerType,e.Timing.Duration) for e in seq])
 pic=s.Shapes('Nama PAM-GUD-203, p. 27')
 pic.Visible=0;s.Export(str(w/'focus2.png'),'PNG',950,538)
 pic.Visible=-1
 for j,n in enumerate(['1 Pa map','1.5 Pa map']):
  g=s.Shapes(n);g.ScaleWidth(.58,0,1);g.ScaleHeight(.58,0,1);g.Left=267+518*j-g.Width/2
 s.Export(str(w/'focus3.png'),'PNG',950,538)
finally:d.Saved=True;d.Close()
