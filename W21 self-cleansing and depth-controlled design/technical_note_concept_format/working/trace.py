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

