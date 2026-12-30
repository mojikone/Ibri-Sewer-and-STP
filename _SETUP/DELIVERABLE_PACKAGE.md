# The deliverable package: fixed list

**When the engineer asks for "the deliverable package", this list is what he means.** Agreed 2026-12-29, after meetings where each time
something was missing. Build it complete, in `OUTPUT/` of the working folder, run the two checkers on a copy in another folder, and only then hand it over.
He copies it to the server himself: **W: is read-only for us.** Latest package and all its scripts: `W26 QGIS maps and guideline comparison/` (the first was W25).

| Folder | What must be in it |
|---|---|
| `0 Contents.pdf` | one page: what each folder holds |
| `1 QGIS` | **one project, everything, organised in groups, ready views (map themes), paths relative.** Two main groups: **Report maps** (one subgroup per map of the report, named by figure number) and **All layers**. Views always include: network by pumping station (one colour each, its lifts from light to dark, thickness by pipe size), self-cleansing at the 2031 peak, pipe depth, average flow per plot in 2031, 2051, 2056 and 2061 on one colour scale · Study area · original settlements (area, population, existing and proposed plots, occupancy) · modified settlements (area, population and flow by year, occupancy, density) · roads · land use plots with use, meters, population and wastewater flow by year · electricity meters · flood hazard 10 to 500 years, in the report's colours · terrain · streams and catchments · existing networks · plants and treated effluent · identified projects · **sewers** (label, start and end manhole, length, DN, slope %, levels, cover, flow, velocity, d/D, drop) with flow arrows and stacked labels L / DN / S · **manholes** (label, ground, invert, depth, diameter, pipes in, number of drops, one column per drop, flow) with stacked labels G / I / D / biggest drop, visible from about 1:12,000 (manholes) and 1:15,000 (sewers) |
| `2 Reports` | the Design Basis Report as submitted (R0, September 2026), latest concept report, self-cleansing note and the Haya and Nama guideline comparison, Word and PDF, no comments or tracked changes |
| `3 Presentations` | every presentation in use |
| `4 SewerGEMS model` | the live model with all its result files |
| `5 KMZ` | SC1 to SC4, 2056: Google Earth's own circle icons, small icons and labels |
| `6 DWG` | SC1 to SC4, 2056, in the look of a SewerGEMS export, with arrows |
| `7 Excel` | BOQ and capital cost · financial comparison · tractive force (171 L/person/day, 4.8 persons per proposed plot) · population and flow every year, per settlement and per plot · the SewerGEMS tables of all designs |
| `8 Maps` | every map and figure of the report, plus clean additional maps |
| `9 Standards` | Nama full set (guidelines, specifications, drawings, GIS requirements) and Haya full set |
| `10 Technical references` | the papers and statistics the work uses (Mara, NCSI, ...) |

## Rules

- **Only needed columns, plain names.** No internal field, script name, folder tag, revision tag, "old", "copy", "(1)". No empty column.
- **One set of values.** QGIS, KMZ, DWG and Excel are all built from the tables SewerGEMS shows. Settlement population and flow, plant numbers and flood colours are the report's.
- **Say "property", never "dwelling".** The second plant of SC3 and SC4 is **STP-3** (the received GIS files call it STP-5).
- **Paths inside the package stay within 110 characters.** The `temp` folder on the server is 108 long and Windows stops at 259, so the package folder there may have a name of up to 39 characters.
- The report, its maps, the BOQ and the financial comparison stay as issued unless he asks for a new issue. No sheet comparing versions.
- Look at every map and at the QGIS views as pictures. Read the DWG back from AutoCAD.

## Check, always on a copy in another folder

```
python _SETUP/check_deliverable_package.py "<copy>"                                 # every item present, every file opens, names, texts, totals QGIS = Excel
python-qgis-ltr.bat _SETUP/check_package_qgis.py "<copy>"                           # every layer valid, inside the package, right coordinates
```

Both must end with **0 problems**. The checker's list `NEED` is this table in code: change both together.
