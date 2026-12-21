from qgis.core import *
from qgis.PyQt.QtGui import *
from qgis.PyQt.QtCore import *
from pathlib import Path
import json,math
app=QgsApplication([],False);app.initQgis()
d=Path('Route_details').resolve()
data=json.load(open(d/'routes.json'))
pr=QgsProject.instance();pr.setCrs(QgsCoordinateReferenceSystem('EPSG:32640'));pr.setFilePathStorage(Qgis.FilePathType.Relative)
blue='#1676BB';orange='#F6A63A';nav='#103845';teal='#006D72';grey='#51656D'
def layer(k,name,col,stroke=None,w=.1,line=False):
 l=QgsVectorLayer(str(d/'Routes.gpkg')+'|layername='+k,name,'ogr');assert l.isValid()
 if line:
  sym=QgsLineSymbol.createSimple({'line_color':col,'line_width':str(w),'capstyle':'round','joinstyle':'round'})
 elif col=='points':sym=QgsMarkerSymbol.createSimple({'color':nav,'outline_color':'white','size':'3'})
 else:sym=QgsFillSymbol.createSimple({'color':col,'outline_color':stroke,'outline_width':str(w)})
 l.setRenderer(QgsSingleSymbolRenderer(sym));pr.addMapLayer(l,False);group.addLayer(l)
 return l
def render(layers,b,W,H,dpi=300):
 s=QgsMapSettings();s.setDestinationCrs(pr.crs());s.setLayers(layers);s.setOutputSize(QSize(W*2,H*2));s.setOutputDpi(dpi);s.setExtent(b);s.setBackgroundColor(QColor('white'))
 j=QgsMapRendererParallelJob(s);j.start();j.waitForFinished();return j.renderedImage(),s.visibleExtent(),s.mapUnitsPerPixel()*2
def txt(x,y,t,size,color=nav,bold=False,align=0):
 f=QFont('Arial');f.setPixelSize(size);f.setBold(bold);p.setFont(f);p.setPen(QColor(color))
 width=QFontMetricsF(f).horizontalAdvance(t)
 if x+width*(1-align)>1795:print('edge',t,width)
 p.drawText(QPointF(x-width*align,y),t)
def rect(x,y,w,h,col):p.fillRect(QRectF(x,y,w,h),QColor(col))
def dot(x,y,r,c,outline='white',sw=3):
 p.setPen(QPen(QColor(outline),sw));p.setBrush(QColor(c));p.drawEllipse(QPointF(x,y),r,r)
def line(x,y,X,Y,c,w):p.setPen(QPen(QColor(c),w));p.drawLine(QPointF(x,y),QPointF(X,Y))
def arrow(x,y,theta,r):
 p.save();p.translate(x,y);p.rotate(theta);p.setPen(QPen(QColor('white'),1.7));p.setBrush(QColor(nav));p.drawPolygon(QPolygonF([QPointF(r,0),QPointF(-r,-.7*r),QPointF(-.55*r,0),QPointF(-r,.7*r)]));p.restore()
src=QgsProject()
assert src.read(str(Path('qgis/Ibri_SC1_design_maps.qgz').resolve()))
for j,tau in enumerate(['1','1.5']):
 layers=[src.mapLayersByName(n)[0] for n in ['Settlements','DN200 '+tau+' Pa plot screen','Study boundary','Road centrelines']]
 m,e,u=render(layers,QgsRectangle(430700,2555700,478900,2582800),1296,729,450)
 m.save(str(Path('working')/f'zoom{j}.png'))
