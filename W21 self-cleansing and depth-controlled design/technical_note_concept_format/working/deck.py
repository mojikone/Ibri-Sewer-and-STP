import docx,os
from win32com.client import Dispatch
from PIL import Image
from pathlib import Path
w=Path('working').resolve()
app=Dispatch('PowerPoint.Application')
d=app.Presentations.Open(str(w/'template.pptx'),True,False,False)
def rgb(s):return int.from_bytes(bytes.fromhex(s),'little')
dark='305258';teal='007D80';blue='175675';rust='AC4226'
def settext(obj,text):
 obj.TextFrame.TextRange.Text=text
def txt(x,y,width,h,text,size=31,b=False,col=dark,align=1):
 o=s.Shapes.AddTextbox(1,x,y,width,h)
 f=o.TextFrame;f.AutoSize=0;f.WordWrap=-1
 f.MarginTop=f.MarginLeft=f.MarginRight=f.MarginBottom=0
 r=f.TextRange;r.Text=text;r.Font.Name='Calibri';r.Font.Size=size;r.Font.Bold=-int(b);r.Font.Color.RGB=rgb(col);r.ParagraphFormat.Alignment=align
 if r.BoundHeight>h+4:print('overflow',s.SlideIndex,text[:25],r.BoundHeight,h,flush=True)
 return o
def pic(file,x,y,width,h):
 a,b=Image.open(w/file).size;sc=min(width/a,h/b)
 s.Shapes.AddPicture(str(w/file),0,-1,x+(width-a*sc)/2,y+(h-b*sc)/2,a*sc,b*sc)
def notes(t):
 for obj in s.NotesPage.Shapes:
  if obj.Type==14 and obj.PlaceholderFormat.Type==2:
   settext(obj,'Sources\r'+t);return
 obj=s.NotesPage.Shapes.AddTextbox(1,30,400,450,100);settext(obj,'Sources\r'+t)
sections=['Design basis','Plot flows','Scenarios','Conclusions','Station maps']
def slide(i,title,sec,source):
 global s
 s=d.Slides(i+1)
 settext(s.Shapes('TextBox 3'),title.upper());settext(s.Shapes('TextBox 2'),sections[sec].upper())
 o=s.Shapes('TextBox 20');settext(o,str(i+1))
 for j,label in enumerate(sections):
  key=f'Section {j+1:02}';o=s.Shapes(key);settext(o,f'{j+1:02}  {label}')
  o.TextFrame.TextRange.Font.Color.RGB=rgb(teal if j==sec else '969F9F')
  s.Shapes(key+' bar').Fill.ForeColor.RGB=rgb(teal if j==sec else 'CCD4D4')
 notes(source);print(i,flush=True)
def table(rows,x,y,widths,rh,size,high=()):
 ob=s.Shapes.AddTable(len(rows),len(widths),x,y,sum(widths),rh*len(rows));tb=ob.Table
 for j,width in enumerate(widths):tb.Columns(j+1).Width=width
 for i,row in enumerate(rows):
  for j,v in enumerate(row):
   c=tb.Cell(i+1,j+1).Shape;c.Fill.Solid();c.Fill.ForeColor.RGB=rgb(dark if not i else 'CBE9E6' if i in high else 'E4ECED' if i%2 else 'F5F8F8')
   f=c.TextFrame;f.MarginTop=f.MarginBottom=1;f.MarginRight=f.MarginLeft=7;f.VerticalAnchor=3
   r=f.TextRange;r.Text=v;r.Font.Name='Calibri';r.Font.Size=size;r.Font.Bold=-int(not i or i in high);r.Font.Color.RGB=rgb('FFFFFF' if not i else dark);r.ParagraphFormat.Alignment=2
  tb.Rows(i+1).Height=rh
 print('table bottom',ob.Top+ob.Height,flush=True)
