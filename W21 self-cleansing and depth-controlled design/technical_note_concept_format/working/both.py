from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from copy import deepcopy
import re,docx
from win32com.client import Dispatch
d=Path('Route_details').resolve()
texts=['At 1 Pa, adopting the minimum peak flow of 1.5 L/s recommended by Mara et al. (2001), the calculated minimum gradient is 0.456%. Accordingly, adopt the guideline minimum of 0.50% for all DN200 sewers.','Steepen gradients on falling ground where necessary to maintain minimum cover, subject to the 3.0 m/s velocity limit. Cap the tractive gradient for larger pipes at 0.75%, consistent with the submitted SC1–2056 concept.']
def parts(s):return re.split(r'(1 Pa|1\.5 L/s|0\.456%|0\.50%|3\.0 m/s|0\.75%)',s)
out=d/'Ibri_SC1_1Pa.pptx'
key='ppt/slides/slide21.xml'
with ZipFile(d/'Ibri_SC1_Mara_Reference.pptx') as z,ZipFile(out,'w') as dst:
 root=E.fromstring(z.read(key))
 for j,t in enumerate(texts):
  s=next(a for a in root.findall('.//{*}sp') if a.find('.//{*}cNvPr').get('name')=='TextBox '+str(10+j))
  xf=s.find('.//{*}xfrm');xf[0].set('y',str([350,583][j]*12700));xf[1].set('cy',str([206,191][j]*12700))
  p=s.find('.//{*}txBody/{*}p');r0=p.find('{*}r')
  for a in p.findall('{*}r'):p.remove(a)
  for i,v in enumerate(parts(t)):
   r=deepcopy(r0);rt=r.find('{*}t');rt.text=v;rt.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
   pr=r.find('{*}rPr');pr.set('sz','3000');pr.set('b',str(i%2));pr.find('.//{*}srgbClr').set('val','165B79' if i%2 else '29454C')
   p.insert(len(p)-int(p.find('{*}endParaRPr') is not None),r)
 for item in z.infolist():dst.writestr(item,E.tostring(root,encoding='utf-8',xml_declaration=True) if item.filename==key else z.read(item))
doc=docx.Document(d/'Ibri_Technical_Note_Updated.docx')
p=doc.paragraphs[91];assert p.text.startswith('The Consultant proposes')
p.clear()
for j,t in enumerate(texts):
 if j:p.add_run().add_break()
 for i,v in enumerate(parts(t)):
  r=p.add_run(v)
  if i%2:r.bold=True
doc.save(d/'Ibri_Technical_Note_1Pa.docx')
app=Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(out),True,False,False)
try:
 s=deck.Slides(21)
 for j,t in enumerate(texts):
  o=s.Shapes('TextBox '+str(j+10));print(o.TextFrame.TextRange.BoundHeight,o.Height);assert o.TextFrame.TextRange.Text==t
 s.Export(str(Path('working/approved21.png').resolve()),'PNG',960,544)
finally:deck.Close()
