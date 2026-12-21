"""Check exported profiles and publish the decision note as Word, PDF and an editable map package."""
from pathlib import Path
from shutil import copy2
from zipfile import ZipFile, ZIP_DEFLATED
import sys
import json
import math

import pandas as pd
import pymupdf


work, deliverables = (Path(v).resolve() for v in sys.argv[1:3])
results, report = work/"results", work/"report"
stem = "Ibri_Self_Cleansing_and_Tractive_Force_Decision_Note"
catalogue = pd.read_csv(work.parent/"W18 NWS scenarios 2056-2071/results/final_0.75pc_SC1-SC4/inputs/catalogue.csv")
diameter = catalogue.set_index("nominal_mm").inside_mm/1000
alt = pd.read_csv(results/"scenario_comparison.csv")
years = pd.read_csv(results/"design_year_check.csv")
assert len(alt)==16 and len(years)==10
runs = pd.concat([alt,years]).drop_duplicates("id")
reference = pd.read_csv(results/str(alt.iloc[0].id)/"pipes.csv").set_index("label")
max_fixed, max_ordinary = 0.0,0.0
for run in runs.itertuples():
    assert run.converged
    p = pd.read_csv(results/run.id/"pipes.csv").set_index("label")
    m = pd.read_csv(results/run.id/"nodes.csv").set_index("id")
    assert p[["up","dn","role"]].equals(reference[["up","dn","role"]])
    assert p[p.role.eq("fixed_main")].is_pumped.all()
    fixed = m[m.fixed_pump.notna()]
    regular = m[m.fixed_pump.isna()]
    assert len(fixed)==14 and fixed.depth.max() <= 16.5+1e-6
    assert regular.depth.max() <= 12+1e-6
    max_fixed=max(max_fixed,float(fixed.depth.max()))
    max_ordinary=max(max_ordinary,float(regular.depth.max()))
    assert int(p.is_pumped.sum())==run.stations
    gravity=p.loc[~p.is_pumped].copy()
    assert (gravity.up_invert > gravity.dn_invert).all()
    assert (gravity.v_design_ms <= 3.00001).all()
    assert math.isclose(gravity.length_m.sum()/1000,run.gravity_km,abs_tol=0.00006)
    for end in ("up","dn"):
        ground=gravity[end].map(m.ground)
        assert ((ground - gravity[f"{end}_invert"] - gravity.final_nominal.map(diameter))>=1.3-1e-6).all()
    incoming=gravity.groupby("dn").dn_invert.min()
    outgoing=gravity.groupby("up").up_invert.min()
    invert=pd.concat([incoming,outgoing]).groupby(level=0).min()
    assert ((m.loc[invert.index,"invert"]-invert).abs() < 1e-6).all()
    assert not run.design_capacity_exceedances

audit={"slope_alternatives":len(alt),"year_checks":len(years),"unique_network_runs":len(runs),
       "max_ordinary_depth_m":max_ordinary,"max_fixed_depth_m":max_fixed,"pipe_inverts_match":True,
       "fixed_locations_and_receivers_retained":True,"gravity_inverts_flow_downhill":True,
       "minimum_crown_cover_m":1.3,"design_velocity_over_3":0,"design_capacity_exceedances":0}
(results/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
print(json.dumps(audit))

with pymupdf.open(report/"word_render.pdf") as word, pymupdf.open() as pdf:
    assert len(word)==8
    assert "127" in word[0].get_text() and "230" in word[0].get_text()
    assert "Scenario sequence" in word[2].get_text() and "2071" in word[3].get_text()
    assert "client steps" not in " ".join(word[i].get_text() for i in range(4)).lower()
    for i,page in enumerate(word):
        if i>=4:
            assert len(page.get_images())>=1
        scale=1.15 if i<4 else .78
        page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False).save(report/f"final_page_{i+1}.png")
    pdf.insert_pdf(word,from_page=0,to_page=3)
    for name in ("plot_counts","stations_1","stations_2","stations_3"):
        with pymupdf.open(report/"qgis"/f"{name}.pdf") as sheet:
            assert len(sheet)==1
            pdf.insert_pdf(sheet)
    pdf.set_toc([[1,"Design basis and DN200 plot screen",1],[1,"Flow bands and tractive gradient",2],
                 [1,"Scenario sequence and station comparison",3],[1,"Depth and design-year checks",4],
                 [1,"Map A1. DN200 plot screen",5],[1,"Map A2. Station comparisons 1",6],
                 [1,"Map A3. Station comparisons 2",7],[1,"Map A4. Station comparisons 3",8]])
    pdf.set_metadata({"title":"Ibri self-cleansing and tractive force decision note"})
    pdf.save(report/f"{stem}.pdf",garbage=4,deflate=True)

package = report/"Ibri_SC1_Self_Cleansing_QGIS.zip"
with ZipFile(package,"w",compression=ZIP_DEFLATED) as zip:
    for name in ("Ibri_SC1_design_maps.qgz","Ibri_SC1_design_maps.gpkg"):
        zip.write(report/"qgis"/name,name)
with ZipFile(package) as zip:
    assert zip.testzip() is None
    zip.extractall(report/"qgis_verification")
for path in (report/f"{stem}.pdf",report/f"{stem}.docx",package):
    copy2(path,deliverables/path.name)
