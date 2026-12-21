"""SC1 slope alternatives with the W18 routing and hydraulic basis and W21 depth controls."""
from collections import defaultdict, deque
from pathlib import Path
import argparse
import json
import math

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import LineString, Point


PARSER = argparse.ArgumentParser()
PARSER.add_argument("working", type=Path)
PARSER.add_argument("--extend-2051", action="store_true")
PARSER.add_argument("--network-cases", action="store_true")
PARSER.add_argument("--ladders-only", action="store_true")
ARGS = PARSER.parse_args()
WORK = ARGS.working.resolve()
ROOT = WORK.parent
W20 = ROOT / "W20 uniform loads and cleansing slopes"
W18 = ROOT / "W18 NWS scenarios 2056-2071"
REFERENCE = W20 / "results/W18_reference_SC1-2056"
EXPORT = REFERENCE / "exports"
OUTPUT = WORK / "2056_slope_ladders" / "results" if ARGS.ladders_only else WORK / "results"
OUTPUT.mkdir(parents=True, exist_ok=True)
G, NU, KS, COVER = 9.81, 1.141e-6, 0.0015, 1.3
PEAK_CURVE = np.array([
    (.1, 4.66), (.15, 4.08), (.2, 3.74), (.3, 3.33), (.5, 2.91), (.75, 2.65),
    (1, 2.5), (1.001, 3.56), (1.5, 3.39), (2, 3.28), (3, 3.12), (5, 2.93),
    (7.5, 2.79), (10, 2.7), (15, 2.57), (20, 2.48), (30, 2.36), (50, 2.22),
    (75, 2.11), (100, 2.04), (150, 1.94), (200, 1.88), (300, 1.79),
    (500, 1.68), (750, 1.6), (1000, 1.54)
])
LADDER = (0.04, 0.03, 0.025, 0.02, 0.015, 0.01, .0075)
CAPS = (.04, .03, .02, .015, .01, .0075, .005)
EPS = 1e-8


def trace_inputs(reference=REFERENCE, tag="SC1-2056"):
    export = reference / "exports"
    conduits = pd.read_csv(export / f"conduits_{tag}a.csv").query("active == True").copy()
    nodes = pd.read_csv(export / f"manholes_{tag}a.csv").set_index("id")
    assert conduits.label.is_unique and nodes.index.is_unique
    forward = conduits.start_inv >= conduits.stop_inv
    conduits["up"] = np.where(forward, conduits.start, conduits.stop)
    conduits["dn"] = np.where(forward, conduits.stop, conduits.start)
    conduits["nominal"] = conduits.size_label.str.extract(r"(\d+)")[0].astype(int)
    conduits["base_slope"] = (conduits.start_inv - conduits.stop_inv).abs() / conduits.length_m
    conduits["role"] = "gravity"
    conduits["station"] = ""
    by_labels = dict(zip(nodes.label, nodes.index))
    current = pd.read_csv(reference / "named/stations.csv")
    transfers = pd.read_csv(export / f"transfers_{tag}.csv").query("year == 2031").set_index("source")
    cuts = pd.read_csv(reference / "split" / f"cuts_{tag}.csv").set_index("station")
    reference_pipes = pd.read_csv(reference / "split" / f"pipes_{tag}.csv")
    joins = reference_pipes.query("kind == 'join'")
    edges = []
    for link in joins.itertuples():
        origin = link.label.split("->")[0]
        up, dn = by_labels[origin], int(transfers.loc[origin, "receiver_id"])
        inbound = conduits.loc[conduits.dn.eq(up)].iloc[0]
        edges.append([link.label, up, dn, link.length_m, inbound.nominal,
                      inbound.base_slope, "gravity", ""])
    fixed = {}
    plant_names = {r.name: by_labels[r.old] for r in current.itertuples() if r.kind == "plant inlet"}
    assert plant_names
    for station in current.itertuples():
        up = by_labels[station.old]
        if station.kind == "plant inlet":
            continue
        if station.kind == "pump":
            fixed[up] = station.name
        if station.old in cuts.index:
            cut = cuts.loc[station.old]
            mask = conduits.label.eq(cut["pipe"])
            assert station.kind == "lift" and mask.sum() == 1
            assert int(conduits.loc[mask, "dn"].iloc[0]) == by_labels[cut.receiver]
            conduits.loc[mask, ["role", "station"]] = ["existing_lift", station.name]
        else:
            if station.old in transfers.index:
                dn = int(transfers.loc[station.old, "receiver_id"])
            else:
                assert station.kind == "pump" and station.pumps_to.startswith("STP at "), station
                dn = plant_names[station.pumps_to.removeprefix("STP at ")]
            inbound = conduits.loc[conduits.dn.eq(up)].iloc[0]
            role = "existing_lift" if station.kind == "lift" else "fixed_main"
            edges.append([f"{station.old} transfer", up, dn, station.force_main_m,
                          inbound.nominal, inbound.base_slope, role, station.name])
    fields = ["label", "up", "dn", "length_m", "nominal", "base_slope", "role", "station"]
    links = pd.concat([conduits[fields], pd.DataFrame(edges, columns=fields)], ignore_index=True)
    assert links.label.is_unique and links.up.is_unique and (links.length_m > 0).all()
    assert len(fixed) == int(current.kind.eq("pump").sum())
    assert sum(links.role.eq("existing_lift")) == int(current.kind.eq("lift").sum())
    used = sorted(set(links.up) | set(links.dn))
    nodes = nodes.loc[used].copy()
    # W18 used these surveyed/modelled outfall levels in the re-lay.
    outfalls = gpd.read_file(reference / "split" / f"split_{tag}.gpkg", layer="outfalls")
    for f in outfalls.itertuples():
        if f.name in by_labels and hasattr(f, "ground"):
            nodes.loc[by_labels[f.name], "ground"] = f.ground
    assert nodes.ground.notna().all() and nodes.ground.gt(100).all()
    return links, nodes, fixed, tuple(plant_names.values()), conduits


