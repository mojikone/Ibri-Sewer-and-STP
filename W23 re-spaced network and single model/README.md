# W23: re-spaced network and the single SewerGEMS file (started 2026-12-24)

**Live folder for the 12 corrected concept models (SC1-SC4 x 2051/2056/2061).** Decisions, findings and rules: the one
register `_BRAIN/MODEL_FIXES_12_MODELS.md` (M24-M27 are this folder's). W22 is the record of SC1-2056 R3.

## Run it again

| Step | Script | What it does |
|---|---|---|
| 1 | `py/layout_fix.py` | full-length spacing, bends as manholes, the five lifts at their fixed place, plot flows moved |
| 2 | `py/run_all.py` | the 12 cases in parallel (about 4 min): design, split, names, model inputs, client tables, then the gates |
| 3 | `py/size_min.py --write`, then 1 and 2 | only if step 2 lists pipes over Table 12 (a size came out smaller) |
| 4 | bridge job `109_w23_build_single.ps1` | builds `IBRI_Concept_SC1-SC4.stsw` in the guest and reads every case back |
| 5 | bridge job `110_w23_run_24.ps1` | the 24 analyses, six at a time, results placed next to the file |
| 6 | `py/compare_runs.py` | the 24 runs against the engine, pipe by pipe |

`fixed_stations.json` and `fixed_joins.json` (in `results/final_0.75pc_SC1-SC4/`) hold the lifts and joins of all cases.
Engine outputs are not in git; steps 1 and 2 rebuild them. `inputs_w22/` is the folder name of the present layout.
