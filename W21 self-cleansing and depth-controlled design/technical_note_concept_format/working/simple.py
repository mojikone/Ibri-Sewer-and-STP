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
ob,oe,om=render(overview,QgsRectangle(429400,2554450,480000,2583700),909,550,310)
import csv
outlets={int(t['Route']):t['Outlet_pipe'] for t in csv.DictReader(open(d/'Connections.csv'))}
for i,r in enumerate(data,1):
 group=pr.layerTreeRoot().addGroup(r['name'])
 def L(key,*args):return layer('r'+str(i)+'_'+key,*args)
 pts=L('points','Manholes','points')
 ls=[L('route','Selected gravity route',nav,None,.74,True),L('route','Route casing','white',None,1.28,True),L('outlet','Outlet pipe',nav,None,.74,True),L('branches','Contributing branches','#738897',None,.34,True),L('other','Neighbouring sewers','#ABB6BB',None,.29,True),L('plots1','First 35 plots',blue,'#FFFFFF',.12),L('plots2','Additional 242 plots',orange,'#FFFFFF',.12),L('plots3','Additional connections at threshold','#E6EAEC','#FFFFFF',.14),L('context','Other plots','#E6EAEC','#FFFFFF',.14)]

 x0,y0,x1,y1=r['bounds'];cx=(x0+x1)/2;cy=(y0+y1)/2
 rad=max(math.hypot(v.x()-cx,v.y()-cy) for l in [ls[0],ls[2],ls[3],*ls[5:8]] for f in l.getFeatures() for v in f.geometry().vertices())*1.12
 b=QgsRectangle(cx-rad,cy-rad,cx+rad,cy+rad)
 m,ext,mu=render(ls,b,876,876)
 pic=QImage(3600,2024,QImage.Format_RGB32);pic.fill(Qt.white)
 p=QPainter(pic);p.scale(2,2);p.setRenderHint(QPainter.Antialiasing)

 ptsline=r['line']
 idx=min(range(len(ptsline)),key=lambda j:math.dist(ptsline[j],r['nodes'][1][1:]))
 def length(k):return round(sum(math.dist(u,v) for u,v in zip(ptsline[:k],ptsline[1:])))
 txt(40,73,r['name'],43,nav,True)
 txt(1750,73,'1.5 Pa',44,teal,True,1)
 line(40,101,1750,101,teal,3)
 p.drawImage(QRectF(10,143,909,550),ob)
 ax,ay=10+(cx-oe.xMinimum())/om,143+(oe.yMaximum()-cy)/om
 R=max(19,rad/om)
 X,Y=1340,559
 th=math.atan2(Y-ay,X-ax)
 for c,w in [('white',8),(teal,3)]:
  line(ax+R*math.cos(th),ay+R*math.sin(th),X,Y,c,w)
  p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor(c),w));p.drawEllipse(QPointF(ax,ay),R,R)
 clip=QPainterPath();clip.addEllipse(QPointF(X,Y),438,438)
 p.save();p.setClipPath(clip)
 p.drawImage(QRectF(X-438,Y-438,876,876),m)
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
  dot(x,y,14,blue if j==1 else '#C96500',sw=4)

 p.restore();p.setPen(QPen(QColor(teal),3));p.setBrush(Qt.NoBrush);p.drawPath(clip)
 txt(1732,164,'N',22,nav,True,.5);arrow(1732,195,-90,18)
 for xx,yy,u,v in [(53,706,om,5000),(1630,949,mu,500 if mu>3.1 else 200)]:
  for k in range(2):rect(xx+k*v/u/2,yy,v/u/2,6,nav if k==0 else '#9BB0B7')
  txt(xx+v/u/2,yy-6,'5 km' if v==5000 else str(v)+' m',17,nav,False,.5)
 for j,(t,col,num) in enumerate([('First 35 plots',blue,length(idx)),('First 277 plots',orange,length(len(ptsline)))]):
  yy=812+j*95
  rect(63,yy-35,46,40,col)
  txt(143,yy,t,38,nav,True)
  txt(831,yy,f'{num:,} m' if num else '0 m at start',41,nav,True,1)
 line(62,852,830,852,'#DAE2E4',2)
 p.end();pic.save(str(d/f'Simple_{i}.png'));pic.scaledToWidth(730,Qt.SmoothTransformation).save(str(d.parent/'working'/f'simp{i}.png'))

