from zipfile import ZipFile
from pathlib import Path
from lxml import etree as E
from win32com.client import Dispatch
from PIL import Image
d=Path('Route_details').resolve()
out=d/'Ibri_SC1_Navigation.pptx'
updates={}
with ZipFile(d/'Ibri_SC1_Thresholds.pptx') as z,ZipFile(out,'w') as dst:
 for i in range(1,22):
  k=f'ppt/slides/slide{i}.xml'
  x=E.fromstring(z.read(k))
  a={t.find('.//{*}cNvPr').get('name'):t for t in list(x.find('.//{*}spTree'))[2:]}
  if i==1:
   for u,v in [('Oval TE network','Oval Cost analysis'),('TextBox TE network','TextBox Cost analysis'),('Graphic 22','Graphic 24')]:
    f,g=[a[n].find('.//{*}off') for n in (u,v)]
    X,Y=f.get('x'),g.get('x');f.set('x',Y);g.set('x',X)
  elif 'Section 04' in a:
   for j,n in [(4,'Station maps'),(5,'Conclusions')]:
    key=f'Section 0{j}'
    a[key].find('.//{*}t').text=f'0{j}  '+n
    active=(j==4 and 12<=i<=19) or (j==5 and i>=20)
    for suffix,col in [('', '969F9F'),(' bar','CCD4D4')]:
     for e in a[key+suffix].findall('.//{*}srgbClr'):e.set('val','007D80' if active else col)
   if i==21:
    a['TextBox 2'].find('.//{*}t').text='CONCLUSIONS'
    a['Graphic 30'].find('.//{*}cNvPr').set('descr','Conclusions')
    rel='ppt/slides/_rels/slide21.xml.rels'
    updates[rel]=z.read(rel).replace(b'image19.svg',b'image17.svg').replace(b'image18.png',b'image16.png')
  else:
   assert i in [6,7,8,9];continue
  updates[k]=E.tostring(x,encoding='UTF-8',xml_declaration=True)
 for item in z.infolist():dst.writestr(item,updates.get(item.filename,z.read(item)))
deck=Dispatch('PowerPoint.Application').Presentations.Open(str(out),True,False,False)
try:
 print(deck.Slides.Count,deck.Slides(4).TimeLine.MainSequence.Count,deck.Slides(5).TimeLine.MainSequence.Count)
 pic=Image.new('RGB',(930,350),'white')
 for j,i in enumerate([1,3,12,20,21]):
  s=deck.Slides(i);path=str(Path('working/navview.png').resolve());s.Export(path,'PNG',1450,821)
  with Image.open(path) as im:
   if i==1:pic.paste(im.crop((600,661,1450,777)),(0,0))
   else:
    pic.paste(im.crop((585,779,1310,820)),(195,110+56*(j-1)))
    pic.paste(im.crop((17,32,208,80)),(0,110+56*(j-1)))
 pic.save('working/navcheck.png')
finally:deck.Close()
