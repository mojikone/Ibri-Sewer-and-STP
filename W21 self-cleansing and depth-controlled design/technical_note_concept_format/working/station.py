from qgis.core import *
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor,QFont
from pathlib import Path
import re
a=QgsApplication([],False);a.initQgis()
p=QgsProject.instance();q=Path('qgis').resolve()
assert p.read(str(q/'Ibri_SC1_design_maps.qgz'))
for l in p.mapLayers().values():
 if l.name().startswith(('S ','F ')):
  s=QgsMarkerSymbol.createSimple({'name':'circle','size':'1.25','color':'#B63621','outline_color':'#FFFFFF','outline_width':'0.10'})
  l.setRenderer(QgsSingleSymbolRenderer(s))
for lay in p.layoutManager().layouts():
 n=int(lay.name()[:2])
 if n<2:continue
 for i in list(lay.items()):
  if isinstance(i,QgsLayoutItemMap):i.setLayerStyleOverrides({});i.refresh()
  if not isinstance(i,QgsLayoutItemLabel):continue
  t=i.text();x,y=i.pos().x(),i.pos().y()
  if 'added lifts' in t:
   i.setText(t.split('   /')[0]);i.attemptMove(QgsLayoutPoint(x+40,y-6));i.attemptResize(QgsLayoutSize(57.5,10))
   i.setHAlign(Qt.AlignHCenter);i.setFont(QFont('Arial',17,QFont.Bold));i.setFontColor(QColor('#143D55'))
  elif t.startswith(('S ','F ')):
   i.attemptResize(QgsLayoutSize(40,10));i.setFont(QFont('Arial',11,QFont.Bold))
  elif 'maximum depth' in t:i.setText(t.split('   /')[0])
  elif 'Added lift' in t:i.setText('●  Station');i.setFontColor(QColor('#B63621'))
  elif any(k in t for k in ['Retained lift','Fixed pump','Plant inlet']):lay.removeLayoutItem(i);continue
  elif n==4 and y>259 and y<390:print(t)
  i.refresh()
 lay.refresh()
 opt=QgsLayoutExporter.ImageExportSettings();opt.dpi=260
 assert QgsLayoutExporter(lay).exportToImage(str(q/f'A{n}.png'),opt)==0
 print(n,flush=True)
p.write(str(q/'Ibri_Station_Comparisons.qgz'))
