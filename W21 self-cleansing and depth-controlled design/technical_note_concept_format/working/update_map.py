from pathlib import Path
import json
import math
import re
import shutil
import sys
from qgis.core import QgsApplication, QgsProject, QgsLayoutItemLabel, QgsLayoutExporter, QgsRendererCategory
from qgis.PyQt.QtCore import Qt

stage=Path(sys.argv[1])
source=Path(sys.argv[2])
folder=stage/"qgis"
folder.mkdir(exist_ok=True)
name="Ibri_SC1_design_maps"
for ext in (".qgz",".gpkg"):
    shutil.copy2(source/f"{name}{ext}",folder/f"{name}{ext}")
app=QgsApplication([],False)
app.initQgis()
project=QgsProject.instance()
assert project.read(str(folder/f"{name}.qgz"))
layout=next(item for item in project.layoutManager().layouts() if item.name().startswith("01"))
items=[item for item in layout.items() if isinstance(item,QgsLayoutItemLabel)]
result={}
for tau,old,cut in ((1,300,101),(1.5,1000,277)):
    layer=project.mapLayersByName(f"DN200 {tau:g} Pa plot screen")[0]
    renderer=layer.renderer().clone()
    renderer.setClassAttribute(f'CASE WHEN "plots" = 0 THEN \'zero\' WHEN "plots" < {cut} THEN \'within\' ELSE \'over\' END')
    legend={
        "zero":"Zero plots",
        "within":f"1–{cut-1:,} plots",
        "over":f"{cut:,} plots or more",
    }
    totals={key:0.0 for key in legend}
    lengths={key:[] for key in legend}
    for f in layer.getFeatures():
        plots=int(f["plots"])
        key="zero" if plots==0 else "within" if plots<cut else "over"
        lengths[key].append(float(f["length_m"])/1000)
    totals={key:math.fsum(values) for key,values in lengths.items()}
    for i,category in enumerate(renderer.categories()):
        renderer.updateCategoryLabel(i,legend[category.value()])
    layer.setRenderer(renderer)
    layer.triggerRepaint()
    total=math.fsum(totals.values())
    below=totals["within"]+totals["zero"]
    result[str(tau)]={
        "cutoff":cut,"total_km":total,"at_or_above_km":totals["over"],"below_km":below,
        "at_or_above_pct":100*totals["over"]/total,"below_pct":100*below/total,
    }
    x_range=(0,210) if tau==1 else (210,420)
    local=[x for x in items if x_range[0]<=x.positionWithUnits().x()<x_range[1]]
    targets={
        f"{tau:g} Pa  /  {old:,}-plot screening cutoff":(f"{tau:g} Pa  /  {cut:,}-plot screening cutoff",True),
        f"1–{old:,} plots":(f'{legend["within"]}    {totals["within"]:,.1f} km',False),
        f"More than {old:,} plots":(f'{legend["over"]}    {totals["over"]:,.1f} km',False),
    }
    for old_text,(new_text,center) in targets.items():
        hits=[x for x in local if x.text().startswith(old_text)]
        assert len(hits)==1,(old_text,[x.text() for x in local])
        hits[0].setText(new_text)
        if center:
            hits[0].setHAlign(Qt.AlignHCenter)
for label in items:
    if label.text().startswith("Equal-load plot-count check"):
        label.setText("Plot-count screen based on 2031 peak flow. Modelled transfers carry plots into receiving sewers.")
    if label.text().startswith("DN200 reference gravity length"):
        label.setText(label.text().split("  /  1:")[0])
assert abs(result["1"]["total_km"]-1346.3249082839)<1e-6
assert abs(result["1"]["total_km"]-result["1.5"]["total_km"])<1e-8
station_layouts=sorted((item for item in project.layoutManager().layouts() if not item.name().startswith("01")),key=lambda item:item.name())
assert len(station_layouts)==3
for index,station_layout in enumerate(station_layouts,1):
    for label in station_layout.items():
        if not isinstance(label,QgsLayoutItemLabel):
            continue
        if label.text().startswith("Base lines show"):
            label.setText(label.text().split("  /  1:")[0])
        if label.text() in ("1 Pa","1.5 Pa"):
            label.setHAlign(Qt.AlignHCenter)
    image_settings=QgsLayoutExporter.ImageExportSettings()
    image_settings.dpi=220
    assert QgsLayoutExporter(station_layout).exportToImage(str(stage/f"working/stations_{index}.png"),image_settings)==QgsLayoutExporter.Success
assert project.write()
exporter=QgsLayoutExporter(layout)
settings=QgsLayoutExporter.ImageExportSettings()
settings.dpi=250
assert exporter.exportToImage(str(stage/"working/updated_plot_map.png"),settings)==QgsLayoutExporter.Success
pdf=QgsLayoutExporter.PdfExportSettings()
pdf.forceVectorOutput=True
assert exporter.exportToPdf(str(folder/"DN200_Plot_Count_2031.pdf"),pdf)==QgsLayoutExporter.Success
(stage/"working/screening_2031.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result))

