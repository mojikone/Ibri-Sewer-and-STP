from zipfile import ZipFile
from pathlib import Path
from lxml import etree as E
from win32com.client import Dispatch
d=Path('Route_details').resolve()
src=d/'Ibri_SC1_Focus.pptx';out=d/'Ibri_SC1_Mara.pptx'
key='ppt/slides/slide10.xml'
def run(t,plain=False):
 sty='<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ''
 strong=t in ['S','Q','τ']
 if strong:sty='<m:rPr><m:sty m:val="bi"/></m:rPr>'
 colour='00666B' if strong else '74848B'
 return f'<m:r>{sty}<a:rPr lang="en-US" sz="{4400 if strong else 3600}"><a:solidFill><a:srgbClr val="{colour}"/></a:solidFill><a:latin typeface="Cambria Math"/></a:rPr><m:t>{t}</m:t></m:r>'
def power(a,b):
 return f'<m:sSup><m:e>{run(a)}</m:e><m:sup>{run(b,True)}</m:sup></m:sSup>'
eq='<m:sSub><m:e>'+run('S')+'</m:e><m:sub>'+run('min',True)+'</m:sub></m:sSub>'+run(' = 0.0055 ',True)+power('τ','1.23')+run(' ',True)+power('Q','−0.461')
with ZipFile(src) as z,ZipFile(out,'w') as dest:
 root=E.fromstring(z.read(key));tree=root.find('.//{*}spTree')
 for n,x,w in [('TextBox 6',50,599),('TextBox 7',1255,593)]:
  s=next(t for t in list(tree)[2:] if t.find('.//{*}cNvPr').get('name')==n)
  xf=s.find('.//{*}xfrm');xf[0].set('x',str(x*12700));xf[1].set('cx',str(w*12700))
  if n=='TextBox 7':s.find('.//{*}txBody/{*}p').insert(0,E.Element('{http://schemas.openxmlformats.org/drawingml/2006/main}pPr',algn='r'))
 xml=f"""<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:a14="http://schemas.microsoft.com/office/drawing/2010/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
 <p:nvSpPr><p:cNvPr id="9011" name="Mara equation"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
 <p:spPr><a:xfrm><a:off x="{654*12700}" y="{164*12700}"/><a:ext cx="{600*12700}" cy="{96*12700}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>
 <p:txBody><a:bodyPr anchor="ctr" wrap="none" lIns="0" rIns="0" bIns="0" tIns="0"><a:noAutofit/></a:bodyPr><a:lstStyle/><a:p><a:pPr algn="ctr"/><a14:m><m:oMathPara><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr><m:oMath>{eq}</m:oMath></m:oMathPara></a14:m><a:endParaRPr sz="3800"/></a:p></p:txBody></p:sp>"""
 tree.append(E.fromstring(xml.encode()))
 for item in z.infolist():dest.writestr(item,E.tostring(root,encoding='UTF-8',xml_declaration=True) if item.filename==key else z.read(item))
app=Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(out),True,False,False)
try:
 s=deck.Slides(10);print(deck.Slides.Count,s.Shapes('Mara equation').Width)
 s.Export(str(Path('working/eq10.png').resolve()),'PNG',1100,623)
 deck.SaveCopyAs(str(Path('working/mathcheck.pptx').resolve()),24)
finally:deck.Close()
with ZipFile('working/mathcheck.pptx') as z:assert len(E.fromstring(z.read(key)).findall('.//{*}oMath'))==1
