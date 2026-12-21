from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import pymupdf as m,json
from win32com.client import Dispatch
d=Path('Route_details').resolve()
out=d/'Ibri_SC1_Cumulative.pptx'
pdf=m.open();changes={}
with ZipFile(d/'Ibri_SC1_Route_Examples.pptx') as z,ZipFile(out,'w') as dst,ZipFile(d/'Cumulative_Maps.zip','w',ZIP_DEFLATED) as zz:
 for i,r in enumerate(json.load(open(d/'routes.json')),1):
  file=d/f'Simple_{i}.png'
  zz.write(file,str(i)+'_'+r['name']+'.png')
  pdf.new_page(width=1152,height=647.68).insert_image(m.Rect(0,0,1152,647.68),filename=str(file))
  changes[f'ppt/media/image{26+i}.png']=file.read_bytes()
  a,b=[(365,1543),(398,1417),(354,991),(0,1156)][i-1]
  old=f"{r['name']}. From {r['nodes'][1][0]} with 35 plots, follow the selected sewer {r['distance']} m to {r['nodes'][2][0]} with {r['total']} plots."
  new=f"{r['name']}. From {r['nodes'][0][0]}, the first 35 plots contribute at {a:,} m. The 277-plot threshold is reached at {b:,} m. The receiving manhole has {r['total']} plots including {r['total']-277} above the threshold."
  for k in [f'ppt/slides/slide{i+6}.xml',f'ppt/notesSlides/notesSlide{i+6}.xml']:
   changes[k]=z.read(k).replace(old.encode(),new.encode())
 for x in z.infolist():dst.writestr(x,changes.get(x.filename,z.read(x)))
pdf.save(d/'Cumulative_Maps.pdf',deflate=True)
app=Dispatch('PowerPoint.Application');deck=app.Presentations.Open(str(out),True,False,False)
try:
 print(deck.Slides.Count,deck.Slides(6).TimeLine.MainSequence.Count)
 for i in range(7,11):
  deck.Slides(i).Export(str(d.parent/'working'/f'result{i}.png'),'PNG',480,272)
finally:deck.Close()