def plot_loads(nodes, save_assignments=True):
    loads = pd.read_csv(W20 / "results/loads/plot_loads.csv")
    source = Path.home() / "Desktop/Win10 shared folder/IBRI Sewer/14 IBRI_W17/SHP/Plots/Plots.shp"
    plots = gpd.read_file(source, columns=["SETTLE", "STATUS"])
    boundary = gpd.read_file(ROOT.parent / "SHP/Study area/Project Boundary.shp")
    assert len(plots) == len(loads)
    assert plots.SETTLE.fillna("").tolist() == loads.SETTLE.fillna("").tolist()
    assert plots.STATUS.fillna("").tolist() == loads.STATUS.fillna("").tolist()
    inside = shapely.covers(boundary.to_crs(plots.crs).geometry.union_all(), plots.geometry.centroid.array)
    carried = inside & loads.WHY_OUT.isna()
    assigned = loads.loc[carried].groupby("MH_W18").size()
    assert set(assigned.index) <= set(nodes.index)
    counts = assigned.reindex(nodes.index, fill_value=0).to_numpy()
    settlement = pd.read_csv(W20 / "results/loads/settlement_flows.csv").groupby("year").sum(numeric_only=True)
    rate = 0.171028
    # The industrial-estate component is retained on its original plots, as a separate unit load.
    estate = gpd.read_file(ROOT / "W14/shp/PLOTS_load.shp", columns=["S_SPEC"], ignore_geometry=True)
    special = pd.DataFrame({"mh": loads.MH_W18, "volume": estate.S_SPEC.fillna(0)})
    special = special.loc[carried].groupby("mh").volume.sum().reindex(nodes.index, fill_value=0).to_numpy()
    years = [2031, 2051, 2056, 2061, 2066, 2071]
    volume = {year: float(settlement.loc[year, "pop_used"] * rate) for year in years}
    unit_loads = {year: (counts * volume[year] / int(inside.sum()) + special) for year in years}
    details = {"inside": int(inside.sum()), "existing": int((inside & loads.STATUS.eq("Existing")).sum()),
               "connected": int(carried.sum()), "all": len(loads), "population_2031": round(settlement.loc[2031, "pop_used"]),
               "domestic_2031_m3d": volume[2031], "unit_2031_lpd": 1000*volume[2031]/int(inside.sum()),
               "routed_2031_m3d": float(unit_loads[2031].sum()), "estate_carried_m3d": float(special.sum())}
    if save_assignments:
        pd.DataFrame({"node":nodes.index, "connected_plots":counts}).to_csv(OUTPUT/"plot_assignments.csv",index=False)
    return unit_loads, details


