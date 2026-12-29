"""SewerGEMS's own tables of the delivered model, as numbers. One source for the GIS, KMZ and DWG of the package, so they show what the
workbooks and SewerGEMS show (value of the 'shown' text, not the unrounded one)."""
import os
import pandas as pd
T = r"D:\VBOX\bridge\out\w24\tables_r3"
CASES = [f"SC{s}-{y}" for y in (2056, 2051, 2061) for s in (1, 2, 3, 4)]
P = {"Start Node": "start_mh", "Stop Node": "end_mh", "Size (Display)": "size", "Diameter": "inside_mm", "Length (User Defined)": "length_m",
     "Elevation Ground (Start)": "ground_up", "Elevation Ground (Stop)": "ground_dn", "Invert (Start)": "invert_up", "Invert (Stop)": "invert_dn",
     "Slope (Calculated)": "slope_pct", "Cover (Start)": "cover_up", "Cover (Stop)": "cover_dn", "Flow": "flow_ls", "Velocity": "velocity_ms",
     "Depth (Normal) / Rise": "d_D_pct", "Depth/Rise": "depth_rise_pct", "Capacity (Full Flow)": "capacity_ls", "Tractive Stress (Calculated)": "tractive_pa"}
M = {"X": "x", "Y": "y", "Elevation (Ground)": "ground", "Elevation (Rim)": "rim", "Elevation (Invert)": "invert", "Depth (Structure)": "depth",
     "Base Load (Local Sanitary)": "base_load_m3d", "Flow (Total In)": "flow_in_ls", "Flow (Total Out)": "flow_ls", "Depth (Node)": "depth"}


def table(name, full=False):
    d = pd.read_csv(os.path.join(T, name + ".tsv"), sep="\t", dtype=str, keep_default_na=False, encoding_errors="replace")
    o = pd.DataFrame({"id": d.id.astype(int), "label": d.label}); names = {**M, **(P if "conduits" in name else {})}
    for a, b in zip(d.columns[2::2], d.columns[3::2]):
        lab, unit, dec, _ = a.split("~")
        if lab in names: o[names[lab]] = d[b] if dec == "" else pd.to_numeric((d[a] if full else d[b].str.replace(",", "")), errors="coerce")
    return o


def case(c, year=None, full=False):
    f = f"{c}-2031_analysis" if year == 2031 else f"{c}_design"
    return [table(f"{f}_{k}", full) for k in ("conduits", "manholes", "outfalls")]
