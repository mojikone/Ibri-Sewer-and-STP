"""GIS network layers of the 12 designs from SewerGEMS's own tables: pipes, manholes (with their drops), stations, force mains, and the pipes
laid out but not designed. Usage: python build_network.py [case ...] -> OUTPUT/1 QGIS/layers/SCx-yyyy.gpkg"""
import os, sys
import numpy as np, pandas as pd, geopandas as gpd, shapely
from concurrent.futures import ProcessPoolExecutor
from tables import table, case, CASES
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(W, "OUTPUT", "1 QGIS", "layers", "Sewer network")
R = os.path.join(os.path.dirname(W), "W24 round gradients 0.01pc", "results", "final_0.75pc_SC1-SC4")
DROP = 0.6      # PAM-GUD-203 p30: a backdrop is required when the difference in invert exceeds 600 mm
# PAM-STD-413 / 414: barrel diameter at the base by nominal pipe size and depth. HDPE sizes are outside diameters: DN355 sits in the band of
# DN350, DN560 (inside 494 mm) in that of DN500, as in the issued BOQ. The tables end at 10 m: deeper manholes are detailed separately.
BANDS = [(355, "II a", 1500), (560, "II b", 1500), (900, "III", 1800), (1400, "IV", 2200), (9999, "V", 3000)]


def chamber(dn, depth):
    t, d = next((t, d) for lim, t, d in BANDS if dn <= lim)
    if dn <= 355 and depth <= 3.5: t, d = "I", 1200
    return (t if depth <= 10 else "Over 10 m, detailed separately"), d


PLANT = {"P1": "STP-1", "P2": "STP-3", "P7": "STP-2"}      # the inlet station of each plant, numbered as in the issued report


def lines(a, b): return shapely.linestrings(np.stack([a, b], axis=1))


def build(c):
    y = c[-4:]; P, M, O = case(c); P31, M31, O31 = case(c, 2031); P, P31 = P.set_index("label"), P31.set_index("label").reindex(P.label)
    M, O = M.set_index("label"), O.set_index("label"); M31, O31 = M31.set_index("label").reindex(M.index), O31.set_index("label").reindex(O.index)
    XY = pd.concat([M[["x", "y"]], O[["x", "y"]]]); assert XY.index.is_unique and P.index.is_unique
    S = pd.read_csv(os.path.join(R, c, "named", "stations.csv")).set_index("name")
    dn = P["size"].str.extract(r"(\d+)")[0].astype(float); dn = dn.fillna(P.inside_mm.map(dn.groupby(P.inside_mm).max())).astype(int)      # the 1 m links to the wet wells carry no size text: by inside diameter
    # drops: an incoming pipe that arrives above the outgoing pipe; every manhole has one outgoing pipe
    out = P.set_index("start_mh"); drop = (P.invert_dn - P.end_mh.map(out.invert_up)).round(2); D = drop[drop >= DROP]
    q = gpd.GeoDataFrame({
        "Label": P.index, "Start_manhole": P.start_mh.values, "End_manhole": P.end_mh.values, "Subnetwork": P.index.str.split("-").str[0], "Length_m": P.length_m.values, "DN_mm": dn.values,
        "Inside_dia_mm": P.inside_mm.values, "Slope_pct": P.slope_pct.values, "Invert_up_m": P.invert_up.values, "Invert_down_m": P.invert_dn.values,
        "Cover_up_m": P.cover_up.values, "Cover_down_m": P.cover_dn.values, f"Flow_{y}_Ls": P.flow_ls.values, f"Velocity_{y}_ms": P.velocity_ms.values,
        f"dD_{y}_pct": P.d_D_pct.values, "Full_capacity_Ls": P.capacity_ls.values, "Flow_2031_Ls": P31.flow_ls.values, "Velocity_2031_ms": P31.velocity_ms.values,
        "dD_2031_pct": P31.d_D_pct.values, "Drop_at_end_m": drop.where(drop >= DROP).values},
        geometry=lines(XY.loc[P.start_mh].to_numpy(), XY.loc[P.end_mh].to_numpy()), crs=32640)
    assert not q.drop(columns=["Drop_at_end_m", "geometry"]).isna().any().any(), c
    d = pd.DataFrame({"mh": P.end_mh[D.index].values, "d": D.values}).sort_values(["mh", "d"], ascending=[True, False]); d["k"] = d.groupby("mh").cumcount() + 1
    assert d.k.max() <= 3, (c, d.k.max()); W3 = d.pivot(index="mh", columns="k", values="d").reindex(M.index)
    big = pd.concat([pd.Series(dn.values, P.start_mh), pd.Series(dn.values, P.end_mh)]).groupby(level=0).max(); ch = [chamber(big[i], t) for i, t in M.depth.items()]
    lift = M.index.isin(S.index)
    m = gpd.GeoDataFrame({
        "Label": M.index, "Type": np.where(lift, "Lift station", "Manhole"), "Subnetwork": M.index.str.split("-").str[0], "Ground_m": M.ground.values, "Invert_m": M.invert.values, "Depth_m": M.depth.values,
        "Diameter_mm": pd.array([None if l else a[1] for l, a in zip(lift, ch)], dtype="Int64"), "Manhole_type": [None if l else a[0] for l, a in zip(lift, ch)],
        "Pipes_in": P.groupby("end_mh").size().reindex(M.index).fillna(0).astype(int).values, "Outlet_DN_mm": pd.Series(dn.values, P.start_mh).reindex(M.index).values,
        "Drops": W3.notna().sum(axis=1).values, "Drop_1_m": W3[1].values, "Drop_2_m": W3[2].values, "Drop_3_m": W3[3].values,
        f"Flow_{y}_Ls": M.flow_ls.values, "Flow_2031_Ls": M31.flow_ls.values}, geometry=gpd.points_from_xy(M.x, M.y), crs=32640)
    assert int(m.Drops.sum()) == int(q.Drop_at_end_m.notna().sum())
    kind = {"plant inlet": "STP inlet", "pump": "Pumping station", "lift": "Lift station"}; o = [n if n in O.index else f"{n}-OUT" for n in S.index]; Z = O.loc[o]
    assert len(Z) == len(O)
    s = gpd.GeoDataFrame({"Name": S.index, "Type": S.kind.map(kind).values, "Delivers_to": [PLANT[n] if t == "plant" else PLANT.get(t.replace("STP at ", ""), t) if t.startswith("STP at") else t for n, t in S.pumps_to.items()],
        "Force_main_m": np.where(S.kind == "plant inlet", np.nan, S.force_main_m), "Ground_m": Z.ground.values, "Invert_m": Z.invert.values, "Depth_m": (Z.ground - Z.invert).round(2).values,
        f"Flow_{y}_Ls": Z.flow_ls.values, "Flow_2031_Ls": O31.loc[o].flow_ls.values}, geometry=gpd.points_from_xy(S.x, S.y), crs=32640)
    f = gpd.read_file(os.path.join(R, c, "named", "network.gpkg"), layer="force_mains").set_index("station"); s1 = s.set_index("Name")
    f = gpd.GeoDataFrame({"Station": f.index, "Type": s1.Type[f.index].values, "Delivers_to": s1.Delivers_to[f.index].values, "Length_m": f.length_m.round(1).values, f"Flow_{y}_Ls": s1[f"Flow_{y}_Ls"][f.index].values},
                         geometry=f.geometry.values, crs=32640)
    os.makedirs(OUT, exist_ok=True); g = os.path.join(OUT, f"{c}.gpkg")
    if os.path.exists(g): os.remove(g)
    for l, x in (("pipes", q), ("manholes", m), ("stations", s), ("force_mains", f)): x.to_file(g, layer=l, driver="GPKG", engine="pyogrio")
    return c, len(q), round(q.Length_m.sum() / 1000, 1), len(m), int(m.Drops.gt(0).sum()), m.Diameter_mm.value_counts().to_dict(), len(s), len(f), round(os.path.getsize(g) / 1e6, 1)


