from zipfile import ZipFile
from pathlib import Path
from PIL import Image
import docx
for name,k,out in [('Ibri_Table8_Comparison_Auto',8,'Ibri_Station_Maps'),('Ibri_2031_Plot_Map',9,'Ibri_Plot_and_Station_Maps')]:
 files={f'word/media/image{k+i}.png':Path(f'qgis/A{i+2}.png').read_bytes() for i in range(3)}
 with ZipFile(name+'.docx') as z,ZipFile(out+'.docx','w') as dst:
  for a in z.infolist():dst.writestr(a,files.get(a.filename,z.read(a)))
 with ZipFile(name+'.docx') as z,ZipFile(out+'.docx') as dst:
  assert set(x for x in z.namelist() if z.read(x)!=dst.read(x))==set(files)
for i in range(8):
 im=Image.open(f'qgis/A{2+i//3}.png')
 for j in range(2):
  x=8+143.5*j;y=57+112*(i%3)
  im.crop(tuple(round(v*260/25.4) for v in [x,y,x+137.5,y+78])).save(f'working/map{i}{j}.png')
im=Image.open('working/r4.png')
for j in range(2):
 x=77+2035*j
 im.crop((x,420,x+1930,2147)).save(f'working/screen{j}.png')

