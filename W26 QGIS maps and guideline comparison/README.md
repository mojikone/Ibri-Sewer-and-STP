# W26: QGIS map groups and the Haya and Nama comparison (2026-12-29)

**`OUTPUT/` is the live deliverable package** (683 files, 2.8 GB). It is W25's package plus the changes below; W25 stays as it was.
Server copy of 2026-12-30: `06-WORKING/04-Hydraulic/temp/11 IBRI Concept Design Files`, 683 files compared by content.
What a package must hold: `_SETUP/DELIVERABLE_PACKAGE.md`. No design change: the network is the SewerGEMS model R4 (W24).

## What is new against W25

| Item | Where |
|---|---|
| QGIS project in two main groups: **Report maps** (48 subgroups, one per map of the report) and **All layers** | `OUTPUT/1 QGIS/` |
| New views 05–20: network by pumping station, self-cleansing at the 2031 peak, pipe depth, average flow per plot in 2031, 2051, 2056 and 2061 | same |
| Client note comparing the Haya manual (2016) and PAM-GUD-201 / 203 (2026), Word and PDF | `OUTPUT/2 Reports/` |
| Design Basis Report R0 as submitted in September 2026, unaltered (from `W16/report_basis/R0/`). Its population and flows are the September basis, superseded by the concept report | `OUTPUT/2 Reports/` |
| Tractive force workbook: the property count is rounded up | `OUTPUT/7 Excel/` |
| Notes for the engineer | `docs/` (not in git, not in the package) |

## Scripts (from `py/`), only the ones that differ from W25

`guideline_facts.py` and `build_comparison.py` hold the text of the client note, so they stay on this PC, not in git.

| Script | Makes |
|---|---|
| `q.ps1 build_project.py` (uses `report_maps_group.py`, `plant_shades.json`) | the QGIS project: 254 layers, 33 views, 48 figure groups |
| `guideline_facts.py` | every value of the comparison with its page; run alone it checks each value on its page and each "not stated" by a search of the whole guideline |
| `build_comparison.py` | chart, Word, PDF and the clean-room scan; cover, header and styles come from the self-cleansing note |
| `build_contents.py`, `build_excel.py tractive`, `build_maps.py` | contents page, workbook, maps (layers now looked up in "All layers") |

The results of the note: run `guideline_facts.py` (local). They stay on this PC until the note is issued.

## Traps

- About 390 layers make GDAL run out of file handles when the project opens: share background layers and use `|subset=` filters.
- The figure groups draw the corrected network R4, so some station flows differ slightly from the printed maps. Pump head is not in the data. Self-cleansing groups use pass or below classes, not the report's "steepened" classes.
- "Not in the other guideline" must be searched in the full text, never remembered: two such claims were wrong before the check existed.
