# W24: gradients in whole steps of 0.01 % (started 2026-12-25)

**Live folder for the 12 corrected concept models (SC1-SC4 x 2051/2056/2061).** A copy of W23 with two changes; decisions and
rules in the one register, `_BRAIN/MODEL_FIXES_12_MODELS.md` (M30 and M31 are this folder's).

1. **Gradients** are whole steps of 0.01 %, always rounded up; DN900 and larger may keep the guideline minimum of 0.075 %.
   One place sets it: `grid_up` in `py/split_deep_subnetworks.py`. Layout, sizes, flows, lifts and joins are W23's, unchanged.
2. **The workbooks hold SewerGEMS values only.** The checks are Excel formulas on the SewerGEMS sheets.

## The live file

`IBRI_Concept_SC1-SC4_R4.stsw`, share folder `20 IBRI single model SC1-SC4 R4`: R3 with the pipe material HDPE instead of Concrete (2026-12-27, M32), nothing else
changed. R3 is `IBRI_Concept_SC1-SC4_R3.stsw`, share folder `19 IBRI single model SC1-SC4 R3` (superseded), with the results of its 24 analyses, 12 workbooks in
`Hydraulic tables` and the SC1-2056 KMZ. It is W23's R2 with new levels; loads, scenarios, notes and units are R2's.

## Run it again

| Step | Script | What it does |
|---|---|---|
| 1 | `py/run_all.py` | the 12 cases in parallel (about 4 min): design, split, names, model inputs, then the gates |
| 2 | `py/compare_levels.py` | what changed against R2: `results/final_0.75pc_SC1-SC4/LEVELS_VS_R2.md` |
| 3 | bridge job `128_w24_build_r3.ps1` | R2 copied, sizes and levels set by name in the 16 physical alternatives, read back |
| 4 | bridge job `129_w24_run_24_r3.ps1` | the 24 analyses, eight at a time (about 21 min) |
| 5 | bridge job `130_w24_export_tables_r3.ps1` | tables of the 24 scenarios (conduits, manholes, outfalls) and the sewers not designed |
| 6 | `py/compare_runs.py` | the 24 runs against the design, pipe by pipe |
| 7 | `py/w24_client_tables.py <case>` | the workbook of one case; fails if a limit is not met or a gradient is off the step |
| 8 | `py/check_tables.py`, `py/excel_check.ps1` | every cell against the SewerGEMS text; the same through Excel itself, with the formulas recalculated |
| 9 | bridge job `131_w24_copy_out_r3.ps1` | copy to the share (hash-checked), delivered file opened and exported again |
| 10 | `py/load_in_design_app.py <case>` | the case read from the delivered file for the sewer design app (sewer.omanfp.com), with SewerGEMS's own flows, velocities and depths beside every pipe; then opened from the signed-in page. SC1-2056 loaded 2026-12-27 |
| 11 | bridge jobs `141_w24_material_r4.ps1`, `142_w24_copy_out_r4.ps1`; `py/compare_databases.py <old> <new>` | R4: the material text, then the copy to the share; every table of the two databases compared (about 10 s) |

Jobs 127, 127b and 128b are read-only trials of the outfall and not-designed tables on R2. The layout step (`py/layout_fix.py`) was not run
again: `inputs_w22/` is W23's. Engine outputs are not in git; step 1 rebuilds them.
