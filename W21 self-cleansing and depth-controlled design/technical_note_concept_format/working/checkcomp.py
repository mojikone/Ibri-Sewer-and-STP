from win32com.client import Dispatch
from pathlib import Path
w=Path('working').resolve()
out=Path('Route_details/Ibri_SC1_Seven_Slides.pptx').resolve()
deck=Dispatch('PowerPoint.Application').Presentations.Open(str(out),True,False,False)
def preview(n):s.Export(str(w/f'compact{n}.png'),'PNG',860,487)
try:
 for i,s in enumerate(deck.Slides,1):
  seq=s.TimeLine.MainSequence
  print(i,s.Shapes('TextBox 3').TextFrame.TextRange.Text[:42] if i>1 else '',seq.Count,[(j,e.Shape.Name) for j,e in enumerate(seq) if e.Timing.TriggerType==1])
  preview(i)
  if i==2:s.Shapes('Design criteria').Visible=0;preview('time')
  if i==3:
   for e in seq:
    if e.Exit:e.Shape.Visible=0
   preview('route');s.Shapes('Ibri 35 and 277 plots').Visible=0;preview('screen');s.Shapes('DN200 network screening').Visible=0;preview('table')
  if i==4:s.Shapes('Mara design basis').Visible=0;preview('ladder')
  if i==5:
   for e in seq:
    if e.Exit:e.Shape.Visible=0
   for j in range(8,0,-1):
    preview('map'+str(j));s.Shapes('Station pair '+str(j)).Visible=0
finally:deck.Saved=True;deck.Close()
