"""The background layers of the package, cleaned: only the fields a reader needs, in plain names.
Usage: python build_base.py [settle plots roads assets te projects] -> OUTPUT/1 QGIS/layers/*.gpkg"""
import os, re, sys
import numpy as np, pandas as pd, geopandas as gpd, pyogrio
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = os.path.dirname(W); L = os.path.join(W, "OUTPUT", "1 QGIS", "layers"); os.makedirs(L, exist_ok=True)
SEP = os.path.join(C, "W16", "Meeting 2026-09-16"); G18 = os.path.join(C, "W18 NWS scenarios 2056-2071", "gis")
TSE = r"W:\2621 Design and Supervision for STP, Sewer & TE Networks System in Ibri_NAMA\06-WORKING\04-Hydraulic\10_TSE\SHP"      # server: READ ONLY
NO = {"STP-3": "STP-5", "STP-5": "STP-3"}      # the received layer numbers these two sites the other way round from the issued report (Figure 6-1)
YEARS = range(2026, 2072); STEP = range(2026, 2072, 5)
def title(s): return " ".join(w.capitalize() if len(w) > 1 else w for w in str(s).split()).replace(" Al ", " Al ")
def out(gdf, file, layer, first=False):
    f = os.path.join(L, file + ".gpkg"); first and os.path.exists(f) and os.remove(f)
    gdf = gdf.set_crs(32640) if gdf.crs is None else gdf.to_crs(32640); gdf = gdf.drop(columns=[c for c in gdf.columns if c != 'geometry' and gdf[c].isna().all()]); gdf.to_file(f, layer=layer, driver="GPKG", engine="pyogrio"); print(file, "|", layer, len(gdf), len(gdf.columns) - 1, "fields")
def bnd(): return gpd.read_file(os.path.join(SEP, "01_Boundaries", "Project_boundary_updated.shp")).to_crs(32640)
def plots18(cols=None): return pyogrio.read_dataframe(os.path.join(G18, "W18_plots_2026_2100.shp"), columns=cols)


def settle():
    b = bnd(); out(gpd.GeoDataFrame({"Name": ["Study area"], "Area_km2": (b.area / 1e6).round(1).values}, geometry=b.geometry.values, crs=32640), "1 Boundary and settlements", "Study_area", True)
    p = plots18(["SETTLE", "STATUS", "M_DOM"]); q = p.copy(); q["geometry"] = q.representative_point()
    t = gpd.read_file(os.path.join(SEP, "01_Boundaries", "Settlement_boundaries_received.shp")).to_crs(32640)
    j = q.sjoin(t[["NAME_EN", "geometry"]], how="inner", predicate="within"); assert not j.index.duplicated().any(); a = j.groupby("NAME_EN")
    n = a.STATUS.value_counts().unstack(fill_value=0).reindex(t.NAME_EN).fillna(0).astype(int); d = a.M_DOM.sum().reindex(t.NAME_EN).fillna(0).astype(int); A = t.area / 1e6
    o = gpd.GeoDataFrame({"Settlement": [title(x) for x in t.NAME_EN], "Name_Arabic": t.NAME_AR, "Area_km2": A.round(2), "Population_2026": t.Pop_2026.round(0).astype(int), "Existing_plots": n.Existing.values,
        "Proposed_plots": n.Future.values, "Total_plots": (n.Existing + n.Future).values, "Properties": d.values, "Occupancy_rate": (t.Pop_2026.values / d.values).round(2), "Density_per_km2": (t.Pop_2026 / A).round(0).astype(int)}, geometry=t.geometry, crs=32640)
    out(o, "1 Boundary and settlements", "Original_settlements")
    s = pyogrio.read_dataframe(os.path.join(G18, "W18_settlements_2026_2100.shp")).to_crs(32640); A = s.area / 1e6
    from report_tables import settlements; d, pop, q = settlements(); k = [str(x).upper() for x in s.SETTLE]; d, pop, q = d.loc[k].reset_index(drop=True), pop.loc[k].reset_index(drop=True), q.loc[k].reset_index(drop=True); assert (abs(pop[2056] - s.P_2056) < 2).all()
    f = {"Settlement": [title(x) for x in s.SETTLE], "Area_km2": s.AREA_KM2.round(2), **{c: d[c].astype(int) for c in ("Existing_plots", "Proposed_plots", "Total_plots", "Properties")}, "Properties_per_plot": d.Properties_per_plot, "Occupancy_rate": (pop[2026] / d.Properties).round(2),
         "Population_capacity": d.Population_capacity.astype(int), "Year_full": d.Year_full}
    for y in (2026, 2031, 2056, 2071): f[f"Density_{y}_per_km2"] = (pop[y] / A).round(0).astype(int)
    for y in YEARS: f[f"Population_{y}"] = pop[y].round(0).astype(int)
    for y in STEP: f[f"Flow_{y}_m3d"] = q[y].round(1)
    assert np.allclose(A, s.AREA_KM2, atol=0.02); m = gpd.GeoDataFrame(f, geometry=s.geometry, crs=32640); out(m, "1 Boundary and settlements", "Modified_settlements")
    print("original", o[["Population_2026", "Existing_plots", "Proposed_plots", "Properties"]].sum().to_dict(), "modified", m[["Population_2026", "Existing_plots", "Proposed_plots", "Properties", "Population_2056", "Flow_2056_m3d"]].sum().to_dict())


