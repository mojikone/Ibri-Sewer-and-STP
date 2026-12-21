from zipfile import ZipFile
from pathlib import Path
from lxml import etree as E
from win32com.client import Dispatch
from PIL import Image
import re
w=Path('working').resolve()
out=Path('Ibri_Self_Cleansing_Icons.pptx').resolve()
names=['Design basis','Plot flows','Scenarios','Conclusions','Station maps']
updates={}
with ZipFile('Ibri_Self_Cleansing.pptx') as z,ZipFile(out,'w') as dst:
 for j in range(5):
  for k,ext in enumerate(['png','svg']):updates[f'ppt/media/image{10+j*2+k}.{ext}']=(w/f'icon{j}.{ext}').read_bytes()
 for i in range(1,18):
  sk=f'ppt/slides/slide{i}.xml';rk=f'ppt/slides/_rels/slide{i}.xml.rels'
  xml=z.read(sk);x=E.fromstring(xml);r=z.read(rk)
  indices=range(5) if i==1 else [names.index(x.xpath('//*[local-name()="t"]/text()')[0].title().replace('Basis','basis').replace('Flows','flows').replace('Maps','maps'))]
  for j in indices:
   name=['Graphic 44','Graphic 18','Graphic 20','Graphic 22','Graphic 24'][j] if i==1 else 'Graphic 30'
   a=x.xpath('//*[local-name()="pic"][.//*[@name="'+name+'"]]')[0]
   ids=a.xpath('.//@*[local-name()="embed"]')
   tag=re.search(rb'<p:cNvPr [^>]*name="'+name.encode()+rb'"[^>]*>',xml).group()
   xml=xml.replace(tag,re.sub(rb' descr="[^"]*"',b'',tag).replace(b'name="'+name.encode()+b'"',b'name="'+name.encode()+b'" descr="'+names[j].encode()+b'"'))
   for k,id in enumerate(ids):
    orig=next(o.get('Target') for o in E.fromstring(r) if o.get('Id')==id)
    ext=['png','svg'][k];assert orig.endswith('.'+ext)
    r=r.replace(orig.encode(),f'../media/image{10+j*2+k}.{ext}'.encode())
  updates[sk]=xml;updates[rk]=r
 for item in z.infolist():dst.writestr(item,updates.get(item.filename,z.read(item)))
with ZipFile(out) as z:
 assert z.testzip()==None
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(out),True,False,False)
try:
 im=Image.new('RGB',(1180,460),'white')
 for idx,i in enumerate([1,2,4,7,9,10]):
  f=w/f'iconcheck{i}.png';d.Slides(i).Export(str(f),'PNG',1908,1080)
  a=Image.open(f)
  if i==1:im.paste(a.crop((800,865,1908,1030)),(0,0))
  else:im.paste(a.crop((18,35,309,112)),(30+((idx-1)%3)*370,195+((idx-1)//3)*110))
 im.save(w/'iconsview.png')
finally:d.Close()
