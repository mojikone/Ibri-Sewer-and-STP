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
cands=[]
for a in D:
 if C[a]!=35:continue
 b=a
 while b in D and C[b]<277:b=next(iter(G[b]))
 if b not in D:continue
 s=sub(b)
 cands.append((b,a,C[b],len(s-D),round(sum(top.loc[path(a,b)[:-1],'length_m'])),*map(round,mh.loc[b,['x','y']]),mh.loc[b,'new']))
print(len(cands));print(*sorted(cands,key=lambda r:r[2])[:24],sep='\n')
