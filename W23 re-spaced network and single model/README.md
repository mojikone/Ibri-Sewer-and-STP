# W23: re-spaced network and the single SewerGEMS file (started 2026-12-24)

**Superseded on 2026-12-25 by `W24 round gradients 0.01pc/` (R3); kept as the record of R1 and R2. The 12 corrected concept models (SC1-SC4 x 2051/2056/2061).** Decisions, findings and rules: the one
register `_BRAIN/MODEL_FIXES_12_MODELS.md` (M24-M29 are this folder's). W22 is the record of SC1-2056 R3.

## Run it again

| Step | Script | What it does |
|---|---|---|
| 1 | `py/layout_fix.py` | full-length spacing, bends as manholes, the five lifts at their fixed place, plot flows moved |
| 2 | `py/run_all.py` | the 12 cases in parallel (about 4 min): design, split, names, model inputs, client tables, then the gates |
| 3 | `py/size_min.py --write`, then 1 and 2 | only if step 2 lists pipes over Table 12 (a size came out smaller) |
| 4 | bridge job `109_w23_build_single.ps1` | builds `IBRI_Concept_SC1-SC4.stsw` in the guest and reads every case back |
| 5 | bridge job `112_w23_run_24.ps1` | the 24 analyses, six at a time, results placed next to the file (110 is the record of the run that stopped) |
| 6 | `py/compare_runs.py` | the 24 runs against the engine, pipe by pipe |
| 7 | `py/w22_client_tables.py <case>` | again for the 12 cases: the velocities now come from the SewerGEMS runs |
| 8 | bridge jobs `113` and `114` | copy to the model share (hash-checked), then open a scratch copy of the delivered file |

The delivered file came from job 109 as first run plus job 111 (three loose manholes switched off). Job 109 was then
patched to do both; the patched version has not been run.

`fixed_stations.json` and `fixed_joins.json` (in `results/final_0.75pc_SC1-SC4/`) hold the lifts and joins of all cases.
Engine outputs are not in git; steps 1 and 2 rebuild them. `inputs_w22/` is the folder name of the present layout.

## R1 (same day, replaced by R2)

`IBRI_Concept_SC1-SC4_R1.stsw`, share folder `17 IBRI single model SC1-SC4 R1`, replaces the first file (folder 16), whose tables showed old
diameters (M28). Made from the first file, in this order: jobs `118` (stored diameters), `119` (24 analyses), `119b` (L/s and %),
`120` (tables of the 24 scenarios), then `py/compare_runs.py`, `py/w23_client_tables.py <case>` for the 12 cases, `py/check_tables.py`
(every Excel cell against the SewerGEMS text), and job `121` (copy to the share, delivered file read again). `w22_client_tables.py`
still runs first: it gives the design checks that SewerGEMS does not report. After a new build (109), run 118 before the analyses.

## R2 (same day, replaced by W24's R3)

`IBRI_Concept_SC1-SC4_R2.stsw`, share folder `18 IBRI single model SC1-SC4 R2`. R1 plus two changes (M29): the sewers laid out but not designed
carry that note, and SewerGEMS's tractive stress check is off. Jobs `123` (edit), `124` (24 analyses), `125` (tables), `126` (copy to the share),
each stopping if the one before failed; then the same three scripts as for R1, which now read the R2 folders.

## Switched off in the delivered file

208 pipes and 200 manholes. 203 and 197 of them are the sewers not designed because of the terrain; the rest are the old rising mains of the
five lifts (`-RM`) and three loose manholes (O2-M683, O2-M685, O21-M332). The engineer keeps them, the `OLD_ID=...` notes and the 179 selection
sets in the file. The 1 m link at each of the five lifts has a user-defined diameter, so its catalogue size reads (N/A).