def rows(t):return [[c.text.strip() for c in r.cells] for r in t.rows]
rough=docx.Document('ROUGH SLIDE CONTENTS.docx');h,plots,lad,bands=map(rows,rough.tables)
res=rows(docx.Document('Ibri_Table8_Comparison_Auto.docx').tables[-1])[2:]
try:
 for i in range(d.Slides.Count,1,-1):
  if i!=3:d.Slides(i).Delete()
 s=d.Slides(1)
 for name in ['Picture 15','Picture 16']:s.Shapes(name).Delete()
 pic('header5.png',85,896,685,108)
 for name,t in [('31','Self-cleansing and\rtractive force'),('35','Technical note'),('10','December 2026'),('12','SC1, 2056 capacity')]:settext(s.Shapes('TextBox '+name),t)
 o=s.Shapes('TextBox 31');o.TextFrame.TextRange.Font.Size=62;o.Height=146;o.Top=161
 for i,n in enumerate(['Progress','Design basis','Sewer network','TE network','Cost analysis']):settext(s.Shapes('TextBox '+n),sections[i])
 notes('Ibri self-cleansing and tractive force technical note, SC1.')
 s=d.Slides(2)
 for n in ['Table 22','Group 28']:s.Shapes(n).Delete()
 for i in range(15):d.Slides(2).Duplicate()
 slide(1,'Self-cleansing at the 2031 peak flow',0,'Nama PAM-GUD-203 Rev. 01, §4.2.2.1, pp. 25–27. Haya AM-ENG-WMD-03 Rev. 03, §5.3 and §6.5.3.2.')
 txt(94,224,825,65,'Self-cleansing velocity',43,True,teal)
 txt(94,334,810,120,'0.75 m/s',72,True)
 txt(94,510,795,260,'Check the velocity at the 2031 peak flow. At the head of a sewer, the initial flow may be too low to reach this velocity.',35)
 txt(984,224,860,65,'Minimum tractive force',43,True,teal)
 txt(984,346,875,105,'Sₘᵢₙ = 0.0055 τ¹·²³ Q⁻⁰·⁴⁶¹',54,True)
 txt(984,510,825,260,'Where the velocity target is unattainable, use Mara’s equation to calculate the minimum gradient. The assessment tests 1 Pa and 1.5 Pa.',33)
 txt(94,855,1735,115,'Sₘᵢₙ is the minimum gradient (m/m), τ is tractive tension (Pa) and Q is peak flow (L/s).',29,True)
 slide(2,'2031 wastewater flow per plot',0,'Ibri technical note, §1. Concept Design Report, §4.7.1, MOHUP existing and planned plots.')
 pic('r2.png',45,233,1090,690);pic('r1.png',1145,196,735,240)
 txt(1165,469,680,92,'0.00369 L/s per plot',49,True,teal)
 txt(1165,590,655,335,'The 2031 wastewater flow is 1.11 times the 2026 flow. The calculation spreads it across 4.26 times as many plots, giving each plot an average of just 319 L/day.',33)
 slide(3,'Minimum DN200 gradient at 1.5 Pa',1,'Haya AM-ENG-WMD-03 Rev. 03 (2016), §6.5.3.2, Table 8, p. 25. Ibri technical note, Tables 1 and 2.')
 txt(67,207,1110,65,'Haya Water, Table 8 (2016)',35,True)
 table([['Units','People','Average flow\n(L/s)','Peak\nfactor','Peak flow\n(L/s)','Slope\n(mm/m)','Slope\n(1V : xH)']]+h[2:],65,307,[110,135,190,135,160,160,165],73,25,[7])
 txt(1200,245,660,75,'35 housing units',44,True,teal)
 txt(1200,340,630,245,'At six people per unit and 280 L/person/day, 35 units produce a peak flow of 3.40 L/s. The corresponding gradient is 0.51%.',31)
 txt(1200,625,630,80,'277 plots in Ibri',44,True,teal)
 txt(1200,720,635,215,'With the 2031 allocation, 277 plots generate the 3.63 L/s peak flow needed for a 0.50% gradient.',31)
 txt(68,932,1100,62,'Haya Water, AM-ENG-WMD-03, Rev. 03, Section 6.5.3.2, p. 25.',21)
 slide(4,'Peak flow and gradient by upstream plot count',1,'Ibri technical note, Tables 2 and 3. Peltier applies through 100 plots and Merrimack above 100.')
 data=[['Plots','Average\n(L/s)','Peaking\nmethod','Peak\nfactor','Peak flow\n(L/s)','Slope at\n1 Pa','Slope at\n1.5 Pa']]
 for r in plots[11:]:
  data.append([r[j] for j in [1,3,4,5,6]]+[next((a[8] for a in plots[2:11] if a[1]==r[1]),'—'),r[8]])
 table(data,56,198,[110,150,190,122,155,135,145],61,23,[9,11])
 txt(1190,204,650,155,'DN200 length below the flow threshold at 0.50%',35,True)
 txt(1190,805,650,200,'The first passing counts are 101 plots at 1 Pa (1.50 L/s) and 277 plots at 1.5 Pa (3.63 L/s).',29)
 txt(58,948,1080,62,'Average flow per plot = 0.00369 L/s. Mara’s coefficient K = 0.0055 for L/s.',23)
 slide(5,'Where low flows persist in DN200 sewers',1,'Ibri technical note, Map A1 and Table 3. Each percentage refers to DN200 length.')
 for j,(a,b) in enumerate([('1 Pa','100 plots or fewer (81.6%)'),('1.5 Pa','Fewer than 277 plots (92.6%)')]):
  x=52+925*j;txt(x,177,870,55,a+'     '+b,31,True,dark,2);pic(f'screen{j}.png',x,240,870,564)
  txt(x+12,799,310,55,'Below threshold',24,True,rust,2)
  txt(x+321,799,310,55,('101' if not j else '277')+' plots or more',24,True,blue,2)
  txt(x+635,799,200,55,'No plots',24,True,'777777',2)
 txt(85,884,1740,110,'At 1.5 Pa, the 277-plot threshold extends the low-flow condition well beyond the first few connections at the head of a sewer.',32,True,teal,2)
 slide(6,'Sixteen SC1 scenarios for the 2056 network',2,'Ibri technical note, Tables 4 and 5. Flow bands use 2031 peak flow.')
 txt(50,192,1010,70,'Available gradient steps (%)',33,True)
 txt(1110,192,765,70,'2031 peak flow for the 4% ladder',33,True)
 lr=[['1 Pa','1.5 Pa','Steps from steepest to mildest (%)']]+[[r[0],r[1],r[2].replace('%','').replace(' → ', ',  ')] for r in lad[1:8]]+[lad[-1][:2]+['DN200 grades of 0.50% and 0.80%']]
 table(lr,48,270,[180,192,625],61,23,[8])
 table([['Grade','1 Pa (L/s)','1.5 Pa (L/s)']]+bands[1:],1108,270,[178,276,286],61,23)
 txt(53,864,1790,138,'Cases F use a minimum flow of 1.5 L/s for the tractive force calculation. This represents a single WC discharge in Mara’s simplified sewer method.',30)
 slide(7,'Station requirements and the 2031 self-cleansing check',2,'Ibri technical note, Figure 1 and Table 6. The curves cover the seven gradient ladders. Each reach passes if it meets the velocity or tractive force criterion at the actual 2031 peak.')
 for j,t in enumerate(['Total pumping and lift stations','Gravity sewer length passing the 2031 check']):txt(49+920*j,181,895,73,t,32,True,dark,2)
 txt(78,828,1750,169,'At 4%, the network needs 1,080 stations at 1 Pa and 1,848 at 1.5 Pa. At 0.50%, the totals fall to 27 and 28. Only 31.7% and 19.2% of gravity sewer length, respectively, meet either criterion at the 2031 peak.',31,True)
 slide(8,'Design horizon and proposed gradients',3,'Ibri technical note, Conclusions. Concept Design Report, §§7.4 and 7.5.2.')
 for j,(t,a1,a2) in enumerate([('The 2031 peak governs self-cleansing','Checking each layout at the same 2031 peak flow cannot establish when development reaches saturation, even if the design horizon advances in five-year steps from 2071.','Estimate saturation for each settlement from population growth, occupancy and the remaining undeveloped plots.'),('Proposed tractive tension of 1 Pa','Use a minimum gradient of 0.50% for DN200 sewers. Steepen the grade on falling ground where needed to maintain cover, subject to the 3.0 m/s velocity limit.','Cap the tractive gradient for larger pipes at 0.75%, as in the submitted SC1 concept for 2056.')]):
  x=73+922*j;txt(x,232,865,108,t,37,True,teal);txt(x,370,810,275,a1,32);txt(x,660,820,210,a2,31)
 txt(73,903,1760,110,'The submitted concept includes 24 stations in total, comprising 14 pumping stations, 9 lift stations and the STP inlet pumping station.',28,True)
 for k,r in enumerate(res):
  grade=r[0]
  slide(9+k,('Station locations for the '+grade+' ladder' if k<7 else 'Station locations with a 1.5 L/s flow floor'),4,'Ibri technical note, Table 6 and Map A'+str(2+k//3)+'. SC1, 2056 capacity and 2031 peak flow.')
  for j in [0,1]:
   x=43+929*j
   txt(x,235,275,60,lad[k+1][j],29,True)
   txt(x+264,212,375,94,r[1+4*j]+' stations',49,True,blue if not j else rust,2)
   pic(f'map{k}{j}.png',x,322,895,510)
   txt(x,852,895,65,'Maximum manhole depth of '+r[4+4*j]+' m',27,True,dark,2)
  txt(53,947,1790,52,'Red points show station locations. Both maps use the same scale and project boundary.',23,False,dark,2)
 d.SaveAs(str(w/'base.pptx'),24)
finally:
 d.Saved=True;d.Close()
