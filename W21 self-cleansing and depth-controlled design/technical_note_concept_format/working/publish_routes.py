from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
from win32com.client import Dispatch
import pymupdf as m,json
d=Path('Route_details').resolve()
src=Path('Ibri_Self_Cleansing_Animated.pptx').resolve()
out=d/'Ibri_SC1_Route_Examples.pptx'
app=Dispatch('PowerPoint.Application')
deck=app.Presentations.Open(str(src),True,False,False)
pdf=m.open()
try:
 with ZipFile(d/'Ibri_Route_Images.zip','w',ZIP_DEFLATED) as zz:
  for i,item in enumerate(json.load(open(d/'routes.json')),1):
   file=d/f'Route_{i}.png'
   zz.write(file,f"{i}_{item['name']}.png")
   pg=pdf.new_page(width=1152,height=647.68);pg.insert_image(pg.rect,filename=str(file))
   s=deck.Slides.Add(6+i,12)
   s.Name=item['name']
   shape=s.Shapes.AddPicture(str(file),0,-1,0,0,deck.PageSetup.SlideWidth,deck.PageSetup.SlideHeight)
   shape.AlternativeText=f"{item['name']}. From {item['nodes'][1][0]} with 35 plots, follow the selected sewer {item['distance']} m to {item['nodes'][2][0]} with {item['total']} plots."
   for o in s.NotesPage.Shapes:
    if o.Type==14 and o.PlaceholderFormat.Type==2:o.TextFrame.TextRange.Text=shape.AlternativeText+'\rSources\rSC1 concept network, 2056. Ibri 2031 peak flow screening and Haya Water Table 8 (2016). The split at 277 illustrates the threshold. Plots entering at the same junction have no physical sequence.'
 deck.SaveAs(str(out),24)
finally:deck.Saved=True;deck.Close()
pdf.save(d/'Ibri_Route_Examples.pdf',deflate=True)
assert len(m.open(d/'Ibri_Route_Examples.pdf'))==4
deck=app.Presentations.Open(str(out),True,False,False)
try:
 print(deck.Slides.Count,[(e.EffectType,e.Timing.TriggerType) for e in deck.Slides(6).TimeLine.MainSequence])
 for i in range(7,11):deck.Slides(i).Export(str(d.parent/'working'/f'new{i}.png'),'PNG',690,391)
finally:deck.Close()
with ZipFile(d/'Ibri_Drainage_Check.zip','w',ZIP_DEFLATED) as zz:
 for f in ['Routes.gpkg','Routes.qgz','Connections.csv','routes.json']:zz.write(d/f,f)
