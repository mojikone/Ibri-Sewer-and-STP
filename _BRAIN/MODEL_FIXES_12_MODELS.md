# The 12 concept-design SewerGEMS models: corrections (single register, kept in _BRAIN so it outlives any W# folder)

# W22: corrections to the 12 concept-design SewerGEMS models (the single register)

**Read this first in any chat that touches the 12 models (SC1-SC4 x 2051/2056/2061).** It holds every issue found,
every decision and every rule for the corrected models. Add to it; do not start a second list elsewhere.

- Started 2026-12-24. W22 = a copy of W18's engine (`py/`, `sewergems_api/`, `data/`, `docs/`, `results/loads`,
  `results/final_0.75pc_SC1-SC4/inputs`, `fixed_stations.json`). The issued SC1-2056 is kept as
  `results/final_0.75pc_SC1-SC4/SC1-2056_issued/` for before/after comparison.
- W18 stays the record of the issued concept report (First Issue 3 Dec 2026). W20/W21 (client's December rules,
  self-cleansing note) are a separate track and are NOT the basis here.

## Decisions (engineer)

| # | Date | Decision | Status |
|---|---|---|---|
| M0 | 2026-12-24 | **Basis A: the issued concept report's basis** (W18 flows per plot/manhole, design years 2051/2056/2061, self-cleansing 0.75 m/s above DN200 at the 2031 peak, Table 11 minimum gradients, d/D 0.65 to DN355 and 0.50 above, Colebrook-White ks 1.5 mm, 720 L/km/day infiltration, Peltier-Merrimack peaking, SewerGEMS catalogue sizes). Not the W20 client rules. | agreed |
| M0b | 2026-12-24 | **Order: SC1-2056 first with our own engine, show the engineer, then the other 11, then SewerGEMS, then the web app** (sewer.omanfp.com, in a child session, once the models are final). | agreed |
| M0c | 2026-12-24 | **Self-cleansing adds tractive force: every pipe carries at least 1 Pa at max(2031 peak, 1.5 L/s)**, Mara, Sleigh & Tayler, the source G203 p27 cites for Smin = 5.5e-3 tau^1.23 Q^-0.461 (Q in L/s). At 1.5 L/s that is 0.46 %, so DN200 at its Table 11 0.50 % already meets it (the concept report's basis, engineer). Rule per pipe: gradient = max(Table 11 minimum, 1 Pa slope); pipes above DN200 also steepened toward 0.75 m/s at the 2031 peak within the cap, as issued. The client tables carry the shear stress per pipe as the proof. | agreed |
| M1 | 2026-12-24 | **Manhole invert = the lowest pipe invert at that manhole.** No manhole deeper or shallower than its lowest pipe; check every manhole in every model. | to do |
| M2 | 2026-12-24 | **Falling ground: pipes follow the ground at minimum cover**, gradient up to 4 % (standard drawings), velocity <= 3.0 m/s at the design flow (G203 p27). Today every pipe is laid at the Table 11 minimum and pushed down until its downstream end has cover, so its upstream end is deeper than needed (3,190 pipes, 245 km in SC1-2056). Keep cover at the minimum wherever the ground allows. | to do |
| M3 | 2026-12-24 | **Drops.** Backdrop manholes are cheap and acceptable; **vortex drop shafts (drops over 2 m, G203 p30) are to be avoided as far as possible.** A drop over 0.6 m needs a backdrop (G203 p30). Remove or reduce a drop where the fix is easy; never at the cost of a deeper network downstream. Order of fixes, least disruptive first: (1) steepen the incoming branch (<= 4 %, <= 3 m/s) so it arrives lower; (2) steepen the last pipe(s) before the junction, same limits; (3) connect the branch at a manhole further downstream, only where the main does not end deeper at its outlet; (4) stepped drops of 2 m or less over successive manholes; (5) backdrop 0.6-2 m; (6) vortex shaft over 2 m only as the last resort, listed. | to do |
| M4 | 2026-12-24 | **Manhole spacing per G203 Table 12 (p30): DN200-315 100 m, 350-900 120 m, 1000-1400 150 m, over 1400 200 m**, and engineered: spread evenly along a street (230 m -> 80 + 80 + 70, not 100 + 100 + 30). | to do |
| M5 | 2026-12-24 | **Sharp bends are manholes, not bends.** In SewerGEMS a conduit vertex acts as a bend; a sharp change of direction must be a manhole. Threshold to be set from the guideline / standard drawings and stated. | to do |
| M5b | 2026-12-24 | **One fixed gradient along a street run** (W18 rule kept): successive pipes in a straight run of one size keep one gradient, changed only where the ground falls steeper than that gradient (then follow the ground at minimum cover, M2) or where the run turns or changes size. | agreed |
| M6 | 2026-12-24 | **Pipe size never decreases downstream**; where the size increases at a manhole, crowns line up (soffit matching), not inverts. | check |
| M7 | 2026-12-24 | **A manhole at every junction and every change of direction, size or gradient.** Re-spacing (M4) must not remove any of these. | check |
| M8 | 2026-12-24 | **Depth and pumping stations re-checked after the fixes**: steepening can push manholes past 12 m; the station count may change and must be reported. | check |
| M9 | 2026-12-24 | **SewerGEMS traps already paid for**: repeat the design until no pipe size changes; analysis years LOCAL alternatives and calc options, no resizing in analysis; diameter read from the catalogue size reference, not the stale typed field; flows stored in cfs. | standing |
| M10 | 2026-12-24 | **Pumping stations and rising mains re-checked** if the flows reaching them change. | check |
| M11 | 2026-12-24 | **Naming correct for every element**: pipes, manholes, lifts, pumping stations and STPs, consistent with the issued report (STP-1, STP-2, STP-3; pumps P#, lifts P#L#, as the W18 naming) and re-done after new manholes are added (M4, M5); no internal labels in anything the client receives. | to do |
| M12 | 2026-12-24 | **The client checks hydraulics the way SewerGEMS shows them.** Deliver Excel tables for ALL pipes and ALL manholes with SewerGEMS-style headers and units: label, start/stop node, length, size, material, Manning/CW roughness, invert start/stop, slope, flow, capacity (full), d/D, depth of flow, velocity, cover start/stop; manhole label, ground, invert, depth, structure type (drop/backdrop), incoming/outgoing inverts, flow. Every row must be defensible: no d/D over limit, no velocity over 3 m/s, no unexplained drop, no manhole invert mismatch, cover >= minimum. Self-check the tables before they leave. | to do |
| M3b | 2026-12-24 | **Deep drops: decision pending.** Engineer asks whether the re-design is worth it or the client should comment first. Advice given: fix the clear defects first (orientation, naming, spacing, bends, falling-ground cover, station re-cut, client tables), re-measure the drops (shallower mains remove some), then send with a drop schedule (backdrop <= 2 m / vortex > 2 m, counts and indicative cost) for the client's comment before any network-wide drop re-design. | open |
| M3c | 2026-12-24 | **Engineer: fix the clear defects first, send later with a drop schedule** (go-ahead for the engine changes on SC1-2056 in W22). | agreed |
| M15 | 2026-12-24 | **Ground stays the modeller's.** The 0.5 m terrain was tried for every manhole and rejected: local highs up to 8 m (embankments, structures) pushed whole branches deeper (manholes over 12 m 335 -> 466). Moved and new manholes take the modeller's ground interpolated along their street. | done |
| M16 | 2026-12-24 | **Found in the delivered model: three street runs with their inner manholes in reverse order** (O12-M303..M296, O12-M347..M343, O1-M2227..M2221 by the old labels): the first and last pipe of each are drawn 485-534 m from the manhole they join. Pipes, lengths and flow path are right; the manholes are put back in the pipes' order with their ground. Also: 8,712 conduits stored against the flow; stored in the flow direction in the corrected models. | done in the engine |
| M17 | 2026-12-24 | **1 Pa is checked by Colebrook-White as well as Mara's formula** (16 DN250 pipes met Mara at 0.95-1.0 Pa by Colebrook-White); the larger gradient is laid. Steepening aims 0.3 % above 0.75 m/s so no pipe reads 0.749. | done |
| M18 | 2026-12-24 | **Loading and peaking proven, method note `W22.../docs/FLOW_LOADING_AND_PEAKING.md`.** Plot flows = manhole loads exactly (37,892.2 m3/d 2056); all 14,989 loaded manholes kept; 242 edge plots > 200 m from their manhole (0.7 %), 5 plots to another system (6.3 m3/d). Peaking: model table = Peltier (1.5 + 1/sqrt Q, L/s) to 1 L/s (~105 properties) and Merrimack above, to two decimals, on each pipe's cumulative upstream average; infiltration and transfers added unpeaked. New W22 manholes carry no load. | done |
| M19 | 2026-12-24 | **SewerGEMS build of the new layout** (`sewergems_api/lib/W22Build.cs`, `build_w22.ps1`, job 095; inputs `py/w22_sg_inputs.py`): new manholes/pipes copy a neighbour's inputs; every pipe re-joined upstream -> downstream and drawn straight; 17 superseded pipes left inactive. Created pipes came without infiltration (model 12.7 m3/d low at the plant), set by `W22Infil.cs`, job 096. Job 098 (`W22Clean.cs`): slope-versus-size table max 4 % (was Table 11 + 0.0001 %: 5,152 false warnings), lift stubs at 1 %, 722 zero-unit load rows deleted per year; flows = engine within 0.1 % on every pipe. Left on a run: tractive stress (SewerGEMS checks 1 Pa at the actual flow, no 1.5 L/s floor - engineer to decide), max cover 12 m x326 (real), 5 + 2 outfall notes (gravity joins carried as transfers). Review copy: model share `IBRI Sewer/15 IBRI_W22 corrected models/` (scenario 'SC1-2056 design' + 2031/2036 peaks). Before handover: strip the R4 scenarios the file still carries. | SC1-2056 built, under review |
| M20 | 2026-12-24 | **Engineer: self-cleansing velocity is checked at the 2031 flow only; the tractive-force check's flow, per the latest update, is every growth plot at full capacity (4.8 people each), peaked. For now: 1 Pa with 1.5 L/s as the minimum flow on all pipes.** Lift positions: the same in SC1-SC4 for one design year; by design year only P1L1 (2051 -> 2056 316 m, -> 2061 116 m) and P4L4 (100 m in 2061) move; W22 SC1-2056 moved P1L1 219 m (to a new spacing manhole), P4L6 42 m, P4L4 10 m, P4L7 6 m vs issued. | rule recorded; full-capacity tractive flow not yet computed |
| M21 | 2026-12-24 | **Lifts pinned to the SC1-2056 positions in every year (engineer's question, test `W22.../results/lift_position_test/`, `fixed_stations_as_SC1-2056.json`).** SC1-2051: same 5 new lifts, manholes > 12 m 337 -> 343, pipe > 12 m 27.7 -> 28.3 km, deepest 15.91 m both. SC1-2061: free needs a 6th lift (O3-M19) on the W22 layout; pinned keeps 5, manholes > 12 m 363 -> 385, pipe > 12 m 29.3 -> 30.8 km, deepest 16.14 m both. Self-cleansing unchanged (velocity identical). Deepest unchanged; locally near P1L1 a few pipes go deeper (2051: 5 pipes, 3.6 -> 14.1 m; 2061: 20 pipes, 11.7 -> 13.9 m). **Engineer 2026-12-24: pin.** `fixed_stations.json` is now this set for all 12 (W18's kept as `fixed_stations_W18_issued.json`). | decided: pinned |
| M22 | 2026-12-24 | **SC1-2056 tidied for handover: `IBRI_SC1-2056_R1.stsw` (job 101, `W22Tidy.cs` + `Flatten.MergeChain`), on the model share `15 IBRI_W22 corrected models/`.** 4 scenarios: 'SC1-2056 base (2056 design flow)', 'SC1-2056 design (2056 peak flow)', checks at the 2031 and 2036 peaks. Corrected network merged into the one physical alternative 'SC1-2056 network'; 20 old scenarios, 7 option and 10 year-load alternatives, the DESIGN options deleted; labels free of internal tags. Results identical to the untidied model on every conduit (flow, velocity, inverts, size: 0.0 difference). The W22 working file stays as it was. Pattern for the other 11. | done |
| M23 | 2026-12-24 | **The five gravity joins built as real sewers (engineer: "all as gravity joins").** Checked first, each is like a pipe of the network: same size in and out, Table 11 gradient, crowns matched at both ends, the receiving manhole's outgoing pipe the same size continuing (P1-M98 -> P1-M97 DN1400 43 m 0.075 %; P1-M158 -> P1-M157 DN1000 17 m 0.113 %; P2-M144 -> P2-M143 DN630 103 m 0.218 %; P2-M185 -> P2-M184 DN500 64 m 0.267 %; P2-M281 -> P2-M280 DN315 62 m 0.379 %), 0.75 m/s at 2031 on all. Built from R1 into R2 (`W22Joins.cs`, job 103): outfall -> manhole, sewer copied from the arriving pipe, transfer rows at the receivers deleted. **Result (job 103, `IBRI_SC1-2056_R2.stsw` on the share): built and solved, d/D within limits, join sewers 0.82-0.99 m/s at 2056. But the flow changes:** with a real pipe SewerGEMS peaks on the whole upstream population (Merrimack on the total) instead of adding the two peaks, so 430 pipes carry up to 13 % less; plant P1 at 2056 85,341 -> 79,458 m3/d (-6.9 %); above DN200 under 0.75 m/s at 2031 9.2 -> 27.0 km (240 pipes newly under, lowest 0.72 m/s). The engine (and the issued W18 basis) adds the joined subnetwork's PEAK as a transfer: conservative for size, optimistic for cleansing. Fix = engine peaks cumulatively across gravity joins, then re-steepens. **Engineer 2026-12-24: "rerun as this is the right action". Done:** `final_design.py` carries a gravity-joined subnetwork's average flow, length and incoming transfers through the join and peaks them with the receiver's (pumped flows stay added as peaks). SC1-2056 rerun: 181 sizes and 307 gradients changed, 367 inverts moved (max 1.22 m); above DN200 under 0.75 m/s at 2031 back to 9.2 km; manholes > 12 m 365 -> 368; plant P1 2056 peak 79,458 m3/d (was 85,341), P2 12,713 (was 14,385). Set on R2 as `IBRI_SC1-2056_R3.stsw` (job 105, `update_cp` inputs): model = engine within 0.1 % on all 20,773 pipes, d/D 0 over, 9.2 km in both. R3 + tables on the share. **The plant peak flows differ from the issued W18 figures; the other 11 cases need the same rerun.** | done (SC1-2056) |
| M13 | 2026-12-24 | The fixes change depths, drops and possibly stations, so the corrected models will not match the issued report's lengths, depths, stations and BOQ: the handover needs a covering note or a report revision (engineer to decide). | open |

## Notes behind the deep-drop decision (2026-12-24, engineer asked to keep them)

- **Vortex drop shaft:** a vertical shaft where the flow enters tangentially and spirals down the wall around an air
  core, dissipating its energy without scouring the shaft or the benching. G203 p30 requires one where a drop exceeds
  2 m; up to 2 m an external **backdrop** (vertical drop pipe outside the manhole) suffices, and a drop over 0.6 m needs
  one. A vortex shaft costs several times a backdrop and needs ventilation and maintenance access.
- **Why not re-design the network for every drop now:** many of the ~1,300 drops over 2 m are shallow streets joining
  a main that is deep only because it was laid flat on falling ground; re-laying at minimum cover (M2) removes part of
  them by itself. Many of the rest become one or two backdrops of 2 m or less on the branch's last manholes, cheap and
  with no layout change. What remains (vortex shafts vs reshaping the network) is a cost choice for the client.
- **Why not send the models as they are:** the client would find, in the tables he checks, defects we already know
  and that break NWS's own rules (pipes stored against the flow, spacing over Table 12, bends without a manhole, pipes
  too deep on falling ground). His comments would be on our errors, not his choices, and the second review would land
  on a model he has already judged wrong.
- **What goes to the client for comment:** the corrected models plus a **drop schedule**: one row per manhole with a
  drop over 0.6 m (manhole, coordinates, ground, incoming pipe and invert, outgoing invert, drop height, manhole depth,
  proposed structure: none / backdrop <= 2 m / stepped backdrops / vortex shaft, indicative cost), a summary by class
  with total cost, and a map; plus the cost of avoiding the shafts. He chooses; then the network-wide drop work.

## Audit of the delivered SC1-2056 model (2026-12-24, `py/audit_model.py`, read from the .stsw.sqlite, design scenario)

Pipes oriented by invert first: **8,712 of 19,083 conduits are stored downstream-first** in the model (without that, a
naive check reports 253 false size decreases). 19,083 pipes, 1,497.8 km, deepest manhole 16.14 m.

| Issue | Measured | Note |
|---|---|---|
| M1 manhole invert vs lowest pipe | **0 mismatches** (manholes, all) | What shows on the profiles is M3: branches arriving metres above the manhole floor. Outfalls, wet wells and lift stubs still to check |
| Cover below 1.3 m over the soffit | 0 | |
| M2 upstream end deeper than the cover needs, on falling ground | **2,552 pipes, 198.6 km**, mean 0.75 m too deep | the earlier 3,190 / 245 km came from the engine's tables with a looser test; this is the model itself |
| M3 drops 0.6-2 m (backdrop) | **1,680** invert to invert; 1,655 above the crown-matched level | G203 p30: backdrop over 600 mm invert drop, max 2 m |
| M3 drops over 2 m (vortex shaft) | **1,298**; 1,286 above crown level; largest 12.99 m | shallow branches into deep mains |
| M4 pipe longer than Table 12 spacing | **1,011 pipes**; median 106 m, largest 410.7 m (P2-P1486, DN200) | most are the modeller's ~100 m pipes a few metres long |
| M5 bend inside a conduit | over 30 deg: **719**; over 45 deg: 536 (spikes under 0.5 m removed) | each needs a manhole at the vertex |
| M6 size smaller downstream | 0 | |

## Engine facts (where each issue comes from)

- Design: `py/final_design.py` (flows, sizes at Table 11 gradients); inverts re-laid by `py/split_deep_subnetworks.py`
  `relay()`: upstream invert = min(lowest arriving invert, crown match, cover limit at BOTH ends with the Table 11
  gradient) -> the downstream-end cover drives the upstream end down on falling ground (M2).
- Layout (pipes, manholes, ground) = the modeller's R4 model; the engine never moved or added a manhole (M4, M5).
- SewerGEMS inputs: `py/final_sg_inputs.py` -> bridge `lib/FinalBuild.cs` (manhole invert = lowest invert, M1 to verify
  in the saved models themselves, `.stsw.sqlite` read directly).

## Progress log

| Date | What | Result |
|---|---|---|
| 2026-12-24 | W22 created; register written | - |
| 2026-12-24 | **SC1-2056 corrected in the engine** (`py/layout_fix.py`, `py/split_deep_subnetworks.py` relay, `py/w22_run_case.py`, `py/final_naming.py`, `py/w22_client_tables.py`) | 1,713 manholes added (1,054 at bends), 0 pipes over Table 12 spacing, 0 bends inside a pipe; 3,550 pipes follow the ground; pipes too deep on falling ground 2,552 -> 152 (116 held at the 4 % cap); cover, d/D, 3 m/s, 1 Pa: 0 failures; above DN200 under 0.75 m/s 9.3 km (issued 9.3); stations 23 (as issued); deepest manhole 16.03 m (issued 16.14); drops left for the client: backdrops 1,125, over 2 m 1,218. Tables: `results/.../SC1-2056/client/SC1-2056_hydraulic_tables.xlsx`. SewerGEMS not yet built (bridge watcher stale). |
