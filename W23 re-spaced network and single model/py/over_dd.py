"""W23: the pipes over their depth-of-flow limit in one case's client table. Usage: python over_dd.py SC1-2056"""
import sys, pandas as pd, openpyxl
c = sys.argv[1]; y = c[-4:]; ws = openpyxl.load_workbook(f"../results/final_0.75pc_SC1-SC4/{c}/client/{c}_hydraulic_tables.xlsx", read_only=True)["Conduit FlexTable"]
it = ws.iter_rows(values_only=True); C = pd.DataFrame(it, columns=next(it)); d = f"Normal Depth/Rise {y} (d/D)"
print(c, C[C[d] > C["d/D Limit"] + 1e-3][["Label", "Diameter (mm)", "Length (m)", "Slope (%)", f"Flow {y} (L/s)", d, "d/D Limit", f"Velocity {y} (m/s)"]].round(3).values.tolist())
