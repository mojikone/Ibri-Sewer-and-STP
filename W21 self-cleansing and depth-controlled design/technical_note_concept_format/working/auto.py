import docx,re
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from copy import deepcopy as cp
from zipfile import ZipFile
from lxml import etree as E
name='Ibri_Table8_Comparison'
d=docx.Document(name+'.docx')
t=d.tables[0];ref=d.tables[4]
for i,row in enumerate(t.rows):
 src=ref.cell(0 if i<2 else 1+i%2,0)._tc
 for c in row._tr.tc_lst:
  pr=c.tcPr
  if pr.find(qn('w:shd')) is None:continue
  pr.replace(pr.find(qn('w:shd')),cp(src.tcPr.find(qn('w:shd'))))
  pr.find(qn('w:vAlign')).addprevious(cp(src.tcPr.find(qn('w:tcMar'))))
  for p in c.p_lst:
   p.replace(p.pPr,cp(src.p_lst[0].pPr))
   for r in p.r_lst:
    if r.rPr is not None:r.remove(r.rPr)
    r.insert(0,cp(src.p_lst[0].r_lst[0].rPr))
def elm(tag,**attrs):
 e=OxmlElement('w:'+tag)
 for a,b in attrs.items():e.set(qn('w:'+a),str(b))
 return e
def number(p,code,val,bid=None,match=None):
 r=next(r for r in p.runs if (match in r.text if match else re.search('[0-9]',r.text)))
 m=re.search('[0-9]',r.text)
 before,after=r.text[:m.start()],r.text[m.end():]
 for x in r._r.xpath('./w:t'):r._r.remove(x)
 def text(s):
  e=elm('t');e.set(qn('xml:space'),'preserve');e.text=s;return e
 if before:r._r.append(text(before))
 def put(e):
  a=elm('r');a.append(e);r._r.addnext(a);return a
 if bid:r._r.addnext(elm('bookmarkStart',id=bid,name='IbriCaption'+str(bid)))
 tail=r._r.getnext() if bid else r._r
 def add(e):
  global unused
  nonlocal tail
  a=elm('r');a.append(e);tail.addnext(a);tail=a
 add(elm('fldChar',fldCharType='begin'))
 ins=elm('instrText');ins.text=' '+code+' ';ins.set(qn('xml:space'),'preserve');add(ins)
 add(elm('fldChar',fldCharType='separate'));add(text(str(val)));add(elm('fldChar',fldCharType='end'))
 if bid:
  tail.addnext(elm('bookmarkEnd',id=bid));tail=tail.getnext()
 if after:add(text(after))
for n,i in enumerate([26,33,35,43,47,53],1):number(d.paragraphs[i],r'SEQ Table \* ARABIC',n,n)
number(d.paragraphs[51],r'SEQ Figure \* ARABIC',1,7)
number(d.paragraphs[65],r'SEQ Map \r 5 \* ARABIC',5,8)
p=d.paragraphs[34];r=p.runs[0];a,b=r.text.split('Table 2');r.text=a+'Table ';p.add_run('2'+b)
number(p,r'REF IbriCaption3 \h',3,match='2 and Map')
k='word/document.xml'
with ZipFile(name+'.docx') as a,ZipFile(name+'_Auto.docx','w') as b:
 for x in a.infolist():b.writestr(x,E.tostring(d._element,encoding='UTF-8',xml_declaration=True,standalone=True) if x.filename==k else a.read(x))
orig=docx.Document(name+'.docx')
assert [[c.text for row in tb.rows for c in row.cells] for tb in orig.tables]==[[c.text for row in tb.rows for c in row.cells] for tb in d.tables]
print([(i,b.text[:30]) for i,(a,b) in enumerate(zip(orig.paragraphs,d.paragraphs)) if a.text!=b.text])

