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
overview=[src.mapLayersByName(n)[0] for n in ['Settlements','DN200 1.5 Pa plot screen','Study boundary','Road centrelines']]
ob,oe,om=render(overview,QgsRectangle(429400,2554450,480000,2583700),900,524,310)
import csv
outlets={int(t['Route']):t['Outlet_pipe'] for t in csv.DictReader(open(d/'Connections.csv'))}
for i,r in enumerate(data,1):
 group=pr.layerTreeRoot().addGroup(r['name'])
 def L(key,*args):return layer('r'+str(i)+'_'+key,*args)
 pts=L('points','Manholes','points')
 ls=[L('route','Selected gravity route',nav,None,.74,True),L('route','Route casing','white',None,1.28,True),L('outlet','Outlet pipe',nav,None,.74,True),L('branches','Contributing branches','#007770',None,.44,True),L('other','Neighbouring sewers','#919FA8',None,.30,True),L('plots1','First 35 plots',blue,'#FFFFFF',.12),L('plots2','Additional 242 plots',orange,'#FFFFFF',.12),L('plots3','Additional connections at threshold','#FFE8BC','#A65800',.33),L('context','Other plots','#E6EAEC','#FFFFFF',.14)]

 x0,y0,x1,y1=r['bounds'];cx=(x0+x1)/2;cy=(y0+y1)/2
 rad=max(math.hypot(v.x()-cx,v.y()-cy) for l in [ls[0],ls[2],ls[3],*ls[5:8]] for f in l.getFeatures() for v in f.geometry().vertices())*1.19
 b=QgsRectangle(cx-rad,cy-rad,cx+rad,cy+rad)
 m,ext,mu=render(ls,b,760,760)
 pic=QImage(3600,2024,QImage.Format_RGB32);pic.fill(Qt.white)
 p=QPainter(pic);p.scale(2,2);p.setRenderHint(QPainter.Antialiasing)
 txt(42,43,'IBRI    /    SC1–2056    /    2031 PEAK FLOW',21,teal,True)
 txt(42,102,r['name'],42,nav,True)
 txt(1756,48,'DN200     /     0.50% gradient     /     1.5 Pa',25,teal,True,1)
 txt(1756,101,f"{r['distance']:,} m along the sewer from A to B",32,nav,True,1)
 line(42,126,1757,126,teal,3)
 txt(46,172,'DN200 sewers by upstream plot count',27,nav,True)
 p.drawImage(QRectF(39,198,900,524),ob)
 ax,ay=39+(cx-oe.xMinimum())/om,198+(oe.yMaximum()-cy)/om
 R=max(19,rad/om)
 X,Y=1362,530
 th=math.atan2(Y-ay,X-ax)
 for c,w in [('white',8),(teal,3)]:
  line(ax+R*math.cos(th),ay+R*math.sin(th),X,Y,c,w)
  p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor(c),w));p.drawEllipse(QPointF(ax,ay),R,R)
 clip=QPainterPath();clip.addEllipse(QPointF(X,Y),380,380)
 p.save();p.setClipPath(clip)
 p.drawImage(QRectF(X-380,Y-380,760,760),m)
 def xy(x,y):return X+(x-cx)/mu,Y-(y-cy)/mu
 coords=[xy(*z) for z in r['line']]
 loc=[xy(x,y) for n,x,y in r['nodes']]
 gap=0
 for u,v in zip(coords,coords[1:]):
  l=math.dist(u,v);gap+=l
  if gap>70 and l>12:
   mid=[(xx+yy)/2 for xx,yy in zip(u,v)]
   if min(math.dist(mid,z) for z in loc)>39:
    arrow(*mid,math.degrees(math.atan2(v[1]-u[1],v[0]-u[0])),11);gap=0
 for j,(x,y) in enumerate(loc):
  if j==0:
   if r['head']:dot(x,y,8,nav)
   continue
  dot(x,y,20,blue if j==1 else '#AE5000')
  txt(x,y+8,'AB'[j-1],23,'white',True,.5)

 p.restore();p.setPen(QPen(QColor(teal),4));p.setBrush(Qt.NoBrush);p.drawPath(clip)
 txt(1705,185,'N',21,nav,True,.5);arrow(1705,215,-90,18)
 rect(39,679,900,54,'white')
 for xx,yy,u,v in [(55,706,om,5000),(1610,893,mu,500 if mu>3.2 else 200)]:
  for k in range(2):rect(xx+k*v/u/2,yy,v/u/2,6,nav if k==0 else '#9BB0B7')
  txt(xx+v/u/2,yy-6,'5 km' if v==5000 else str(v)+' m',17,nav,False,.5)
 for xx,c,t in [(217,'#BC4828','1–276 plots'),(447,'#175675','277 or more'),(691,'#A2ACB1','No plots')]:
  line(xx,703,xx+35,703,c,5);txt(xx+46,710,t,21)
 line(42,746,930,746,'#CBD8DA',2)
 for j,col in enumerate([blue,'#AD5100']):
  yy=796+65*j
  dot(63,yy-9,20,col);txt(63,yy-1,'AB'[j],22,'white',True,.5)
  txt(100,yy,r['nodes'][j+1][0],25,nav,True)
  txt(321,yy,'35 plots' if j==0 else str(r['total'])+' plots',26,col,True)
  txt(489,yy,'Haya example at 3.40 L/s (0.51%)' if not j else 'First outlet above 277 plots',24)
 txt(45,916,'At 0.50%, Ibri needs 277 plots for 3.63 L/s. All coloured plots drain to B.',23,nav,True)
 line(42,942,1757,942,'#CBD8DA',2)
 for x,c,t in [(45,blue,'First 35 plots'),(253,orange,'Next 242 plots'),(482,'#FFE8BC',str(r['total']-277)+' extra plots at B')]:
  rect(x,967,25,25,c);txt(x+34,987,t,21)
 for x,c,t in [(751,nav,'Selected route'),(1000,'#007770','Feeder sewers'),(1251,'#919FA8','Other sewers')]:
  line(x,980,x+38,980,c,5);txt(x+49,987,t,21)
 rect(1500,967,25,25,'#E6EAEC');txt(1535,987,'Other plots',21)
 p.end();pic.save(str(d/f'Route_{i}.png'));pic.scaledToWidth(930,Qt.SmoothTransformation).save(str(d.parent/'working'/f'cc{i}.png'))
pr.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(oe,pr.crs()))
pr.write(str(d/'Routes.qgz'))