def section(diameter, relative_depth):
    theta = 2 * np.arccos(np.clip(1 - 2 * relative_depth, -1, 1))
    area = diameter**2 / 8 * (theta - np.sin(theta))
    radius = np.maximum(area / np.maximum(diameter * theta / 2, 1e-30), 1e-16)
    return area, radius


def velocity(radius, slope):
    term = np.sqrt(8 * G * radius * np.maximum(slope, 1e-15))
    return np.maximum(0, -2 * term * np.log10(KS / (14.8 * radius) + 2.51 * NU / (4 * radius * term)))


def slope_at_velocity(q, d, v):
    """Solve in normal depth for A = Q/v, then invert the W18 Colebrook–White equation."""
    lo, hi = np.zeros(len(q)), np.ones(len(q))
    for _ in range(34):
        mid = (lo + hi) / 2
        a, _ = section(d, mid)
        smaller = a < q / v
        lo, hi = np.where(smaller, mid, lo), np.where(smaller, hi, mid)
    _, radius = section(d, (lo + hi) / 2)
    lo, hi = np.full(len(q), 1e-12), np.full(len(q), 4.0)
    for _ in range(44):
        mid = (lo + hi) / 2
        smaller = velocity(radius, mid) < v
        lo, hi = np.where(smaller, mid, lo), np.where(smaller, hi, mid)
    return np.where(q > 0, hi, np.inf)


def normal_depth(q, d, s):
    lo, hi = np.zeros(len(q)), np.full(len(q), 0.82)
    for _ in range(32):
        mid = (lo + hi) / 2
        a, r = section(d, mid)
        shallow = a * velocity(r, s) < q
        lo, hi = np.where(shallow, mid, lo), np.where(shallow, hi, mid)
    a, r = section(d, (lo + hi) / 2)
    return (lo + hi) / 2, np.where(q > 0, velocity(r, s), 0)