def plots():
    p = plots18(); U = {"Empty (unmetered)": "Vacant"}
    net = {"connected": "Connected", "over 200 m from a sewer": "Over 200 m from a sewer", "inactive manhole": "Sewer not designed there"}
    f = {"Plot_no": p.PLOT_NO.astype(int), "Settlement": [title(x) for x in p.SETTLE], "Status": p.STATUS.replace("Future", "Proposed"), "Planned_use": p.MOH_USE, "Current_use": p.LANDUSE.replace(U), "Area_m2": p.AREA_M2.round(0).astype(int)}
    for a, b in (("M_DOM", "Meters_domestic"), ("M_COM", "Meters_commercial"), ("M_GOV", "Meters_government"), ("M_SPEC", "Meters_industrial"), ("M_AGR", "Meters_agricultural")): f[b] = p[a].astype(int)
    f["Meters_total"] = p[["M_DOM", "M_COM", "M_GOV", "M_SPEC", "M_AGR"]].sum(axis=1).astype(int); f["Takes_growth"] = p.GROWTH.map({1: "Yes", 0: "No"}); f["Sewer_connection"] = p.NETWORK.map(net)
    for y in STEP: f[f"Population_{y}"] = p[f"POP_{y}"].round(2)
    for y in STEP: f[f"Flow_{y}_m3d"] = p[f"Q_{y}"].round(3)
    g = gpd.GeoDataFrame(f, geometry=p.geometry, crs=p.crs); assert g.Sewer_connection.notna().all(); out(g, "2 Plots and meters", "Plots", True)
    print({c: round(float(g[c].sum())) for c in ("Population_2026", "Population_2056", "Flow_2026_m3d", "Flow_2056_m3d", "Meters_total")}, g.Current_use.value_counts().to_dict())
    m = pyogrio.read_dataframe(os.path.join(C, "W14", "shp", "ELE_meters_on_plots.shp")); G = {"domestic": "Domestic", "non_domestic": "Commercial", "government": "Government", "special": "Industrial", "agricultural": "Agricultural"}
    print(m.groupby(["GROUP", "GUD"]).size().to_dict()); P = m.PLOT_FID.where(m.PLOT_FID >= 0)
    e = gpd.GeoDataFrame({"Meter_type": m.GUD.map(G), "Use": m.USE.where(m.USE.notna(), "Home"), "Tariff": m.TARIFF, "Settlement": [title(x) for x in m.SETTLE], "Plot_no": (P + 1).astype("Int64"), "Location": m.PLACE.map({"inside": "On its plot", "snapped": "Beside its plot", "free": "Not on a plot"})}, geometry=m.geometry, crs=m.crs)
    assert e.Meter_type.notna().all() and e.Location.notna().all(); out(e, "2 Plots and meters", "Electricity_meters"); print(e.Meter_type.value_counts().to_dict())


def roads():
    r = gpd.read_file(os.path.join(SEP, "05_Roads", "Road_Centercline.shp")).set_crs(32640, allow_override=True); r = gpd.clip(r, bnd()); r = r[r.geometry.length > 0].explode(index_parts=False)
    g = gpd.GeoDataFrame({"Road_name": r.Name_Engli, "Name_Arabic": r.Name_Arabi, "Class": "Class " + r.StrCls, "Dual_carriageway": np.where(r.dual == 1, "Yes", "No"), "Status": r.STATUS, "Length_m": r.length.round(1)}, geometry=r.geometry, crs=32640)
    out(g, "3 Roads", "Roads", True); print(round(g.Length_m.sum() / 1000, 1), "km", g[g.Dual_carriageway == "Yes"].Length_m.sum() / 1000)
    s = gpd.read_file(os.path.join(SEP, "04_Hydrology", "Streams NSA 2m project boundary.shp")); out(gpd.GeoDataFrame({"Stream_order": s.STRM_VAL.astype(int), "Length_m": s.length.round(1)}, geometry=s.geometry, crs=s.crs), "4 Streams and catchments", "Streams", True)
    c = gpd.read_file(os.path.join(SEP, "04_Hydrology", "Upstream Catchments.shp")); c = c.to_crs(32640); out(gpd.GeoDataFrame({"Catchment": [f"Catchment {i + 1}" for i in range(len(c))], "Area_km2": (c.area / 1e6).round(1)}, geometry=c.geometry, crs=32640), "4 Streams and catchments", "Upstream_catchments")


