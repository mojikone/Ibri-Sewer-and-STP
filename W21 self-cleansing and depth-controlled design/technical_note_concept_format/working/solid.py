import geopandas as g,shapely
for k in ['Future','Existing','boundary']:
 a=g.read_file('qgis/Flow2031.gpkg',layer=k)
 if k!='boundary':
  x=shapely.union_all(a.geometry.array,grid_size=.001)
  a=g.GeoDataFrame(geometry=[x],crs=a.crs).explode(index_parts=False)
  a=a[a.geom_type=='Polygon']
 a.to_file('qgis/Flow2031_Fills.gpkg',layer=k)