class Model:
    def __init__(self, links, nodes, fixed, plants, conduits, scenario_code="SC1", output=OUTPUT):
        self.scenario_code, self.output = scenario_code, output
        self.links, self.nodes = links, nodes
        self.x, self.y, self.z = (nodes[col].to_numpy() for col in ("x", "y", "ground"))
        self.up = nodes.index.get_indexer(links.up)
        self.dn = nodes.index.get_indexer(links.dn)
        self.length = links.length_m.to_numpy()
        self.nominal = links.nominal.to_numpy().astype(int)
        self.pumped = links.role.eq("fixed_main").to_numpy()
        self.previous_lifts = links.role.eq("existing_lift").to_numpy()
        self.fixed = {nodes.index.get_loc(n): name for n, name in fixed.items()}
        self.plants = {nodes.index.get_loc(plant) for plant in plants}
        self.limit = np.full(len(nodes), 12.0)
        for node in self.fixed:
            self.limit[node] = 16.5
        self.outgoing = dict(zip(self.up, range(len(links))))
        self.incoming = defaultdict(list)
        for edge, node in enumerate(self.dn):
            self.incoming[node].append(edge)
        indegrees = np.bincount(self.dn, minlength=len(nodes))
        queue = deque(np.flatnonzero(indegrees == 0))
        self.order = []
        while queue:
            node = queue.popleft()
            if node not in self.outgoing:
                continue
            k = self.outgoing[node]
            self.order.append(k)
            downstream = self.dn[k]
            indegrees[downstream] -= 1
            if not indegrees[downstream]:
                queue.append(downstream)
        assert len(self.order) == len(links), "The transfer-inclusive network must have no cycles."
        self.angle = np.arctan2(self.y[self.dn] - self.y[self.up], self.x[self.dn] - self.x[self.up])
        self.fall = (self.z[self.up] - self.z[self.dn]) / self.length
        cat = pd.read_csv(W18 / "results/final_0.75pc_SC1-SC4/inputs/catalogue.csv")
        self.cat_sizes = cat.nominal_mm.to_numpy()
        self.cat_d = cat.inside_mm.to_numpy()/1000
        self.cat_min = np.interp(self.cat_sizes, [200,250,315,400,500,600,700,800,900],
                                 [.005,.00375,.0027,.00205,.00155,.00125,.001,.00085,.00075])
        # Use approved equivalent sizes in the SC1 catalogue and the report's 0.50% DN200 minimum.
        approved = conduits.groupby("nominal").base_slope.median().to_dict()
        approved[200] = .005
        for i, size in enumerate(self.cat_sizes):
            self.cat_min[i] = approved.get(size, self.cat_min[i])
        self.max_fill = np.where(self.cat_sizes <= 350, .65, .50)
        a, r = section(self.cat_d, self.max_fill)
        self.min_grade_capacity = a * velocity(r, self.cat_min)

    def flows(self, local, pumps):
        base, infiltration, transferred = (np.zeros(len(self.nodes)) for _ in range(3))
        q = np.zeros(len(self.links))
        for k in self.order:
            u, d = self.up[k], self.dn[k]
            domestic = base[u] + local[u]
            inflow = infiltration[u] + (0 if pumps[k] else self.length[k] * .00072)
            factor = np.interp(domestic/86.4, PEAK_CURVE[:, 0], PEAK_CURVE[:, 1])
            q[k] = domestic * factor + inflow + transferred[u]
            if pumps[k]:
                transferred[d] += q[k]
            else:
                base[d] += domestic
                infiltration[d] += inflow
                transferred[d] += transferred[u]
        return q / 86400

    def street_runs(self, sizes):
        runs = np.arange(len(self.links))
        pred = {}
        for node, edges in self.incoming.items():
            nxt = self.outgoing.get(node)
            if nxt is None or self.pumped[nxt] or self.links.role.iat[nxt] != "gravity":
                continue
            candidates = [k for k in edges if not self.pumped[k] and sizes[k] == sizes[nxt]
                          and self.links.role.iat[k] == "gravity"]
            if not candidates:
                continue
            angles = np.abs((self.angle[nxt] - self.angle[candidates] + np.pi) % (2*np.pi) - np.pi)
            j = int(np.argmin(angles))
            if angles[j] <= np.pi / 6:
                pred[nxt] = candidates[j]
        for k in self.order:
            if k in pred:
                runs[k] = runs[pred[k]]
        return runs

    def gradients(self, q31, qy, sizes, tau, cap, floor):
        diameter, minimum = self.cat_d[sizes], self.cat_min[sizes]
        v_required = slope_at_velocity(q31, diameter, .75)
        tractive = .0055 * tau**1.23 * np.maximum(q31*1000, max(floor, 1e-9))**(-.461)
        velocity_trigger = .0075 if floor else cap
        target = np.where(v_required <= velocity_trigger, v_required, tractive)
        bounded = np.minimum(target, cap)
        if floor:
            stepped = np.ceil(bounded/.0005 - EPS) * .0005
        else:
            steps = np.array(sorted(x for x in LADDER if x <= cap)) if cap >= .0075 else np.array([cap])
            stepped = steps[np.minimum(np.searchsorted(steps, bounded-EPS), len(steps)-1)]
        request = np.maximum(minimum, np.where(bounded <= minimum + EPS, minimum, stepped))
        v_cap = slope_at_velocity(qy, diameter, 3.0)
        runs = self.street_runs(sizes)
        uniform = np.zeros(len(sizes))
        ceiling = np.full(len(sizes), np.inf)
        np.maximum.at(uniform, runs, request)
        np.minimum.at(ceiling, runs, v_cap)
        regular = np.maximum(minimum, np.minimum(uniform[runs], ceiling[runs]))
        # Falling terrain may define a new reach. Its grade is limited by velocity and the terrain allowance.
        terrain = np.minimum(np.minimum(self.fall, .10), v_cap)
        steeper_ground = terrain > regular + .0005
        final = np.where(steeper_ground, terrain, regular)
        return final, regular, steeper_ground, runs

    def layout(self, diameter, slopes, forced=()):
        invert = np.full(len(self.nodes), np.inf)
        arriving = invert.copy()
        crown = invert.copy()
        controls = np.full(len(self.nodes), -1, dtype=int)
        ends = np.full((len(slopes), 2), np.nan)
        lifted = self.pumped.copy()
        forced = set(forced)
        blocked = []
        for k in self.order:
            u, d = self.up[k], self.dn[k]
            u_cover = self.z[u] - COVER - diameter[k]
            if self.pumped[k]:
                continue
            s = slopes[k]
            cap_from_dn = self.z[d] - COVER - diameter[k] + s * self.length[k]
            upstream = min(arriving[u], crown[u] - diameter[k], u_cover, cap_from_dn)
            downstream = upstream - s * self.length[k]
            fails = (self.z[u]-upstream > self.limit[u] + EPS or
                     self.z[d]-downstream > self.limit[d] + EPS)
            permitted = d not in self.fixed and d not in self.plants
            if k in forced or (fails and permitted):
                lifted[k] = True
                # Restore the covered channel at the source if the link is pumped.
                invert[u] = min(invert[u], arriving[u] if np.isfinite(arriving[u]) else u_cover)
                continue
            if fails:
                blocked.append(k)
            ends[k] = upstream, downstream
            invert[u] = min(invert[u], upstream)
            if downstream < arriving[d]:
                arriving[d] = downstream
                controls[d] = k
            crown[d] = min(crown[d], downstream + diameter[k])
        invert = np.minimum(invert, arriving)
        missing = ~np.isfinite(invert)
        # A head with only a pumped outlet still has a local incoming chamber.
        for n in np.flatnonzero(missing):
            k = self.outgoing.get(n)
            invert[n] = self.z[n] - COVER - (diameter[k] if k is not None else .1764)
        return invert, ends, controls, lifted, blocked

    def fix_fixed_outfalls(self, diam, grad, constraints=()):
        """Try intermediate upstream lifts for flagged fixed sites, preserving their final gravity approach."""
        forced = set(constraints)
        result = self.layout(diam, grad, forced)
        approaches = sorted({self.up[k] for k in result[4]})
        for node in [*approaches, *self.fixed, *sorted(self.plants)]:
            for _ in range(6):
                depth = self.z[node] - result[0][node]
                if depth <= self.limit[node] + EPS:
                    break
                chain = []
                k = result[2][node]
                if k >= 0 and (node in self.fixed or node in self.plants):
                    k = result[2][self.up[k]]
                while k >= 0 and len(chain) < 18:
                    chain.append(k)
                    k = result[2][self.up[k]]
                if not chain:
                    break
                candidates = []
                for k in chain[:6]:
                    if k in forced or result[3][k]:
                        continue
                    trial = self.layout(diam, grad, forced | {k})
                    new_depth = self.z[node] - trial[0][node]
                    if new_depth < depth - .0001:
                        candidates.append((new_depth > self.limit[node] + EPS, int(trial[3].sum()),
                                           new_depth, self.length[k], k, trial))
                if not candidates:
                    break
                *_, best, result = min(candidates, key=lambda x: x[:-1])
                forced.add(best)
        return result, forced - set(constraints)

    def scenario(self, tau, cap, floor, year, local):
        sizes = np.searchsorted(self.cat_sizes, self.nominal)
        pumps = self.pumped | self.previous_lifts
        stabilized = False
        locked, visited = set(), set()
        for iteration in range(1, 29):
            laid_sizes = sizes.copy()
            q31 = self.flows(local[2031], pumps)
            qy = self.flows(local[year], pumps)
            gradients, uniform, terrain, runs = self.gradients(q31, qy, sizes, tau, cap, floor)
            diameter = self.cat_d[sizes]
            (invert, ends, controls, revised, blocked), relief = self.fix_fixed_outfalls(diameter, gradients, locked)
            q_design = self.flows(local[year], revised)
            area, radius = section(diameter, self.max_fill[sizes])
            capacity = area * velocity(radius, gradients)
            overloaded = ~revised & (q_design > capacity + EPS)
            # Only upsize pipes that fail the design-depth capacity check.
            if np.any(overloaded & (sizes < len(self.cat_sizes)-1)):
                for k in np.flatnonzero(overloaded & (sizes < len(self.cat_sizes)-1)):
                    options = np.arange(sizes[k]+1, len(self.cat_sizes))
                    a, r = section(self.cat_d[options], self.max_fill[options])
                    cap_at_grad = a * velocity(r, np.maximum(gradients[k], self.cat_min[options]))
                    good = options[cap_at_grad >= q_design[k]]
                    sizes[k] = int(good[0] if len(good) else options[-1])
                pumps = revised
                continue
            if np.array_equal(pumps, revised):
                stabilized = True
                break
            pattern = np.packbits(revised).tobytes()
            if pattern in visited or iteration >= 12:
                # Break a depth/peak-flow cycle conservatively using the lifts required by the new pass.
                locked.update(np.flatnonzero(revised & ~pumps & ~self.pumped))
            visited.add(pattern)
            pumps = revised

        sizes = laid_sizes
        q31 = self.flows(local[2031], revised)
        qy = self.flows(local[year], revised)
        ratio, vy = normal_depth(qy, diameter, gradients)
        _, v31 = normal_depth(q31, diameter, gradients)
        tau_slope = .0055 * tau**1.23 * np.maximum(q31*1000, max(floor, 1e-9))**(-.461)
        own_actual = .0055 * tau**1.23 * np.maximum(q31*1000, 1e-9)**(-.461)
        common_slope = .0055 * 1.5**1.23 * np.maximum(q31*1000, 1.5)**(-.461)
        velocities = ~revised & (v31 >= .75 - EPS)
        passes = ~revised & (velocities | (gradients >= tau_slope - EPS))
        common = ~revised & (velocities | (gradients >= common_slope - EPS))
        actual = ~revised & (velocities | (gradients >= own_actual - EPS))
        depth = self.z - invert
        gravity = ~revised
        assert np.allclose((ends[gravity,0]-ends[gravity,1])/self.length[gravity], gradients[gravity])
        assert np.all(self.z[self.up[gravity]]-ends[gravity,0]-diameter[gravity] >= COVER-EPS)
        assert np.all(self.z[self.dn[gravity]]-ends[gravity,1]-diameter[gravity] >= COVER-EPS)
        lowest = np.full(len(self.nodes), np.inf)
        np.minimum.at(lowest,self.up[gravity],ends[gravity,0])
        np.minimum.at(lowest,self.dn[gravity],ends[gravity,1])
        with_gravity = np.isfinite(lowest)
        assert np.allclose(invert[with_gravity], lowest[with_gravity], atol=1e-7)
        flats = gravity & ~terrain
        assert np.allclose(gradients[flats],uniform[flats])
        flagged_fixed = {name: round(float(depth[n]), 3) for n, name in self.fixed.items()
                         if depth[n] > 16.5 + EPS}
        outside = np.flatnonzero(depth > self.limit + EPS)
        lifts = revised & ~self.pumped
        total_m = float(self.length[gravity].sum())
        site = f"S {cap*100:g}% {tau:g} Pa" if not floor else f"F 1.5 L/s {tau:g} Pa"
        key = f"{self.scenario_code}-{year}_" + (f"S{cap*100:g}" if not floor else "F") + f"_{tau:g}Pa"
        def km(mask):
            return round(float(self.length[mask].sum())/1000, 4)
        def pct(mask):
            return round(float(self.length[mask].sum())/total_m*100, 4)
        stats = {"id": key,"case": site,"year":year,"tau":tau,"cap_pct":cap*100,"floor_ls":floor,
                 "fixed_pumps":len(self.fixed),"lift_count":int(lifts.sum()),"stations":int(lifts.sum()+len(self.fixed)),
                 "existing_lifts_retained":int((lifts & self.previous_lifts).sum()),
                 "existing_lifts_replaced":int((gravity & self.previous_lifts).sum()),
                 "added_lifts":int((lifts & ~self.previous_lifts).sum()),"relief_lifts":len(relief),
                 "mean_depth_m":round(float(depth.mean()),3),"max_depth_m":round(float(depth.max()),3),
                 "depth_0_3":int((depth<=3+EPS).sum()), "depth_3_6":int(((depth>3+EPS)&(depth<=6+EPS)).sum()),
                 "depth_6_12":int(((depth>6+EPS)&(depth<=12+EPS)).sum()),
                 "depth_12_165":int(((depth>12+EPS)&(depth<=16.5+EPS)).sum()),
                 "depth_over_165":int((depth>16.5+EPS).sum()),"ordinary_over_12":int(sum(n not in self.fixed for n in outside)),
                 "fixed_over_165":len(flagged_fixed),"max_fixed_depth_m":round(float(max(depth[n] for n in self.fixed)),3),
                 "gravity_km":km(gravity),"velocity_km":km(velocities),"velocity_pct":pct(velocities),
                 "rule_pct":pct(passes),"unfloored_pct":pct(actual),"common_15pa_pct":pct(common),
                 "design_velocity_over_3":int((gravity & (vy > 3+1e-5)).sum()),
                 "design_capacity_exceedances":int((gravity & (ratio > self.max_fill[sizes]+1e-6)).sum()),
                 "upsized":int((self.cat_sizes[sizes]>self.nominal).sum()),"iterations":iteration,
                 "cycle_lifts_retained":len(locked),"converged":stabilized}
        pipe_result = self.links.copy()
        pipe_result["final_nominal"] = self.cat_sizes[sizes]
        pipe_result["is_pumped"] = revised
        pipe_result["new_lift"] = lifts & ~self.previous_lifts
        pipe_result["relief_lift"] = np.isin(np.arange(len(revised)), list(relief))
        pipe_result["slope_pc"] = np.where(gravity, gradients*100, np.nan)
        pipe_result["up_invert"],pipe_result["dn_invert"] = ends.T
        pipe_result["q2031_ls"],pipe_result["q_design_ls"] = q31*1000,qy*1000
        pipe_result["v2031_ms"],pipe_result["v_design_ms"] = np.where(gravity,v31,np.nan),np.where(gravity,vy,np.nan)
        pipe_result["passes_screen"] = passes
        pipe_result["terrain_reach"] = terrain
        node_result = pd.DataFrame({"id":self.nodes.index,"label":self.nodes.label.to_numpy(),
                                    "ground":self.z,"invert":invert,"depth":depth,"limit":self.limit,
                                    "fixed_pump":[self.fixed.get(i,"") for i in range(len(depth))]})
        folder = self.output / key
        folder.mkdir(exist_ok=True)
        pipe_result.to_csv(folder / "pipes.csv",index=False,float_format="%.7f")
        node_result.to_csv(folder / "nodes.csv",index=False,float_format="%.7f")
        node_result.loc[outside].to_csv(folder / "depth_flags.csv",index=False,float_format="%.7f")
        (folder/"summary.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
        print(key, stats["stations"], stats["ordinary_over_12"], flagged_fixed, stats["converged"], flush=True)
        return stats


def run_network_cases():
    output = OUTPUT / "network_cases"
    output.mkdir(exist_ok=True)
    comparison = []
    layout_basis = W18 / "results/final_0.75pc_SC1-SC4"
    for scenario in ("SC1", "SC2", "SC3", "SC4"):
        for year in (2051, 2056, 2061):
            tag = f"{scenario}-{year}"
            reference = REFERENCE if tag == "SC1-2056" else layout_basis / tag
            links, nodes, fixed, plants, conduits = trace_inputs(reference, tag)
            unit_loads, basis = plot_loads(nodes, save_assignments=False)
            pd.DataFrame({"manhole_id": nodes.index, "Q_2031": unit_loads[2031],
                          f"Q_{year}": unit_loads[year]}).to_csv(output / f"{tag}_unit_loads.csv", index=False)
            model = Model(links, nodes, fixed, plants, conduits, scenario, output)
            for tau in (1, 1.5):
                stats = model.scenario(tau, .04, 1.5, year, unit_loads)
                comparison.append({"network_scenario": scenario, **stats})
            pd.DataFrame(comparison).to_csv(output / "comparison.csv",index=False)


def main():
    if ARGS.network_cases:
        run_network_cases()
        return
    links, nodes, fixed, plant, conduits = trace_inputs()
    local, basis = plot_loads(nodes)
    (OUTPUT/"load_basis.json").write_text(json.dumps(basis,indent=2),encoding="utf-8")
    model = Model(links,nodes,fixed,plant,conduits)
    model.nodes.reset_index().to_csv(OUTPUT/"network_nodes.csv",index=False)
    if ARGS.extend_2051:
        old = pd.read_csv(OUTPUT/"design_year_check.csv").query("year != 2051")
        new = pd.DataFrame([model.scenario(tau,.04,1.5,2051,local) for tau in (1,1.5)])
        pd.concat([old,new],ignore_index=True).to_csv(OUTPUT/"design_year_check.csv",index=False)
        return
    results = [model.scenario(tau, cap, 0, 2056, local) for cap in CAPS for tau in (1,1.5)]
    if ARGS.ladders_only:
        pd.DataFrame(results).to_csv(OUTPUT/"scenario_comparison.csv",index=False)
        return
    results += [model.scenario(tau,.04,1.5,2056,local) for tau in (1,1.5)]
    pd.DataFrame(results).to_csv(OUTPUT/"scenario_comparison.csv",index=False)
    step_back = []
    for year in (2071,2066,2061):
        step_back.extend(model.scenario(tau,.04,1.5,year,local) for tau in (1,1.5))
    step_back += [r for r in results if r["floor_ls"]]
    step_back.extend(model.scenario(tau,.04,1.5,2051,local) for tau in (1,1.5))
    pd.DataFrame(step_back).to_csv(OUTPUT/"design_year_check.csv",index=False)


if __name__ == "__main__":
    main()