def tps():      # the one pumping station of the received data: treated effluent, proposed
    d = gpd.read_file(os.path.join(SEP, "08_Existing_network", "NAMA_wastewater", "GR_TEPS_IBRI.shp")).to_crs(32640); out(gpd.GeoDataFrame({"Name": d.PSNAME + " treated effluent pumping station", "Status": d.STATUS.map({"Ex": "Constructed", "Design": "Proposed in the master plan"})}, geometry=d.geometry, crs=32640), "6 Existing assets", "Treated_effluent_pumping_station")


def assets():
    N = os.path.join(SEP, "08_Existing_network", "NAMA_wastewater"); b = bnd(); F = "6 Existing assets"; z = lambda s: pd.to_numeric(s, errors="coerce").replace(0, np.nan)
    st = lambda d: d.STATUS.map({"Ex": "Constructed", "Design": "Proposed in the master plan"})
    d = gpd.read_file(os.path.join(N, "SEWERLINE_IBRI.shp")).to_crs(32640); ok = lambda s: s.where(s.astype(str).str.strip().ne("") & s.notna())
    g = gpd.GeoDataFrame({"Status": st(d), "Start_manhole": ok(d.US_MHID), "End_manhole": ok(d.DS_MHID), "DN_mm": z(d.N_DIAMETER), "Length_m": d.length.round(1), "Material": ok(d.MATERIAL), "Ground_up_m": z(d.US_GROUND_).round(2), "Ground_down_m": z(d.DS_GROUND_).round(2),
        "Invert_up_m": z(d.US_INVERT_).round(2), "Invert_down_m": z(d.DS_INVERT_).round(2)}, geometry=d.geometry, crs=32640); g = g[g.intersects(b.union_all())]; out(g, F, "Gravity_sewers", True); print(g.groupby("Status", dropna=False).Length_m.sum() / 1000)
    for f, l in (("FORCELINE_IBRI", "Rising_mains"), ("TE_LINE_IBRI", "Treated_effluent_mains")):
        d = gpd.read_file(os.path.join(N, f + ".shp")).to_crs(32640); g = gpd.GeoDataFrame({"Status": st(d), "DN_mm": z(d.N_DIAMETER), "Length_m": d.length.round(1)}, geometry=d.geometry, crs=32640); g = g[g.intersects(b.union_all())]; out(g, F, l); print(g.groupby("Status", dropna=False).Length_m.sum() / 1000)
    tps()
    d = gpd.read_file(os.path.join(N, "STP_BUILDING_IBRI.shp")).to_crs(32640); out(gpd.GeoDataFrame({"Structure": d.NAME}, geometry=d.geometry, crs=32640), F, "Existing_STP_structures")
    K = os.path.join(SEP, "09_PAEW", "PAEW_MAIN.kmz")      # water network: the attributes sit in an HTML table in each description
    for l, name in (("PW_Mains", "Water_mains"), ("PW_Laterals", "Water_laterals"), ("PW_Facilities", "Water_facilities")):
        d = pyogrio.read_dataframe(K, layer=l).to_crs(32640); d["geometry"] = d.geometry.force_2d(); d = d[d.intersects(b.union_all())]
        a = pd.DataFrame([dict(re.findall(r"<td>([A-Z_0-9a-z ]+)</td>\s*<td>([^<]*)</td>", str(h))) for h in d.description], index=d.index)
        v = lambda c: a[c].replace(["", "&lt;Null&gt;", "NA"], np.nan) if c in a else np.nan
        dt = pd.to_datetime(v("INSTALL_DATE"), format="%m/%d/%Y", errors="coerce").dt.year.astype("Int64")
        if name == "Water_facilities": f = {"Facility": v("FACILITY NAME").map(title, na_action="ignore"), "Type": v("FACILITY_TYPE"), "Status": v("LIFE_CYCLE_STATUS"), "Installed_year": dt}
        else: f = {"Type": v("SUBTYPE_CD"), "DN_mm": pd.to_numeric(v("DIAMETER").str.extract(r"(\d+)")[0], errors="coerce").replace(0, np.nan), "Material": v("MATERIAL").replace("High Density Poly Pipe", "HDPE"), "Status": v("LIFE_CYCLE_STATUS"), "Installed_year": dt, "Length_m": d.length.round(1)}
        g = gpd.GeoDataFrame(f, geometry=d.geometry, crs=32640); out(g, F, name); print({c: g[c].nunique() for c in f}, round(g.length.sum() / 1000, 1), "km")


