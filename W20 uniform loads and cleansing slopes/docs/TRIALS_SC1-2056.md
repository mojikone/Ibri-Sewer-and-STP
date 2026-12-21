# W20 slope trials on SC1-2056 (2026-12-14)

Engine: `py/split_deep_subnetworks.py` (W18's, reproduces W18 SC1-2056 exactly with no switches; W20 switches
`--w20loads --mincover --rule=tau,floor,smax[,vcap,steps]`), grid `py/slope_trials.py grid1|grid2`, judged by
`py/trial_compliance.py`. Outputs `results/trials/`. Loads: equal share per plot (D1), `results/loads/` (2031 total
22,347 m3/d, W18 22,391; per manhole P5-P95 -3.0 to +2.5 m3/d).

**Station counts are a fresh search (no engineer-fixed stations, no reduction pass).** W18's 23 for this case came
after the engineer's reductions; the same search on W18's rule gives 29 here (T01). Compare rows with each other.

## Yardstick
A pipe passes if it reaches 0.75 m/s at the 2031 peak, or its gradient reaches Mara's tractive gradient
(G203 p27 4.2.2.1: Smin = 2.33e-4 tau^1.23 Q^-0.461, Q m3/s) at 1.5 Pa and Q = max(2031 peak, 1.5 L/s).

## Results (SC1-2056, 1,493 km)

| Trial | Rule | Stations | MH >12 m | Mean depth m | Trench area km2 | Passes yardstick | 0.75 m/s reached |
|---|---|---|---|---|---|---|---|
| T01 | W18 rule (>DN200 to 0.75 m/s, max 0.75 %) | 29 | 266 | 3.59 | 5.38 | 15 % | 78 km |
| T02 | T01 + min-cover re-lay on falling ground (D6) | 29 | 264 | 3.54 | 5.30 | 26 % | 80 km |
| V1.0 | velocity first, else 1.0 Pa @1.5 L/s | 31 | 348 | 3.59 | 5.38 | 26 % (100 % at 1.0 Pa) | 98 km |
| **V1.5** | **velocity first, else 1.5 Pa @1.5 L/s, 0.05 % steps** | **77** | **1,035** | **4.76** | **7.11** | **99.8 %** | **98 km** |
| V1.5-steps | same, rounded up to the client's steps 0.75/1/1.5/2 % | 133 | 1,457 | 5.37 | 7.98 | 99.8 % | 97 km |
| V1.5 q2 | 1.5 Pa @2.0 L/s floor | 63 | 697 | 4.38 | 6.54 | 31 % (100 % at its floor) | 98 km |
| V1.5 q3 | 1.5 Pa @3.0 L/s floor | 46 | 418 | 3.99 | 5.98 | 28 % (100 % at its floor) | 98 km |
| V2.0 q3 | 2.0 Pa @3.0 L/s | 92 | 1,106 | 4.81 | 7.17 | 99.8 % | 98 km |

No pipe over 3 m/s in any trial. Residual 3.4 km failing in every compliant trial: pipes above DN200 whose
velocity/tractive gradient exceeds the 4 % cap or that the cuts left; to list in stage C.

## What the numbers say
1. **0.75 m/s is reachable on only ~98 km (7 %).** 76 % of pipes carry a 2031 peak under 1.5 L/s; a DN200 head
   pipe cannot reach 0.75 m/s at any sensible gradient. "Velocity first" decides 7 % of the network; the tractive
   rule and its **discharge floor decide the other 93 %**.
2. **The floor sets the gradient, not the 4 % cap.** At 1.5 Pa: floor 0.5 L/s -> 1.27 %, 1.0 -> 0.93 %, 1.5 -> 0.77 %,
   2.0 -> 0.67 %, 3.0 -> 0.56 %. With any floor >= 0.5 L/s the tractive gradient never passes 1.3 %, so 1.5-4 %
   never binds (all smax variants identical). The client's ~3.1 % head pipe is 1.5 Pa at about 0.07 L/s, i.e. the
   peaked flow of a few houses with **no floor**.
3. **Recommended floor 1.5 L/s** (Mara and Sleigh's minimum design flow, the peak of a WC flush; already the
   project's W8 value): below it flow arrives as flush waves, not steady flow, so designing for 0.07 L/s steady flow
   asks the pipe to cleanse a flow that does not occur as such.
4. **The client's steps cost 56 stations for no cleansing gain** (V1.5 vs V1.5-steps): rounding 0.77 % up to 1.0 %.
   Lay at 0.05 % steps.
5. **Cost of full 1.5 Pa compliance vs W18's rule: about +48 stations before reduction, mean depth +1.2 m,
   trench area +34 %, 1,035 manholes over 12 m.** 1.0 Pa costs almost nothing (31 stations) but is not the
   client's 1.5 Pa.

## Not done yet
- 2071 step-back check (D9): needs a 2071 design run (`final_design.py SC1 2071`); not run.
- Station reduction pass (engineer's logic, W18 `reduce_stations.py`) on the chosen rule.
- Uniform slope per street run (D5) is W18's run logic for steepened pipes; not re-checked for all sizes.

## Ladders (2026-12-15, engineer's request; velocity first, else tractive at the pipe's own 2031 peak, no floor:
## the ladder's top step is the floor). Pumping stations, fresh search, SC1-2056

| Ladder top (steps down to the minimum gradient) | 1.5 Pa | 1 Pa | Mean depth m (1.5 / 1 Pa) |
|---|---|---|---|
| 4 % (4, 3, 2.5, 2, 1.5, 1, 0.75) | 1,600 | 1,097 | 6.8 / 6.2 |
| 3 % | 1,254 | 839 | 6.5 / 6.1 |
| 2 % | 753 | 498 | 6.0 / 5.7 |
| 1.5 % | 511 | 355 | 5.5 / 5.4 |
| 1 % | 276 | 208 | 4.8 / 4.7 |
| 0.75 % | 160 | 131 | 4.3 / 4.2 |
| 0.5 % | 47 | 46 | 3.5 / 3.5 |
| floor 1.5 L/s, 0.05 % steps (14 Dec) | 77 | 31 | 4.8 / 3.6 |
| W18 rule (T01) | 29 | | 3.6 |

Extras: same top at 0.05 % steps instead of the ladder: 4 % 1,183 / 766 (vs 1,600 / 1,097), 2 % 487 / 289 (vs 753 / 498),
1 % 145 / 98 (vs 276 / 208) - the ladder's rounding adds 40-90 % more stations, but the 0.05 % runs leave more
manholes over 12 m. "Steepen only where free": 29 stations and no cleansing gain (18-32 % pass, as the W18 rule) -
on Ibri's flat ground any steepened pipe deepens everything downstream. Results: `results/trials/trials_SC1-2056_ladders*.csv`.
