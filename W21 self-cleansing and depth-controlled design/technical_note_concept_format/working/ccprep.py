from pathlib import Path
import pandas as pd, geopandas as g,networkx as nx,numpy as np
base=Path('../minimum_grade_ladders_diameter_adjusted/results')
w20=next(Path('../..').glob('W20*'))
q='qgis/Ibri_SC1_design_maps.gpkg'
pipes=g.read_file(q,layer='dn200_plots').set_index('pipe')
mh=pd.read_csv(w20/'results/W18_reference_SC1-2056/named/nodes.csv').set_index('id')
top=pd.read_csv(base/'SC1-2056_S4_1Pa/pipes.csv').set_index('up')
cnt=pd.read_csv(base/'plot_assignments.csv').set_index('node').connected_plots.to_dict()
G=nx.DiGraph(zip(top.index,top.dn))
C={n:cnt.get(n,0) for n in G}
for n in nx.topological_sort(G):
 for v in G[n]: C[v]+=C[n]
D={n for n,r in top.iterrows() if r.label in pipes.index}
assert all(C[n]==pipes.at[top.at[n,'label'],'plots'] for n in D)
def path(a,b):return nx.shortest_path(G,a,b)
def sub(n):return nx.ancestors(G,n)|{n}
p=g.read_file(w20/'gis/W18_plots_2026_2100.shp',columns=['SETTLE','STATUS','MH_W18','NETWORK'])
inside=p.centroid.within(g.read_file(q,layer='boundary').geometry.union_all())
p['node']=p.MH_W18.where(inside & p.NETWORK.eq('connected'),-1)
assert p[p.node!=-1].groupby('node').size().to_dict()=={n:v for n,v in cnt.items() if v}
pairs=[(7692,1767),(5443,36354),(197,2250),(18341,32579)]
for a,b in pairs:
 w=p[p.node.isin(sub(b))]
 print(a,b,mh.at[a,'new'],w.SETTLE.value_counts().to_dict(),w.total_bounds,[(n,C[n],cnt.get(n,0)) for n in G.predecessors(b)],cnt.get(b),len(w))
import json,shapely
from shapely.geometry import Point,LineString,box
dest=Path('Route_details');dest.mkdir(exist_ok=True)
db=dest/'Routes.gpkg'
info=[]
allpipes=g.read_file(q,layer='alignment')
links=pd.read_csv(w20/'results/W18_reference_SC1-2056/named/links.csv').set_index('old')
assert max(dict(G.out_degree()).values())==1
p['source_id']=p.index
audit=[]
for i,(a,b) in enumerate(pairs,1):
 s=sub(b);A=sub(a);ab=path(a,b)
 lengths={n:float(top.at[n,'length_m']) for n in s}
 dist={n:sum(lengths[k] for k in path(n,b)[:-1]) for n in s}
 head=max(A,key=lambda n:dist[n]);route=path(head,b)
 col=p[p.node.isin(s)].copy()
 col['group_id']=np.where(col.node.isin(A),1,2)
 col['distance']=col.node.map(dist)
 excess=col[col.group_id==2].sort_values(['distance','node'],kind='stable').head(C[b]-277).index
 col.loc[excess,'group_id']=3
 assert (col.group_id==1).sum()==35 and (col.group_id==2).sum()==242
 def pt(n):return Point(mh.at[n,'x'],mh.at[n,'y'])
 def geom(n):
  l=pipes.at[top.at[n,'label'],'geometry']
  if l.geom_type=='MultiLineString':l=shapely.line_merge(l)
  if Point(l.coords[-1]).distance(pt(n))<Point(l.coords[0]).distance(pt(n)):l=shapely.reverse(l)
  assert Point(l.coords[0]).distance(pt(n))<1
  return l
 line=LineString([xy for n in route[:-1] for xy in geom(n).coords])
 print(i,head,mh.at[head,'new'],dist[head],line.length,dist[a],[(round(pt(k).x),round(pt(k).y)) for k in [head,a,b]])
 bounds=shapely.union_all([box(*col.total_bounds),line]).bounds
 assert all(n in D and G.out_degree(n)==1 and nx.has_path(G,n,b) for n in s)
 assert len(col)==C[b] and max(C[n] for n in s-{b})<277
 for n in s:
  item=links.loc[top.at[n,'label']]
  assert (item.from_mh,item.to_mh)==(mh.at[n,'new'],mh.at[top.at[n,'dn'],'new']),(item.old if 'old' in item else n,item.from_mh,mh.at[n,'new'])
 for idx,v in col.iterrows():
  flow=path(v.node,b)
  assert (a in flow)==(v.group_id==1)
  audit.append([i,idx,mh.at[v.node,'new'],v.group_id,mh.at[b,'new'],links.at[top.at[b,'label'],'new'],' > '.join(mh.at[n,'new'] for n in flow)])
 def save(l,n):l.to_file(db,layer=f'r{i}_'+n,driver='GPKG')
 region=box(*bounds).buffer(1500)
 bg=p[p.intersects(region)&~p.index.isin(col.index)]
 assert not bg.node.isin(s).any()
 save(bg[['geometry']],'context')
 other=allpipes[allpipes.intersects(region)&~allpipes.label.isin(top.loc[list(s),'label'])].copy()
 save(other[['label','geometry']],'other')
 save(layerB if False else g.GeoDataFrame({'pipe':[links.at[top.at[b,'label'],'new']]},geometry=[geom(b)],crs=p.crs),'outlet')
 for k in [1,2,3]:save(col[col.group_id==k],'plots'+str(k))
 def layer(ns):return g.GeoDataFrame({'node':ns,'plots':[C[n] for n in ns]},geometry=[geom(n) for n in ns],crs=p.crs)
 save(layer(list(s-set(route))),'branches')
 save(layer(route[:-1]),'route')
 save(g.GeoDataFrame({'point':['H','A','B'],'label':[mh.at[n,'new'] for n in [head,a,b]],'plots':[C[n] for n in [head,a,b]]},geometry=[pt(k) for k in [head,a,b]],crs=p.crs),'points')
 info.append(dict(name=['Ibri','Ad Dariz','Wadi al Mankas and Al Jibayyah','Bat'][i-1],bounds=bounds,total=int(C[b]),distance=round(dist[a]),head=round(dist[head]-dist[a]),nodes=[(mh.at[n,'new'],pt(n).x,pt(n).y) for n in [head,a,b]],line=list(line.coords)))
json.dump(info,open(dest/'routes.json','w'))
g.read_file(q,layer='boundary').to_file(db,layer='boundary')

pd.DataFrame(audit,columns=['Route','Source_FID','Connection','Group','Outlet_MH','Outlet_pipe','Model_path_to_B']).to_csv(dest/'Connections.csv',index=False)
