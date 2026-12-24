# Flow loading and peaking: how the design flow reaches every pipe (W22, SC1-2056)

The chain a reviewer will ask about, each step with the rule, the source and the check that proves it.
Register: `_BRAIN/MODEL_FIXES_12_MODELS.md` (M18). Checked 2026-12-24 on the corrected SC1-2056 layout.

## 1. Plot -> average flow (unchanged from the issued basis A)

- Settlement population: the team's three-method mean (NCSI, meters x 4.8, APSR), capped at the settlement's capacity.
- Average flow = population x 171.03 L/person/day (team sheet 'Base Demand' H4). No infiltration at this step.
- Existing plots carry the 2026 flow in the pattern of their 2024 flow; growth above 2026 is shared equally by the growth plots
  (future, 200-3,000 m2, home-shaped, not agricultural/heritage/industrial/grove/estate).
- Industrial estates added on their own plots: 316.4 m3/d.
- Script `py/nws_loads.py` -> `results/loads/plot_loads.csv`; independent audit `results/loads/audit.md` (44 checks).

## 2. Plot -> manhole

- Each plot loads the manhole the modeller's plot layer names (`HMINNODE`); plots without one go to the nearest manhole with a
  load row. Plots whose manhole is in the deactivated network, or more than 200 m from any active sewer, are reported as not
  carried (1,128 m3/d in 2056) and not loaded.
- Checks on the W22 layout (`results/loads/w22_plot_manhole_check.csv`):

| Check | Result |
|---|---|
| Sum of carried plot flows 2056 = sum of manhole loads | 37,892.2 = 37,892.2 m3/d (exact) |
| Loaded manholes (14,989) present and active in the corrected network | all, 0 lost |
| Plot to its manhole, median / 90 % / 99 % | 37 / 66 / 170 m |
| Plots loaded more than 200 m from their manhole | 242 plots, 268 m3/d (0.7 %): network-edge plots (their manhole is also their nearest, 98 % same system); largest a government plot 81.6 m3/d at 265 m |
| Plots loaded into another system than the nearest manhole's, with the nearest > 50 m closer | 5 plots, 6.3 m3/d |
| Manholes added by W22 (bends, spacing) | carry no load; the plots stay on their original manhole (the flow enters the same pipe a few tens of metres upstream; 201 plots now sit > 50 m further than before) |

## 3. Average -> peak (SewerGEMS Extreme Flow Setup)

- Rule (PAM-GUD-201 p71 §7.4.2): Merrimack `Qpdf = 2.65 Qadf^0.879` (Ml/d), i.e. PF = 2.65 Qadf^-0.121, "is to be used" for a
  catchment of over 100 properties; p72: alternatively Peltier PF = 1.5 + 1/sqrt(Qadf), Qadf in L/s.
- Applied as: Peltier up to 1.0 L/s average, Merrimack above. 1.0 L/s = about 105 properties (4.8 people x 171.03 L/d =
  0.0095 L/s per property), so the switch sits at the guideline's 100-property line.
- The model's table 'Peltier100-Merriamck' (model's spelling) read back from R4: 0.1 L/s 4.66, 0.5 2.91, 1.0 2.50 (Peltier
  formula 4.66 / 2.91 / 2.50); 1.001 L/s 3.56, 2.0 3.28, 5.0 2.93 (Merrimack 3.56 / 3.28 / 2.93). Linear between rows.
- How SewerGEMS applies it: loads are unit sanitary loads (1 m3/d per unit). At each pipe it sums the average load of every
  manhole upstream (its own upstream manhole included), reads PF for that cumulative average, and multiplies. The peak is
  therefore taken on the pipe's whole catchment, never a sum of peaks.
- Added after peaking, not peaked: infiltration 720 L/km/day on every conduit upstream; transfers (the peak outflow of an
  upstream pumped system, entered at the receiving manhole).
- Proof: the own engine reproduces SewerGEMS flows within 0.1 % on every pipe (issued SC1-2056; W22 job 096 rechecked).

## 4. Doing it with other tools

- **QGIS (allocation only):** Join attributes by location / by nearest (plot -> manhole) or by `HMINNODE`, then Aggregate
  (sum of Q per manhole) -> CSV. QGIS has no network accumulation, so it cannot peak: peaking needs the cumulative upstream
  average at each pipe, which is a network calculation.
- **SewerGEMS (allocation and peaking):** LoadBuilder takes the plot layer (point or polygon load data; nearest node or polygon
  overlay) and writes the manhole loads; unit sanitary loads + an Extreme Flow Setup (table, as here) do the peaking in the
  analysis. Pattern loads are NOT peaked by the Extreme Flow Setup (W17 finding), hence unit loads.
- **The own engine (`py/final_design.py`):** the same accumulation and table in Python; used to design, SewerGEMS to confirm.

## 5. Items the client may raise

- The step at 1 L/s (PF 2.50 -> 3.56): a consequence of the guideline's two formulas, not a modelling choice; peak flow still
  rises downstream.
- Model warnings on a run: 550 manholes with a load row of zero units (plots with no flow in that year), and the gravity design
  constraints in the model (max slope, max cover, tractive stress) not set to the project's criteria, which flags thousands of
  pipes that meet them. To be cleaned before handover.