def te():
    F = "7 Treatment and treated effluent"; s = gpd.read_file(os.path.join(TSE, "Revised_STPs.shp")).to_crs(32640); n = s.Name.str[:5]; n = n.replace(NO); U = {"STP-1": "SC1, SC3", "STP-2": "SC2, SC4", "STP-3": "SC3, SC4"}
    out(gpd.GeoDataFrame({"Name": n, "Used_in": n.map(U).fillna("Assessed, not selected"), "Easting": s.geometry.x.round(0).astype(int), "Northing": s.geometry.y.round(0).astype(int)}, geometry=s.geometry, crs=32640), F, "STP_sites", True)
    T = os.path.join(C, "W18 NWS scenarios 2056-2071", "results", "final_0.75pc_SC1-SC4", "te"); r = lambda *a: gpd.read_file(os.path.join(TSE, "Scenarios", *a))
    x4 = gpd.read_file(os.path.join(T, "SC4_TE_network.gpkg"), layer="SC4_TE_network")
    N = {"SC1": [("STP-1", r("S1", "P-1.shp"))], "SC2": [("STP-2", r("S2", "P-2.shp"))], "SC3": [("STP-1", r("S3", "P-3.shp")), ("STP-3", r("S3", "TE_STP5.shp"))], "SC4": [(NO.get(k, k), v) for k, v in x4.groupby("source")]}
    for sc, v in N.items():
        g = pd.concat([d.assign(stp=k) for k, d in v]); g = g[g.geometry.notna()]
        g = gpd.GeoDataFrame({"Pipe": g.LABEL.values, "Supplied_from": g.stp.values, "DN_mm": g.D.astype(int).values, "Length_m": g.geometry.length.round(1).values, "Material": g.MATERIAL.values}, geometry=g.geometry.values, crs=32640); out(g, F, f"TE_network_{sc}"); print(sc, round(g.Length_m.sum() / 1000, 1), "km", g.Pipe.duplicated().sum())
    c = pd.read_csv(os.path.join(T, "te_customers.csv")); print("customers without a location:", c[c.x.isna()].site.tolist()); c = c[c.x.notna()]
    out(gpd.GeoDataFrame({"Customer_no": c.id, "Customer": c.site, "Demand_2030_m3d": c.d2030.round(0), "Demand_2070_m3d": c.d2070.round(0), "Supply_hours": c.hours}, geometry=gpd.points_from_xy(c.x, c.y), crs=32640), F, "TE_customers")


def projects():
    D = os.path.join(SEP, "10_Identified_projects"); a = gpd.read_file(os.path.join(D, "Identified_projects_footprints.shp")).to_crs(32640); b = gpd.read_file(os.path.join(D, "Identified_project_sites.shp")).to_crs(32640)
    N = {"209289047": "Ibri Oasis Hotel", "314946880": "Existing sewage treatment plant", "314948590": "Tanam industrial area", "325397480": "Industrial plot", "344576199": "Ibri industrial area", "366934573": "Army camp", "456581689": "Al Tayyib industrial area", "1007634735": "MOT Centre", "1258208706": "Al Nebras Hotel", "1465668244": "Madayn Ibri Industrial City", "1534551091": "Ibri engineered landfill"}
    a = a[a.osm_id.astype(str).isin(N)]; n = a.osm_id.astype(str).map(N); K = a.kind.str.split("=").str[1].map({"hotel": "Hotel", "wastewater_plant": "Treatment plant", "industrial": "Industrial", "military": "Military"}); K[n == "Ibri engineered landfill"] = "Landfill"; assert K.notna().all()
    out(gpd.GeoDataFrame({"Name": n, "Type": K, "Area_ha": (a.area / 1e4).round(1)}, geometry=a.geometry, crs=32640), "8 Identified projects", "Project_sites", True)
    b = b[b.name.str.contains("Ibri View")]; out(gpd.GeoDataFrame({"Name": ["Ibri View resort"], "Type": ["Hotel, planned"]}, geometry=b.geometry.values, crs=32640), "8 Identified projects", "Planned_resort")
    print([(x, round(a.distance(p).min())) for x, p in zip(gpd.read_file(os.path.join(D, "Identified_project_sites.shp")).name, gpd.read_file(os.path.join(D, "Identified_project_sites.shp")).to_crs(32640).geometry)])


if __name__ == "__main__":
    for k in sys.argv[1:] or ["settle", "plots", "roads", "assets", "te", "projects"]: globals()[k]()
