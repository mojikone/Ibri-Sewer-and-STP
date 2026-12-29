# W25: the deliverable package (2026-12-29)

**Superseded the same day by `W26 QGIS maps and guideline comparison/`; kept as the record.**

**`OUTPUT/` is the complete package for meetings.** What it must hold, and the rules: `_SETUP/DELIVERABLE_PACKAGE.md` (the standing list, reused every time).
Network: the 12 designs of the live SewerGEMS model R4 (W24). Report, maps in the report, BOQ and financial comparison: as issued.
`OUTPUT/`, `work/` and `docs/` stay on this PC, not in git (client data, standards, report text). Notes for the engineer on the issued cost tables: `docs/NOTES_FOR_THE_ENGINEER.md`.

## Build order (from `py/`)

| Step | Script | Makes |
|---|---|---|
| 1 | `collect.py` | reports (first issue, 3 December 2026), presentations, standards, papers (copies; every source is only read). The note's PDF is printed from Word |
| 2 | `build_network.py` | sewers, manholes, stations, force mains of the 12 designs, from the tables SewerGEMS shows (`tables.py`) |
| 3 | `build_base.py settle plots roads assets te projects` | the other layers; settlement values read from the report's own tables (`report_tables.py`) |
| 4 | `q.ps1 build_project.py` | the QGIS project: 81 layers, 17 views |
| 5 | `build_kmz.py SC1-2056 ...` · `build_dwg.py SC1-2056 ...` | KMZ and DWG, from the package's layers |
| 6 | `build_excel.py` · `build_cost.py` | Excel files. After `build_cost.py`, open and save the BOQ in Excel, or its formulas show empty in viewers |
| 7 | `report_figures.py` · `q.ps1 build_maps.py` | the report's figures; 26 additional maps (A3) |
| 8 | `build_contents.py` | the contents page |
| 9 | `_SETUP/check_deliverable_package.py`, `_SETUP/check_package_qgis.py` | the checks, on a copy in another folder |

The SewerGEMS model folder is a plain copy of the live share folder without `.bak` files. `q.ps1` runs a script in QGIS's Python.
`render_views.py` and `look_dwg.py` make pictures of the QGIS views and of a DWG read back from AutoCAD.

## Traps

- Web tiles crash the standalone layout exporter: `build_maps.py` renders the satellite picture first.
- Settlement flows summed from plots are lower than the report's: the report adds infiltration and special consumption.
- The received treated effluent files number the second plant STP-5; the report calls it STP-3. `build_base.py` changes it.
- Manhole diameter comes from Nama PAM-STD-413 and 414, not from the model, which holds one default diameter.
- The original map files behind the report still carry older numbers; the package uses the pictures inside the issued report.