def not_designed():
    """the pipes and manholes laid out but not designed; their line positions come from the model file, as they carry no node table"""
    import sqlite3
    p, m = table("not_designed_conduits"), table("not_designed_manholes")
    db = r"C:\Users\mojtaba\Desktop\Win10 shared folder\IBRI Sewer\20 IBRI single model SC1-SC4 R4\IBRI_Concept_SC1-SC4_R4.stsw.sqlite".replace("\\", "/")
    con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True); ft = 0.3048
    l = pd.read_sql_query("select DomainElementID id, HMIGeometry g from BaseLink_HmiDataSetGeometry_Data", con).drop_duplicates("id").set_index("id").g.loc[p.id]
    geo = shapely.transform(shapely.from_wkb([bytes(x) for x in l]), lambda a: a * ft)
    L = pd.read_csv(os.path.join(r"D:\VBOX\bridge\out\w24\tables_r3", "not_designed_conduits.tsv"), sep="\t"); L = pd.to_numeric(L["Length (Scaled)~m~1~shown"].astype(str).str.replace(",", "")).values
    r = "Laid out, not designed because of the terrain"; q = gpd.GeoDataFrame({"Label": p.label, "Length_m": L, "Remark": r}, geometry=geo, crs=32640)
    v = gpd.GeoDataFrame({"Label": m.label, "Ground_m": m.ground, "Remark": r}, geometry=gpd.points_from_xy(m.x, m.y), crs=32640); d = np.abs(q.length - L); assert d.max() < 0.1; print("not designed", len(q), len(v), "km", q.length.sum() / 1000, "largest length difference", d.max(), int((d > 1).sum()))
    g = os.path.join(OUT, "Not designed.gpkg"); os.path.exists(g) and os.remove(g); q.to_file(g, layer="pipes", driver="GPKG", engine="pyogrio"); v.to_file(g, layer="manholes", driver="GPKG", engine="pyogrio")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1:] != ["not_designed"]:
        with ProcessPoolExecutor(6) as e:
            for r in e.map(build, sys.argv[1:] or CASES): print(*r)
    not_designed()
