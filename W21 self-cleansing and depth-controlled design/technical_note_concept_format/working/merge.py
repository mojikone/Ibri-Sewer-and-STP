from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from pathlib import Path
from win32com.client import Dispatch
import uuid
w=Path('working').resolve()
z=ZipFile(w/'base.pptx');g=ZipFile(w/'graphs.pptx')
data={n:z.read(n) for n in z.namelist()}
for n in g.namelist():
 if 'slides/charts/' in n:data[n]=g.read(n)
def xml(t):return E.tostring(t,encoding='UTF-8',xml_declaration=True,standalone=True)
k='[Content_Types].xml';root=E.fromstring(data[k])
for a in E.fromstring(g.read(k)):
 if 'chart' in str(a.attrib) or 'xlsx' in str(a.attrib):root.append(a)
data[k]=xml(root)
rel='ppt/slides/_rels/slide1.xml.rels'
frames=E.fromstring(g.read('ppt/slides/slide1.xml')).xpath('//*[local-name()="graphicFrame"]')
for i in range(1,18):
 k=f'ppt/slides/slide{i}.xml';x=E.fromstring(data[k])
 rk=f'ppt/slides/_rels/slide{i}.xml.rels';rl=E.fromstring(data[rk])
 for j in ([0,1] if i==8 else [2] if i==5 else []):
  fr=frames[j];fr.xpath('.//*[local-name()="cNvPr"]')[0].set('id',str(900+j))
  x.find('.//{*}spTree').append(fr)
  rl.append(next(a for a in E.fromstring(g.read(rel)) if a.get('Target').endswith(f'chart{j+1}.xml')))
 if i>1:
  sp=x.xpath('//*[local-name()="sp"][.//*[@name="TextBox 20"]]')[0]
  r=sp.find('.//{*}r');r.tag=r.tag[:-1]+'fld';r.set('type','slidenum');r.set('id','{'+str(uuid.uuid4()).upper()+'}')
 data[k]=xml(x);data[rk]=xml(rl)
for i in [4,8,17]:
 key=f'ppt/slides/slide{i}.xml'
 data[key]=data[key].replace(b'1.5 PA</',b'1.5 Pa</').replace(b'1.5 L/S FLOW',b'1.5 L/s FLOW').replace(b'STATION REQUIREMENTS AND THE 2031 SELF-CLEANSING CHECK',b'STATION COUNTS AND SELF-CLEANSING IN 2031')
k='ppt/slides/charts/chart1.xml'
a=E.fromstring(data[k])
for el in a.findall('.//{*}catAx/{*}lblOffset'):el.set('val','260')
for el in a.findall('.//{*}catAx'):
 if el.find('{*}lblOffset') is None:E.SubElement(el,el.tag.replace('catAx','lblOffset'),val='260')
data[k]=xml(a)
out=Path('Ibri_Self_Cleansing.pptx').resolve()
with ZipFile(out,'w',ZIP_DEFLATED) as z:
 for k,v in data.items():z.writestr(k,v)
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(out),True,False,False)
try:
 for i,s in enumerate(d.Slides,1):
  s.Export(str(w/f'v{i}.png'),'PNG',850,481)
  print(i,sum(1 for o in s.Shapes if o.HasChart),flush=True)
 d.SaveAs(str(w/'slides.pdf'),32)
finally:d.Close()
