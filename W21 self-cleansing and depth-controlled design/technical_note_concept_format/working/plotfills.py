from qgis.core import *
from qgis.PyQt.QtGui import *
from qgis.PyQt.QtCore import *
from pathlib import Path
app=QgsApplication([],False);app.initQgis()
QFontDatabase.addApplicationFont('C:/Windows/Fonts/arial.ttf');pr=QgsProject.instance()
ls=[]
for k,n,c in [('Future','Proposed plots','#E49A36'),('Existing','Existing plots','#006A83'),('boundary','Project boundary','#243B50')]:
 l=QgsVectorLayer(str(Path('qgis/Flow2031_Fills.gpkg').resolve())+'|layername='+k,n,'ogr')
 assert l.isValid()
 sym=QgsFillSymbol.createSimple({'color':c,'outline_style':'no'} if k!='boundary' else {'style':'no','outline_color':c,'outline_width':'0.22'})
 if k!='boundary':sym.symbolLayer(0).setStrokeStyle(Qt.NoPen)
 l.setRenderer(QgsSingleSymbolRenderer(sym));pr.addMapLayer(l);ls.insert(0,l)
pr.setCrs(l.crs())
s=QgsMapSettings();s.setLayers(ls);s.setDestinationCrs(l.crs());s.setOutputSize(QSize(3200,1810));s.setOutputDpi(480);s.setBackgroundColor(QColor('white'))
ext=l.extent();ext.scale(1.04);s.setExtent(ext)
pr.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext,l.crs()))
pr.write(str(Path('qgis/Flow2031_Fills.qgz').resolve()))
j=QgsMapRendererParallelJob(s);j.start();j.waitForFinished()
im=QImage(3200,1980,QImage.Format_RGB32);im.fill(Qt.white)
p=QPainter(im);p.drawImage(0,0,j.renderedImage());p.setRenderHint(QPainter.Antialiasing)
nav=QColor('#243B50')
def label(x,y,t,h=53):
 f=QFont('Arial');f.setPixelSize(h);p.setFont(f);p.setPen(nav);p.drawText(x,y,t)
for x,c,t in [(50,'#006A83','Existing plots (16,752)'),(840,'#E49A36','Proposed plots (54,644)'),(1700,None,'Project boundary')]:
 p.setPen(QPen(nav,5) if not c else Qt.NoPen);p.setBrush(QColor(c or 'white'));p.drawRect(x,1870,85,53);label(x+111,1916,t)
w=round(5000/s.mapUnitsPerPixel())
for i in range(2):p.setPen(QPen(nav,4));p.setBrush(nav if i==0 else QColor('white'));p.drawRect(2410+i*w,1890,w,27)
label(2400,1870,'0',46);label(2398+w,1870,'5',46);label(2378+2*w,1870,'10 km',46)
label(3055,107,'N',59);p.setBrush(nav);p.drawPolygon(QPolygon([QPoint(3077,127),QPoint(3037,270),QPoint(3077,237),QPoint(3117,270)]))
p.end();im.save('qgis/Flow2031_Fills.png');im.scaledToWidth(750,Qt.SmoothTransformation).save('working/previewFill.png')


