from qgis.core import *
from qgis.PyQt.QtGui import *
from qgis.PyQt.QtCore import *
from pathlib import Path
import json,math
app=QgsApplication([],False);app.initQgis()
d=Path('Plot_routes').resolve()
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
group=pr.layerTreeRoot().addGroup('Ibri')
bound=layer('boundary','Project boundary','#E6F0F1','#59777F',.27)
bb=bound.extent();bb.scale(1.08)
inset,ie,im=render([bound],bb,330,186,210)
for i,r in enumerate(data,1):
 group=pr.layerTreeRoot().addGroup(r['name'])
 def L(key,*args):return layer('r'+str(i)+'_'+key,*args)
 pts=L('points','Manholes','points')
 ls=[L('route','Selected gravity route',nav,None,.74,True),L('route','Route casing','white',None,1.28,True),L('branches','Contributing branches','#809499',None,.22,True),L('plots1','First 35 plots',blue,'#FFFFFF',.12),L('plots2','Additional 242 plots',orange,'#FFFFFF',.12),L('plots3','Additional connections at threshold','#E5E9EB','#59686C',.33),L('context','Other plots','#E6EAEC','#FFFFFF',.14)]
 b=QgsRectangle(*r['bounds']);b.scale(1.344)
 if i==1:b=QgsRectangle(b.xMinimum(),b.yMinimum()+170,b.xMaximum(),b.yMaximum()+170)
 if i==4:b=QgsRectangle(b.xMinimum()-280,b.yMinimum()+125,b.xMaximum()-280,b.yMaximum()+125)
 m,ext,mu=render(ls,b,1190,995)
 pic=QImage(3600,2500,QImage.Format_RGB32);pic.fill(Qt.white)
 p=QPainter(pic);p.scale(2,2);p.setRenderHint(QPainter.Antialiasing)
 def xy(x,y):return 40+(x-ext.xMinimum())/mu,151+(ext.yMaximum()-y)/mu
 p.drawImage(QRectF(40,151,1190,995),m)
 p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor('#D6DFE1'),1.5));p.drawRect(QRectF(40,151,1190,995))
 txt(42,43,'IBRI    /    SC1–2056    /    DN200 GRAVITY SEWERS',21,teal,True)
 txt(40,109,r['name'],46,nav,True)
 txt(1755,43,f'ROUTE   0{i}   /   04',21,teal,True,1)
 txt(1755,102,'35 and 277 contributing plots',32,nav,True,1)
 line(40,130,1758,130,teal,3)
 coords=[xy(*z) for z in r['line']]
 loc=[xy(x,y) for n,x,y in r['nodes']]
 gap=0
 for u,v in zip(coords,coords[1:]):
  l=math.dist(u,v);gap+=l
  if gap>98 and l>12:
   mid=[(xx+yy)/2 for xx,yy in zip(u,v)]
   if min(math.dist(mid,z) for z in loc)>39:
    arrow(*mid,math.degrees(math.atan2(v[1]-u[1],v[0]-u[0])),11);gap=0
 for j,(x,y) in enumerate(loc):
  if j==0:
   if r['head']:dot(x,y,8,nav)
   continue
  dot(x,y,20,blue if j==1 else '#AE5000')
  txt(x,y+8,'AB'[j-1],23,'white',True,.5)
 rect(1158,163,58,84,'white');txt(1187,191,'N',21,nav,True,.5);arrow(1187,216,-90,17)
 dist=100 if mu<1.3 else 200
 rect(50,1085,dist/mu+45,53,'white')
 for k in [0,1]:rect(66+k*dist/mu/2,1120,dist/mu/2,7,nav if k==0 else '#9BB1B7')
 txt(65,1112,'0',17);txt(70+dist/mu,1112,str(dist)+' m',17,nav,False,1)
 x=1270
 txt(x,187,'DN200 at 0.50% and 1.5 Pa',30,nav,True)
 txt(x,232,'Haya 2016',24,teal,True)
 txt(x,269,'35 units produce a peak flow of 3.40 L/s.',23)
 txt(x,300,'The calculated gradient is 0.51%.',22)
 txt(x,344,'Ibri 2031',24,teal,True)
 txt(x,377,'At an average of 0.00369 L/s per plot,',22)
 txt(x,406,'277 plots give a peak flow of 3.63 L/s.',22)
 line(x,430,1755,430,'#C7D6D8',2)
 for j,(col,t) in enumerate([(blue,'35 plots draining to A'),(orange,'242 more plots to reach 277'),('#E6EAEC','Other plots')]):
  y=459+j*42;rect(x,y,26,26,col);txt(x+42,y+22,t,23,nav,j<2)
 line(x,604,x+30,604,nav,5);arrow(x+23,604,0,9);txt(x+42,612,'Selected route and flow direction',22)
 line(x,646,x+29,646,'#809499',2);txt(x+42,654,'Contributing branches',22)
 line(x,686,1755,686,'#C7D6D8',2)
 txt(x,737,f"{r['distance']:,} m from A to B",33,nav,True)
 for j in [1,2]:
  y=784+(j-1)*47;dot(x+15,y-8,17,blue if j==1 else '#AE5000')
  txt(x+15,y-1,'AB'[j-1],19,'white',True,.5);txt(x+46,y,r['nodes'][j][0],23)
  txt(1754,y,str(35 if j==1 else r['total'])+' plots',23,nav,True,1)
 txt(x,880,'B first exceeds 277 plots on this route.',22)
 txt(x,912,f"The {r['total']-277} extra plots have dark grey outlines.",22)
 p.drawImage(QRectF(1345,947,330,186),inset)
 _,xx,yy=r['nodes'][1];dot(1345+(xx-ie.xMinimum())/im,947+(ie.yMaximum()-yy)/im,8,'#B23822',sw=2)
 line(40,1169,1758,1169,'#BDCBCD',2)
 txt(41,1207,'Ibri SC1 concept network, 2056 capacity. Haya Table 8 assumes six people per unit. The Ibri estimate distributes the 2031 flow equally across plots.',20,grey)
 txt(1754,1207,'WGS 84 / UTM 40N',19,grey,False,1)
 p.end();pic.save(str(d/f'Wide_Route_0{i}.png'));pic.scaledToWidth(800,Qt.SmoothTransformation).save(str(d.parent/'working'/f'wide{i}.png'))
pr.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(bb,pr.crs()))


