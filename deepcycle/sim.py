"""Background simulation and economy rules.

``update`` runs every frame in every scene, so freighters keep flying, gates keep
humming and drones keep digging while you are underground or browsing the terminal.
"""

import math

from . import config as C
from .data import upgrades as U
from .data.ores import INGOT_MULT, ORE_BY_KEY, ORE_INDEX, ORES
from .data.lore import LOG_BY_ID, LOGS, THREADS
from .data.galaxies import EARTH_ROUTE_MULT, EARTH_XENO_PRICE, GALAXY_BY_KEY, planets_in, previous_galaxy
from .data.planets import PLANETS, PLANET_BY_KEY, mass_driver_allowed, universe_of
from .state import _new_ship, new_game

FACTIONS = {
    "consortium": ("Earth Megacity Consortium", C.GOLD),
    "helion": ("Helion Freight Union", C.AMBER),
    "ferrosynd": ("Ferro-Synd Black Market", C.RED),
    "signal": ("SIGNAL-79 // unidentified AI", C.CYAN),
    "academy": ("Deep-Core Survey Academy", C.GREEN),
    "lumen": ("Lumen Collective // Andromeda", (230, 180, 255)),
    "verdant": ("Cygnus Verdant Guild", (120, 230, 140)),
    "anomaly": ("Magellan Anomaly Institute", (140, 190, 255)),
    "concord": ("Vaskari Concord // Aurelion", (90, 230, 190)),
    "xenobureau": ("Earth Xeno-Materials Bureau", (255, 200, 120)),
}

DELIVERY_QTY = {1: (14, 34), 2: (10, 22), 3: (6, 13), 4: (4, 9), 5: (1, 3), 6: (3, 6), 7: (2, 5), 8: (2, 4),
                9: (1, 3), 10: (1, 2)}
HARVEST_QTY = {1: (8, 16), 2: (6, 12), 3: (4, 8), 4: (3, 6), 5: (1, 2), 6: (2, 4), 7: (2, 3), 8: (1, 3),
               9: (1, 2), 10: (1, 2)}
BOARD_SIZE = 5
BOARD_REFRESH = 120.0


# ======================================================================================
# main tick
# ======================================================================================
def update(state, dt):
    state.sim_time += dt
    state.play_time += dt
    st = state.stats()
    _tick_fleet(state, st, dt)
    _tick_drivers(state, st, dt)
    _tick_gates(state, st, dt)
    _tick_drones(state, st, dt)
    _tick_outposts(state, st, dt)
    _tick_refinery(state, st, dt)
    _tick_market(state, dt)
    _tick_contracts(state, st, dt)


# ======================================================================================
# helpers
# ======================================================================================
def base_key(k):
    """Depots hold raw ore under the ore key and outpost-refined ingots under 'key:i'."""
    return k[:-2] if k.endswith(":i") else k


def is_ingot_key(k):
    return k.endswith(":i")


def unit_value(k):
    return ORE_BY_KEY[base_key(k)].value * (INGOT_MULT if is_ingot_key(k) else 1.0)


def depot_weight(depot: dict) -> float:
    return sum(ORE_BY_KEY[base_key(k)].weight * n for k, n in depot.items())


def depot_units(depot: dict) -> int:
    return int(sum(depot.values()))


def depot_value(depot: dict) -> float:
    return sum(unit_value(k) * n for k, n in depot.items())


def _take(store, key, n):
    have = store.get(key, 0)
    n = min(have, n)
    if n <= 0:
        return 0
    if have - n <= 0:
        store.pop(key, None)
    else:
        store[key] = have - n
    return n


def _add(store, key, n):
    if n <= 0:
        return
    store[key] = store.get(key, 0) + n


def is_fold(planet_key):
    return universe_of(planet_key) == "fold"


def freight_dest(state, planet_key):
    """Where freighters from this world deliver: Earth, or the Concord Exchange on Aurelion."""
    if not is_fold(planet_key):
        return "earth"
    return "earth" if state.planets[planet_key].get("route") == "earth" else "concord"


def route_mult(state, planet_key, dest=None):
    """Fold -> Earth freight takes 3.75x as long (and burns 3.75x the fuel) as Fold -> Concord."""
    dest = dest or freight_dest(state, planet_key)
    return EARTH_ROUTE_MULT if is_fold(planet_key) and dest == "earth" else 1.0


def deliver_home(state, k, n, dest="earth"):
    if dest == "concord":
        store = state.concord["ingots"] if is_ingot_key(k) else state.concord["vault"]
    else:
        store = state.ingots if is_ingot_key(k) else state.vault
    _add(store, base_key(k), n)


def _best_unit(depot):
    """Highest value-density unit in a depot (graviton's negative mass counts as light)."""
    best, best_score = None, -1
    for k, n in depot.items():
        if n <= 0:
            continue
        o = ORE_BY_KEY[base_key(k)]
        score = unit_value(k) / max(0.5, o.weight)
        if score > best_score:
            best, best_score = k, score
    return best


# ======================================================================================
# fleet (Logistics Phase 1)
# ======================================================================================
def fuel_cost(state, planet_key) -> int:
    p = PLANET_BY_KEY[planet_key]
    st = state.stats()
    return int(round(p.travel * 2.0 * st.ship_fuel * max(0.2, 1 + st[f"fuel@{planet_key}"])
                     * route_mult(state, planet_key)))


def route_speed(state, planet_key):
    st = state.stats()
    fold = st["fold_speed"] if is_fold(planet_key) else 0.0
    return st.ship_speed * (1 + st[f"speed@{planet_key}"] + fold)


def ship_capacity(state) -> float:
    st = state.stats()
    return st.ship_cap * (1.5 if st.has("ks:massslip") else 1.0)


def advance_cap(state) -> float:
    """Most Earth Command will front in fuel advances: always enough for a couple of runs on the
    costliest licensed route."""
    costs = [fuel_cost(state, p.key) for p in state.unlocked_planets()]
    return max(2000.0, 2.5 * max(costs, default=0))


def advance_block(state, planet_key):
    """Why Earth Command won't front the fuel for this run (None if it will)."""
    short = fuel_cost(state, planet_key) - state.credits
    if short <= 0:
        return "you can afford the fuel"
    if depot_units(state.planets[planet_key]["depot"]) <= 0:
        return "the depot is empty"
    if state.debt + short * (1 + U.FUEL_ADVANCE_FEE) > advance_cap(state):
        return "credit line exhausted - sell depot cargo on-site first"
    return None


def dispatch(state, ship_index, planet_key, advance=False):
    """Launch a freighter. With ``advance``, Earth Command fronts any fuel you can't afford."""
    ships = state.fleet["ships"]
    if not (0 <= ship_index < len(ships)):
        return False, "No such freighter"
    ship = ships[ship_index]
    if ship["state"] != "idle":
        return False, "Freighter is busy"
    if not state.planets[planet_key]["unlocked"]:
        return False, "Route not licensed"
    if is_fold(planet_key) and state.fleet["engine"] < U.FOLD_DRIVE:
        return False, "Second Sky freight needs Fold Drives (Workshop)"
    cost = fuel_cost(state, planet_key)
    note = ""
    if state.credits < cost:
        if not advance:
            return False, f"Need {cost} cr for fuel"
        block = advance_block(state, planet_key)
        if block:
            return False, "No fuel advance: " + block
        short = cost - max(0.0, state.credits)
        state.debt += short * (1 + U.FUEL_ADVANCE_FEE)
        state.totals["fuel_advances"] += 1
        state.credits = cost            # Command covers the gap; the line below spends it
        note = f", {int(short)} cr fronted by Earth Command"
    state.credits -= cost
    dest = freight_dest(state, planet_key)
    t = PLANET_BY_KEY[planet_key].travel / route_speed(state, planet_key) * route_mult(state, planet_key, dest)
    ship.update(state="outbound", planet=planet_key, t=t, total=t, cargo={}, dest=dest)
    where = " (Earth run)" if is_fold(planet_key) and dest == "earth" else ""
    return True, f"{ship['name']} launched for {PLANET_BY_KEY[planet_key].name}{where} (-{cost} cr fuel{note})"


def first_idle_ship(state):
    for i, ship in enumerate(state.fleet["ships"]):
        if ship["state"] == "idle":
            return i
    return None


def _load_cargo(depot, cap):
    cargo = {}
    weight = 0.0
    keys = sorted(depot.keys(), key=lambda k: (ORE_BY_KEY[base_key(k)].weight > 0,
                                               -unit_value(k) / max(0.5, ORE_BY_KEY[base_key(k)].weight)))
    for key in keys:
        n = depot.get(key, 0)
        w = ORE_BY_KEY[base_key(key)].weight
        if w <= 0:
            take = n
        else:
            take = min(n, int(max(0.0, cap - weight) // w))
        if take > 0:
            _take(depot, key, take)
            cargo[key] = take
            weight += take * w
    return cargo, weight


def _tick_fleet(state, st, dt):
    ships = state.fleet["ships"]
    for ship in ships:
        if ship["state"] == "outbound":
            ship["t"] -= dt
            if ship["t"] <= 0:
                p = PLANET_BY_KEY[ship["planet"]]
                depot = state.planets[p.key]["depot"]
                cap = ship_capacity(state)
                cargo, weight = _load_cargo(depot, cap)
                ship["cargo"] = cargo
                base = p.travel / route_speed(state, p.key) * route_mult(state, p.key, ship.get("dest", "earth"))
                load = weight / max(1.0, st.ship_cap)
                if st.has("ks:massslip") and load > 1.0:
                    t = base / 1.5
                else:
                    t = base * (1 + 0.35 * max(0.0, min(1.0, load)))
                if st.has("ks:dropship"):
                    t *= 0.65
                ship.update(state="return", t=t, total=t)
        elif ship["state"] == "return":
            ship["t"] -= dt
            if ship["t"] <= 0:
                _ship_arrive(state, st, ship)
    if state.fleet.get("autopilot"):
        for i, ship in enumerate(ships):
            if ship["state"] != "idle":
                continue
            target = _autopilot_target(state)
            if target is None:
                break
            ok, _ = dispatch(state, i, target)
            if not ok:
                break


def _autopilot_target(state):
    cap = ship_capacity(state)
    best, best_score = None, 0.0
    inbound = {}
    for ship in state.fleet["ships"]:
        if ship["state"] == "outbound":
            inbound[ship["planet"]] = inbound.get(ship["planet"], 0) + 1
    for p in PLANETS:
        pd = state.planets[p.key]
        if not pd["unlocked"] or not pd.get("auto", True) or not pd["depot"]:
            continue
        if is_fold(p.key) and state.fleet["engine"] < U.FOLD_DRIVE:
            continue
        if pd.get("gate") and pd["gate"].get("level", 0) > 0:
            continue  # the gate handles it
        w = depot_weight(pd["depot"]) - inbound.get(p.key, 0) * cap
        if w < min(cap * 0.25, 40.0):
            continue
        if state.credits < fuel_cost(state, p.key):
            continue
        score = depot_value(pd["depot"]) / (1 + inbound.get(p.key, 0))
        if score > best_score:
            best, best_score = p.key, score
    return best


def _ship_arrive(state, st, ship):
    p = PLANET_BY_KEY[ship["planet"]]
    cargo = ship["cargo"]
    units = int(sum(cargo.values()))
    lost = 0
    notes = []
    loss = 0.0 if st.has("ks:dropship") else st.reentry
    if not state.fleet.get("turrets") and p.tier >= 2 and state.rng.random() < 0.12:
        loss += 0.2
        notes.append("debris strike")
    if loss > 0:
        for key in list(cargo):
            n = cargo[key]
            gone = min(n, int(n * loss + state.rng.random()))
            cargo[key] = n - gone
            lost += gone
        if lost and "debris strike" not in notes:
            notes.append("re-entry burn")
    dest = ship.get("dest", "earth")
    for key, n in cargo.items():
        deliver_home(state, key, n, dest)
    state.totals["shipped"] += units - lost
    ship.update(state="idle", planet=None, t=0.0, total=0.0, cargo={}, dest="earth")
    if units:
        extra = f"  [-{lost} {', '.join(notes)}]" if lost else ""
        hub = " at the Concord Exchange" if dest == "concord" else ""
        state.notify(f"{ship['name']} landed{hub}: {units - lost} units from {p.name}{extra}",
                     C.AMBER if lost else C.CRT, "unload")
    else:
        state.notify(f"{ship['name']} returned empty from {p.name}", C.GREY)


def ship_price(state):
    return int(U.ship_cost(len(state.fleet["ships"])) * max(0.2, 1 + state.stats()["ship_cost"]))


def buy_ship(state):
    n = len(state.fleet["ships"])
    if n >= U.MAX_SHIPS:
        return False, "Hangar full"
    cost = (ship_price(state), {})
    if not state.pay(cost):
        return False, "Insufficient credits"
    state.fleet["ships"].append(_new_ship(n))
    return True, f"Purchased freighter {state.fleet['ships'][-1]['name']}"


# ======================================================================================
# mass drivers (Phase 2) & Aether gates (Phase 3)
# ======================================================================================
def structure_count(pd, kind):
    return sum(1 for s in pd.get("structures", []) if s.get("kind") == kind)


def structure_cost(state, kind):
    credits, mats = U.STRUCTURES[kind]["cost"]
    return int(credits * max(0.2, 1 - state.stats()["build_discount"])), mats


def placement_block(state, planet_key, kind):
    """Non-terrain reasons a structure can't be placed (None if it can)."""
    spec = U.STRUCTURES[kind]
    pd = state.planets[planet_key]
    if spec["license"] and not state.has(spec["license"]):
        return "licence required (Constellation)"
    if kind == "driver" and not mass_driver_allowed(planet_key):
        return "gravity too strong for a kinetic rail"
    if structure_count(pd, kind) >= spec["max"]:
        return f"limit {spec['max']} per world"
    if not state.can_afford(structure_cost(state, kind)):
        return "insufficient credits / ingots"
    return None


def place_structure(state, planet_key, kind, x):
    """Pay for and register a structure. The caller lays the terrain foundation."""
    block = placement_block(state, planet_key, kind)
    if block:
        return False, block
    state.pay(structure_cost(state, kind))
    pd = state.planets[planet_key]
    pd.setdefault("structures", []).append({"kind": kind, "x": x})
    if kind == "gate":
        pd["gate"] = {"level": 1, "stability": 100.0, "offline": 0.0, "budget": 0.0, "band": 0}
    state.totals["structures"] += 1
    return True, f"{U.STRUCTURES[kind]['name']} online at {PLANET_BY_KEY[planet_key].name}"


def demolish_structure(state, planet_key, structure):
    pd = state.planets[planet_key]
    structs = pd.get("structures", [])
    if structure not in structs:
        return False, "Nothing to demolish"
    structs.remove(structure)
    kind = structure["kind"]
    refund = int(structure_cost(state, kind)[0] * 0.5)
    state.add_credits(refund, earned=False)
    if kind == "gate":
        pd["gate"] = None
    return True, f"{U.STRUCTURES[kind]['name']} demolished (+{refund:,} cr salvage)"


def driver_miss_chance(state):
    st = state.stats()
    if st.has("u:driver_volley"):
        return 0.0
    return max(0.0, 0.12 * (1 - st["driver_accuracy"]))


def gate_equilibrium(state, level, planet_key=None):
    st = state.stats()
    eq = 100 - U.GATE_STRAIN[level] * max(0.1, 1 - st["gate_stability"])
    if planet_key is not None:
        eq += U.BATTERY_GATE_BONUS * min(2, structure_count(state.planets[planet_key], "battery"))
        eq += st[f"gate@{planet_key}"]
    return min(100.0, eq)


def gate_decay(state, stability):
    if stability >= 60:
        return 0.0
    st = state.stats()
    return (0.10 + 0.40 * (60 - stability) / 60) * max(0.0, 1 + st["gate_entropy"])


def _tick_drivers(state, st, dt):
    miss = driver_miss_chance(state)
    for key, pd in state.planets.items():
        n = structure_count(pd, "driver")
        if n == 0:
            continue
        if pd.get("gate") and pd["gate"].get("level", 0) > 0 and pd["gate"].get("offline", 0) <= 0:
            continue
        depot = pd["depot"]
        rate = U.DRIVER_RATE * n * (1 + st["driver_rate"])
        pd["driver_budget"] = min(12.0 * n, pd.get("driver_budget", 0.0) + rate * dt)
        while depot:
            k = _best_unit(depot)
            if k is None:
                break
            w = max(0.5, ORE_BY_KEY[base_key(k)].weight)
            if pd["driver_budget"] < w:
                break
            pd["driver_budget"] -= w
            _take(depot, k, 1)
            pd["driver_fired"] = pd.get("driver_fired", 0) + 1
            if state.rng.random() < miss:
                state.totals["driver_misses"] += 1
            else:
                deliver_home(state, k, 1, "concord" if is_fold(key) else "earth")
                state.totals["shipped"] += 1


def _tick_gates(state, st, dt):
    for key, pd in state.planets.items():
        gate = pd.get("gate")
        if not gate:
            continue
        lvl = int(gate.get("level", 0))
        eq = gate_equilibrium(state, lvl, key)
        if gate.get("offline", 0) > 0:
            gate["offline"] -= dt
            gate["stability"] += (100 - gate["stability"]) * min(1.0, 0.2 * dt)
            continue
        gate["stability"] += (eq - gate["stability"]) * min(1.0, 0.12 * dt)
        _gate_band(state, key, gate)
        if lvl <= 0:
            continue
        depot = pd["depot"]
        rate = U.GATE_LEVELS[lvl] * (1 + st["gate_throughput"])
        gate["budget"] = min(rate * 2 + 2, gate.get("budget", 0.0) + rate * dt)
        decay = gate_decay(state, gate["stability"])
        while depot:
            k = _best_unit(depot)
            w = max(0.5, ORE_BY_KEY[base_key(k)].weight)
            if gate["budget"] < w:
                break
            gate["budget"] -= w
            _take(depot, k, 1)
            gate["moved"] = gate.get("moved", 0) + 1
            if state.rng.random() < decay:
                state.totals["quantum_decay"] += 1
                continue
            dest = "concord" if is_fold(key) else "earth"
            if is_ingot_key(k):
                deliver_home(state, k, 1, dest)
            else:
                refined = ORE_BY_KEY[k].ingot and (
                    st.has("ks:fusiontransit") or (st.has("alchemical_teleport") and state.rng.random() < 0.15))
                deliver_home(state, k + (":i" if refined else ""), 1, dest)
            state.totals["shipped"] += 1
        if gate["stability"] < 15 and state.rng.random() < 0.06 * dt:
            gate["offline"] = 30.0
            if not st.has("u:gate_shepherd"):
                for k in list(depot):
                    _take(depot, k, int(depot[k] * 0.3))
                assigned = state.drones["assigned"]
                if assigned.get(key, 0) > 0:
                    assigned[key] -= 1
                    state.drones["owned"] = max(0, state.drones["owned"] - 1)
            state.notify(f"RESONANCE SHOCKWAVE at {PLANET_BY_KEY[key].name} gate! Infrastructure damaged.",
                         C.RED, "explode")


GATE_BANDS = {0: ("stable", "gate_stable", C.VIOLET), 1: ("quantum decay", "gate_warn", C.AMBER),
              2: ("CRITICAL - shockwave risk", "gate_crit", C.RED)}


def _gate_band(state, planet_key, gate):
    s = gate["stability"]
    band = 0 if s >= 60 else (1 if s >= 15 else 2)
    old = gate.get("band", 0)
    if band != old:
        gate["band"] = band
        label, sound, color = GATE_BANDS[band]
        state.notify(f"{PLANET_BY_KEY[planet_key].name} gate stability {s:.0f}%: {label}", color, sound)


def set_gate_level(state, planet_key, level):
    gate = state.planets[planet_key].get("gate")
    if gate:
        gate["level"] = max(0, min(len(U.GATE_LEVELS) - 1, level))


# ======================================================================================
# drones
# ======================================================================================
def drone_rate(state, planet_key):
    st = state.stats()
    rate = 0.05 * (1 + st["drone_yield"] + st["drone_speed"] + st[f"drone@{planet_key}"])
    if st.has("ks:hivemind"):
        rate *= 1 + st["drill_speed"] + st["rare_yield"]
    if st.has("auto_smelt_drones"):
        rate *= 1.2
    if PLANET_BY_KEY[planet_key].tier >= 3 and not st.has("hardened_swarm"):
        rate *= 0.7
    return rate


def _tick_drones(state, st, dt):
    budgets = state.drones.setdefault("budget", {})
    for key, n in state.drones["assigned"].items():
        if n <= 0 or key not in PLANET_BY_KEY or key == state.field_planet:
            continue  # drones on the world you're standing on fly for real in the mining scene
        budgets[key] = budgets.get(key, 0.0) + n * drone_rate(state, key) * dt
        p = PLANET_BY_KEY[key]
        while budgets[key] >= 1.0:
            budgets[key] -= 1.0
            total = sum(entry[3] / (ORE_BY_KEY[entry[0]].tier ** 0.6) for entry in p.ores)
            r = state.rng.random() * total
            pick = p.ores[0][0]
            for entry in p.ores:
                r -= entry[3] / (ORE_BY_KEY[entry[0]].tier ** 0.6)
                if r <= 0:
                    pick = entry[0]
                    break
            _add(state.planets[key]["depot"], pick, 1)
            state.totals["drone_units"] += 1


def max_drones(state):
    return state.stats().drone_cap


def drone_price(state):
    return int(U.drone_cost(state.drones["owned"]) * max(0.2, 1 + state.stats()["drone_cost"]))


def buy_drone(state):
    if not state.has("lic:drones"):
        return False, "Requires Drone Bay License (Constellation)"
    if state.drones["owned"] >= max_drones(state):
        return False, "Drone cap reached - unlock Swarm nodes"
    cost = (drone_price(state), {"silicon": 2})
    if not state.pay(cost):
        return False, "Insufficient credits / Silicon Wafers"
    state.drones["owned"] += 1
    return True, "Mining drone commissioned"


def assign_drone(state, planet_key, delta):
    assigned = state.drones["assigned"]
    used = sum(assigned.values())
    cur = assigned.get(planet_key, 0)
    if delta > 0:
        if used >= state.drones["owned"]:
            return False
        if not state.planets[planet_key]["visited"]:
            return False
        assigned[planet_key] = cur + 1
    elif cur > 0:
        assigned[planet_key] = cur - 1
    return True


# ======================================================================================
# surface outposts
# ======================================================================================
def _tick_outposts(state, st, dt):
    """Outpost refineries smelt depot ore on-site; battery stations speed them up."""
    for key, pd in state.planets.items():
        n = structure_count(pd, "refinery")
        if n == 0:
            continue
        depot = pd["depot"]
        raw = [k for k in depot if not is_ingot_key(k) and ORE_BY_KEY[k].ingot]
        if not raw:
            pd["refine_budget"] = 0.0
            continue
        powered = structure_count(pd, "battery") > 0
        pd["refine_budget"] = pd.get("refine_budget", 0.0) + dt * n * (1.5 if powered else 1.0) * (
            1 + st["outpost_refine"])
        while raw:
            k = max(raw, key=lambda r: ORE_BY_KEY[r].value)
            need = refine_time(state, k) * U.OUTPOST_REFINE_SLOWDOWN
            if pd["refine_budget"] < need:
                break
            pd["refine_budget"] -= need
            _take(depot, k, 1)
            bonus = 1 if state.rng.random() < st["refine_yield"] else 0
            _add(depot, k + ":i", 1 + bonus)
            state.totals["outpost_refined"] += 1
            if depot.get(k, 0) <= 0:
                raw.remove(k)


# ======================================================================================
# refinery
# ======================================================================================
def refine_time(state, key):
    st = state.stats()
    return 0.8 * (0.6 + 0.4 * ORE_BY_KEY[key].tier) / (1 + st["refine_speed"] + st[f"refine@{key}"])


def queue_refine(state, key, n):
    o = ORE_BY_KEY.get(key)
    if not o or not o.ingot:
        return 0
    n = min(int(n), state.vault.get(key, 0))
    if n <= 0:
        return 0
    st = state.stats()
    if st.has("ks:coldsmelt") and key != "cryo":
        need = max(1, n // 10)
        if state.vault.get("cryo", 0) >= need:
            _take(state.vault, "cryo", need)
            _take(state.vault, key, n)
            _add(state.ingots, key, n * 2)
            state.totals["refined"] += n
            state.notify(f"Cold-Smelted {n} {o.name} -> {n * 2} {o.ingot}", C.TEAL, "coin")
            return n
    _take(state.vault, key, n)
    if n >= 50 and st.has("u:bulk_discount"):
        bonus = n // 10
        _add(state.ingots, key, bonus)
        state.notify(f"Bulk smelting contract: +{bonus} {o.ingot}", C.TEAL)
    for entry in state.refinery["queue"]:
        if entry["ore"] == key:
            entry["n"] += n
            break
    else:
        state.refinery["queue"].append({"ore": key, "n": n, "p": 0.0})
    return n


def _tick_refinery(state, st, dt):
    queue = state.refinery["queue"]
    lines = st.refine_lines
    for entry in queue[:lines]:
        entry["p"] += dt / refine_time(state, entry["ore"])
        while entry["p"] >= 1.0 and entry["n"] > 0:
            entry["p"] -= 1.0
            entry["n"] -= 1
            bonus = 1 if state.rng.random() < st["refine_yield"] else 0
            _add(state.ingots, entry["ore"], 1 + bonus)
            state.totals["refined"] += 1
    done = [e for e in queue if e["n"] <= 0]
    if done:
        state.refinery["queue"] = [e for e in queue if e["n"] > 0]
        for e in done:
            state.notify(f"Refinery: {ORE_BY_KEY[e['ore']].ingot} batch complete", C.TEAL)


def cancel_refine(state, index):
    queue = state.refinery["queue"]
    if 0 <= index < len(queue):
        e = queue.pop(index)
        _add(state.vault, e["ore"], e["n"])


# ======================================================================================
# market
# ======================================================================================
def price(state, key, refined=False):
    o = ORE_BY_KEY[key]
    st = state.stats()
    base = o.value * (1 + 0.1 * (state.cycle - 1))
    if refined:
        base *= INGOT_MULT * (1 + st["ingot_value"])
    phase = ORE_INDEX[key] * 1.7 + (0.9 if refined else 0.0)
    fluct = 1 + 0.12 * math.sin(state.sim_time / 70.0 + phase)
    sat = state.market["sat"].get(key + (":i" if refined else ""), 1.0)
    base *= 1 + st[f"value@{key}"] + (st[f"ingot@{key}"] if refined else 0.0)
    if o.universe == "fold":
        base *= EARTH_XENO_PRICE * (1 + st["xeno_price"])
    return base * (1 + st["market_price"]) * fluct * sat


def concord_price(state, key, refined=False):
    """What the Vaskari pay on Aurelion: the local, everyday price (a third of Earth's)."""
    o = ORE_BY_KEY[key]
    st = state.stats()
    base = o.value * (1 + 0.1 * (state.cycle - 1))
    if refined:
        base *= INGOT_MULT * (1 + st["ingot_value"])
    fluct = 1 + 0.08 * math.sin(state.sim_time / 55.0 + ORE_INDEX[key] * 2.3 + (0.7 if refined else 0.0))
    sat = state.market.setdefault("concord_sat", {}).get(key + (":i" if refined else ""), 1.0)
    return base * (1 + st["concord_price"]) * fluct * sat


def sell_concord(state, key, n, refined=False):
    store = state.concord["ingots" if refined else "vault"]
    n = min(int(n), store.get(key, 0))
    if n <= 0:
        return 0
    total = 0.0
    skey = key + (":i" if refined else "")
    sat = state.market.setdefault("concord_sat", {})
    for _ in range(n):
        total += concord_price(state, key, refined)
        sat[skey] = max(0.5, sat.get(skey, 1.0) - 0.003)
    _take(store, key, n)
    state.add_credits(total)
    state.totals["concord_sold"] += n
    return total


def sell(state, key, n, refined=False):
    store = state.ingots if refined else state.vault
    n = min(int(n), store.get(key, 0))
    if n <= 0:
        return 0
    total = 0.0
    skey = key + (":i" if refined else "")
    sat = state.market["sat"]
    for _ in range(n):
        total += price(state, key, refined)
        sat[skey] = max(0.45, sat.get(skey, 1.0) - 0.004)
    _take(store, key, n)
    state.add_credits(total)
    state.totals["sold_units"] += n
    return total


# ======================================================================================
# stranded-contractor safety net
# ======================================================================================
def on_site_value(state, planet_key) -> float:
    """What the local salvage broker pays for everything in a depot: a fraction of the home market
    (Earth's price in the Prime universe, the Concord's in the Second Sky). No freighter needed."""
    quote = concord_price if is_fold(planet_key) else price
    total = 0.0
    for k, n in state.planets[planet_key]["depot"].items():
        if n > 0:
            total += quote(state, base_key(k), is_ingot_key(k)) * n
    return total * U.ON_SITE_SALE_RATE


def sell_on_site(state, planet_key):
    depot = state.planets[planet_key]["depot"]
    units = depot_units(depot)
    if units <= 0:
        return False, "The depot is empty"
    got = on_site_value(state, planet_key)
    depot.clear()
    state.add_credits(got)
    state.totals["sold_on_site"] += units
    return True, (f"Salvage broker bought {units} units on {PLANET_BY_KEY[planet_key].name} "
                  f"for {int(got):,} cr ({U.ON_SITE_SALE_RATE:.0%} of market)")


def short_on_fuel(state) -> bool:
    """True when cargo is waiting in a depot but no loaded route's fuel is affordable."""
    costs = [fuel_cost(state, p.key) for p in state.unlocked_planets()
             if depot_units(state.planets[p.key]["depot"]) > 0]
    return bool(costs) and state.credits < min(costs)


def _tick_market(state, dt):
    rate = 0.006 * dt * (2.0 if state.stats().has("u:market_whisper") else 1.0)
    for sat in (state.market["sat"], state.market.setdefault("concord_sat", {})):
        for k in list(sat):
            sat[k] = min(1.0, sat[k] + rate)
            if sat[k] >= 1.0:
                del sat[k]


# ======================================================================================
# keystone vault actions
# ======================================================================================
def alchemy(state):
    if not state.has("ks:alchemy"):
        return False, "Requires Subatomic Alchemy keystone"
    if state.vault.get("iron", 0) < 150 or state.vault.get("silicon", 0) < 150:
        return False, "Need 150 raw Ferrite + 150 raw Silicon"
    _take(state.vault, "iron", 150)
    _take(state.vault, "silicon", 150)
    _add(state.vault, "chrono", 1)
    return True, "Subatomic Alchemy: 1 Chrono-Ferrite synthesised"


def singularity_furnace(state):
    if not state.has("ks:singularity"):
        return False, "Requires Singularity Furnace keystone"
    low = [k for k, n in state.vault.items() if ORE_BY_KEY[k].tier <= 2 and k != "datacore"]
    total = sum(state.vault[k] for k in low)
    if total < 100:
        return False, "Need 100 raw Tier 1-2 materials"
    need = 100
    for k in sorted(low, key=lambda k: ORE_BY_KEY[k].value):
        need -= _take(state.vault, k, need)
        if need <= 0:
            break
    choices = ["biomerc", "chrono", "cryo", "darkmatter", "neutronium"]
    weights = [30, 25, 25, 15, 5]
    r = state.rng.random() * sum(weights)
    pick = choices[-1]
    for c, w in zip(choices, weights):
        r -= w
        if r <= 0:
            pick = c
            break
    _add(state.ingots, pick, 1)
    return True, f"Singularity Furnace forged 1 {ORE_BY_KEY[pick].ingot}"


# ======================================================================================
# contracts
# ======================================================================================
def _available_ores(state):
    out = {}
    for p in state.unlocked_planets():
        for entry in p.ores:
            k = entry[0]
            out[k] = min(out.get(k, 99), p.tier)
    return out


def _weighted(rng, items):
    total = sum(w for _, w in items)
    r = rng.random() * total
    for item, w in items:
        r -= w
        if r <= 0:
            return item
    return items[-1][0]


FIELD_KINDS = ("harvest", "salvage", "calibrate")       # paid on completion in the field, no freighter
_FIELD_GEAR = {"hard": "gear:percussion", "crown_hard": "gear:lattice_bit", "temporal": "gear:phase_anchor",
               "sentient": "gear:containment", "corrosive": "gear:acid_bit"}
_FIELD_RISKY = {"thermal", "volatile", "dense", "solar"}   # heat spikes, detonations, crushing weight


def field_ready(state, ore_key) -> bool:
    """Can the rig, as currently equipped, comfortably harvest this ore for a contract?"""
    mech = ORE_BY_KEY[ore_key].mechanic
    if mech in _FIELD_RISKY:
        return False
    need = _FIELD_GEAR.get(mech)
    return need is None or state.stats().has(need)


def doable_field_job(state, c) -> bool:
    if c.get("black") or c["kind"] not in FIELD_KINDS:
        return False
    return c["kind"] != "harvest" or field_ready(state, c["ore"])


def _field_kind(state):
    options = [("harvest", 18), ("calibrate", 11)]
    if any(p.ruins >= 0.15 for p in state.unlocked_planets()):
        options.append(("salvage", 11))
    return _weighted(state.rng, options)


def gen_contract(state, kind=None, black=False, easy=False):
    """Generate an offer. ``easy`` harvest jobs only ask for ores the rig can mine with its current gear."""
    rng = state.rng
    ores_avail = _available_ores(state)
    planets = state.unlocked_planets()
    scale = 1 + 0.15 * (state.cycle - 1)
    cid = state.contracts["next_id"]
    state.contracts["next_id"] += 1
    fold_ores = [k for k in ores_avail if ORE_BY_KEY[k].universe == "fold"]
    if kind is None:
        options = [("delivery", 40), ("refined", 20), ("harvest", 18), ("calibrate", 11), ("salvage", 11)]
        if not any(p.ruins >= 0.15 for p in planets):
            options = [o for o in options if o[0] != "salvage"]
        if fold_ores:
            options.append(("concord", 24))
        kind = _weighted(rng, options)
    if kind == "concord" and not fold_ores:
        kind = "delivery"
    easy_pool = []
    if kind == "harvest" and easy:
        easy_pool = [(p, e) for p in planets for e in p.ores if field_ready(state, e[0])]
        if not easy_pool:
            kind = "calibrate"
    c = {"id": cid, "kind": kind, "progress": 0, "tier": 1, "planet": None, "ore": None, "qty": 1,
         "condition": None, "reward_cr": 0, "reward_insight": 1, "relic": False, "expires": None,
         "deadline": None, "black": black, "breached": False}
    if kind in ("delivery", "refined"):
        ore_key = _weighted(rng, [(k, 1 + ORE_BY_KEY[k].tier * 1.5) for k in ores_avail])
        o = ORE_BY_KEY[ore_key]
        lo, hi = DELIVERY_QTY[o.tier]
        qty = int(rng.uniform(lo, hi + 1) * scale)
        if kind == "refined":
            qty = max(1, int(qty * 0.6))
            reward = qty * o.value * INGOT_MULT * rng.uniform(1.4, 1.9) + 160 * o.tier
            c["reward_insight"] = 2 + o.tier // 2
            c["faction"] = "consortium" if rng.random() < 0.6 else "helion"
        else:
            reward = qty * o.value * rng.uniform(1.7, 2.3) + 120 * o.tier
            c["reward_insight"] = 1 + (o.tier + 1) // 2
            c["faction"] = "helion" if rng.random() < 0.5 else "consortium"
        if o.universe == "fold":
            reward *= EARTH_XENO_PRICE          # Earth pays a scarcity premium for Second Sky goods
            c["faction"] = "xenobureau"
        c.update(ore=ore_key, qty=qty, tier=o.tier, reward_cr=int(reward))
        if black:
            c["qty"] = max(1, int(qty * 1.5))
            c["reward_cr"] = int(reward * 2.2)
            c["reward_insight"] += 3
            c["relic"] = True
            c["faction"] = "ferrosynd"
            c["deadline"] = rng.uniform(420, 600) * (1.5 if state.stats().has("u:black_ledger") else 1.0)
    elif kind == "harvest":
        if easy_pool:
            p, entry = _weighted(rng, [(pe, pe[1][3]) for pe in easy_pool])
            ore_key = entry[0]
        else:
            p = rng.choice(planets)
            ore_key = _weighted(rng, [(e[0], e[3]) for e in p.ores])
        o = ORE_BY_KEY[ore_key]
        lo, hi = HARVEST_QTY[o.tier]
        qty = int(rng.uniform(lo, hi + 1) * scale)
        cond = rng.choice(["heat80", "hull50"])
        c.update(ore=ore_key, qty=qty, tier=max(o.tier, p.tier), planet=p.key, condition=cond,
                 reward_cr=int((qty * o.value * 1.5 + 220 * p.tier) * fold_k(p)), reward_insight=2 + p.tier,
                 faction=galaxy_faction(p, "academy" if rng.random() < 0.5 else "consortium"))
    elif kind == "concord":
        ore_key = _weighted(rng, [(k, 1 + ORE_BY_KEY[k].tier) for k in fold_ores])
        o = ORE_BY_KEY[ore_key]
        lo, hi = DELIVERY_QTY[o.tier]
        qty = max(1, int(rng.uniform(lo, hi + 1) * scale * 1.5))
        c.update(ore=ore_key, qty=qty, tier=o.tier, faction="concord",
                 reward_cr=int(qty * o.value * rng.uniform(1.6, 2.1) + 400 * o.tier),
                 reward_insight=3 + o.tier // 3)
    elif kind == "calibrate":
        p = rng.choice(planets)
        c.update(planet=p.key, tier=p.tier, qty=1, reward_cr=int((260 * p.tier + 150) * fold_k(p) ** 2),
                 reward_insight=3 + p.tier, faction=galaxy_faction(p, "signal"), relay_no=rng.randint(2, 97),
                 depth_frac=round(rng.uniform(0.18, 0.7), 3), x_frac=round(rng.uniform(0.15, 0.85), 3))
    elif kind == "salvage":
        cands = [p for p in planets if p.ruins >= 0.15] or planets
        p = rng.choice(cands)
        qty = rng.randint(2, 4)
        c.update(planet=p.key, ore="datacore", tier=p.tier, qty=qty,
                 reward_cr=int(150 * qty * p.tier * fold_k(p) ** 2), reward_insight=2 + qty,
                 faction=galaxy_faction(p, "academy"))
    c["expires"] = rng.uniform(260, 420) if not black else rng.uniform(200, 300)
    return c


def fold_k(planet):
    """Second Sky field contracts pay double - the work is far harder."""
    return 2.0 if GALAXY_BY_KEY[planet.galaxy]["universe"] == "fold" else 1.0


def galaxy_faction(planet, default):
    return default if planet.galaxy == "sol" else GALAXY_BY_KEY[planet.galaxy]["faction"]


def contract_title(c) -> str:
    kind = c["kind"]
    if kind == "concord":
        return f"Deliver {c['qty']} {ORE_BY_KEY[c['ore']].name} to the Concord Exchange"
    if kind == "delivery":
        return f"Deliver {c['qty']} {ORE_BY_KEY[c['ore']].name}"
    if kind == "refined":
        return f"Deliver {c['qty']} {ORE_BY_KEY[c['ore']].ingot}"
    if kind == "harvest":
        cond = "heat exceeding 80%" if c["condition"] == "heat80" else "hull dropping below 50%"
        return f"Harvest {c['qty']} {ORE_BY_KEY[c['ore']].name} on {PLANET_BY_KEY[c['planet']].name} " \
               f"without {cond}"
    if kind == "calibrate":
        return f"Calibrate Sub-Surface Relay #{c.get('relay_no', 4)} on {PLANET_BY_KEY[c['planet']].name}"
    if kind == "salvage":
        return f"Recover {c['qty']} Ancient Data Cores from {PLANET_BY_KEY[c['planet']].name} ruins"
    return "Unknown contract"


def contract_brief(c) -> str:
    kind = c["kind"]
    if kind == "concord":
        return ("Route Second Sky freight to the Concord on Aurelion, then press DELIVER. The Vaskari pay "
                "fairly - and quickly.")
    if kind in ("delivery", "refined"):
        where = "Earth Vault (raw ore)" if kind == "delivery" else "Earth Vault (refined ingots)"
        if ORE_BY_KEY[c["ore"]].universe == "fold":
            return (f"Earth pays triple for Second Sky goods. Route a Fold depot to EARTH (a 3.75x longer haul) "
                    f"and press DELIVER. Source: {where}.")
        return f"Ship the goods home and press DELIVER. Source: {where}."
    if kind == "harvest":
        return "Mine the ore yourself. Breaking the condition resets progress."
    if kind == "calibrate":
        depth = int(c["depth_frac"] * PLANET_BY_KEY[c["planet"]].depth) * C.METERS_PER_TILE
        return f"A dormant relay pings from ~{depth} m down. Reach it and hold [C]. The signal hums your name."
    if kind == "salvage":
        return "Drill megastructure ruins (teal circuitry) for data cores."
    return ""


def fill_board(state):
    st = state.stats()
    avail = state.contracts["available"]
    target = BOARD_SIZE + (1 if st.has("ks:shadowbroker") else 0)
    while len(avail) < target:
        black = st.has("ks:shadowbroker") and not any(c.get("black") for c in avail) \
            and _available_ores_has_tier(state, 2)
        if not black and not any(doable_field_job(state, c) for c in avail):
            avail.append(gen_contract(state, _field_kind(state), easy=True))
        else:
            avail.append(gen_contract(state, "delivery" if black else None, black=black))
    if not any(doable_field_job(state, c) for c in avail):
        # a full board without a field job you can do (e.g. an older save): swap out the offer
        # closest to expiring, so there is always a job that pays without a freighter
        swap = [c for c in avail if not c.get("black")]
        if swap:
            old = min(swap, key=lambda c: c["expires"] if c.get("expires") is not None else 1e9)
            avail[avail.index(old)] = gen_contract(state, _field_kind(state), easy=True)


def _available_ores_has_tier(state, tier):
    return any(t >= 1 for t in _available_ores(state).values())


def board_refresh_cost(state):
    return int(100 * max(0.1, 1 + state.stats()["board_refresh"]))


def refresh_board(state, cost=None):
    cost = board_refresh_cost(state) if cost is None else cost
    if state.credits < cost:
        return False
    state.credits -= cost
    state.contracts["available"] = []
    fill_board(state)
    return True


def accept_contract(state, cid):
    avail = state.contracts["available"]
    active = state.contracts["active"]
    if len(active) >= state.stats().contract_slots:
        return False, "No free contract slots"
    for c in avail:
        if c["id"] == cid:
            avail.remove(c)
            c["expires"] = None
            active.append(c)
            fill_board(state)
            return True, f"Contract accepted: {contract_title(c)}"
    return False, "Contract no longer available"


def abandon_contract(state, cid):
    active = state.contracts["active"]
    for c in active:
        if c["id"] == cid:
            active.remove(c)
            return True
    return False


def can_deliver(state, c) -> bool:
    if c["kind"] == "concord":
        return state.concord["vault"].get(c["ore"], 0) >= c["qty"]
    if c["kind"] == "delivery":
        return state.vault.get(c["ore"], 0) >= c["qty"]
    if c["kind"] == "refined":
        return state.ingots.get(c["ore"], 0) >= c["qty"]
    return False


def deliver_contract(state, cid):
    for c in state.contracts["active"]:
        if c["id"] == cid and can_deliver(state, c):
            store = {"delivery": state.vault, "refined": state.ingots,
                     "concord": state.concord["vault"]}[c["kind"]]
            _take(store, c["ore"], c["qty"])
            complete_contract(state, c)
            return True
    return False


def complete_contract(state, c):
    st = state.stats()
    if c in state.contracts["active"]:
        state.contracts["active"].remove(c)
    reward = int(c["reward_cr"] * (1 + st["contract_payout"] + st[f"payout@{c['kind']}"]))
    state.add_credits(reward)
    state.totals["contracts"] += 1
    state.notify(f"CONTRACT COMPLETE: +{reward:,} cr  // {contract_title(c)}", C.GOLD, "coin")
    if st.has("u:contract_echo") and state.rng.random() < 0.10:
        state.add_credits(reward)
        state.notify(f"CONTRACT ECHO: the payment cleared twice (+{reward:,} cr)", C.GOLD, "coin")
    state.gain_insight(c["reward_insight"] + st["contract_insight"], "contract")
    if c["kind"] == "concord":
        recover_log(state, "concord")
    if c.get("relic"):
        missing = [r for r in U.RELICS if r not in state.relics and r not in U.LORE_RELICS]
        if missing:
            r = state.rng.choice(missing)
            state.relics.append(r)
            state.invalidate()
            state.notify(f"RELIC ACQUIRED: {U.RELICS[r][0]}", C.VIOLET, "keystone")
        else:
            state.add_credits(reward)
    fill_board(state)


def record_harvest(state, planet_key, ore_key, n):
    """Called by the mining scene whenever ore is collected."""
    for c in list(state.contracts["active"]):
        if c["kind"] in ("harvest", "salvage") and c["planet"] == planet_key and c["ore"] == ore_key:
            c["progress"] += n
            if c["progress"] >= c["qty"]:
                complete_contract(state, c)


def check_conditions(state, planet_key, heat_frac, hull_frac):
    for c in state.contracts["active"]:
        if c["kind"] != "harvest" or c["planet"] != planet_key:
            continue
        bad = (c["condition"] == "heat80" and heat_frac > 0.8) or (c["condition"] == "hull50" and hull_frac < 0.5)
        if bad and not c.get("breached"):
            c["breached"] = True
            if c["progress"] > 0:
                state.notify("CONTRACT CONDITION BREACHED - harvest progress reset", C.RED, "alert")
            c["progress"] = 0
        elif not bad:
            c["breached"] = False


def complete_calibration(state, cid):
    for c in state.contracts["active"]:
        if c["id"] == cid and c["kind"] == "calibrate":
            complete_contract(state, c)
            recover_log(state, "relay")
            return True
    return False


def _tick_contracts(state, st, dt):
    ct = state.contracts
    if not ct["available"]:
        fill_board(state)
    for c in list(ct["available"]):
        if c.get("expires") is not None:
            c["expires"] -= dt
            if c["expires"] <= 0:
                ct["available"].remove(c)
    if not any(doable_field_job(state, c) for c in ct["available"]):
        fill_board(state)            # the last doable field job expired: post a fresh one at once
    for c in list(ct["active"]):
        if c.get("deadline") is not None:
            c["deadline"] -= dt
            if c["deadline"] <= 0:
                ct["active"].remove(c)
                state.notify("Black-market contract expired. The broker will remember.", C.RED, "alert")
    if len(ct["available"]) < BOARD_SIZE:
        ct["timer"] += dt
        if ct["timer"] >= 20:
            ct["timer"] = 0
            fill_board(state)
    if st.has("ks:monopoly"):
        ct["mono"] = ct.get("mono", 0.0) + dt
        if ct["mono"] >= 3.0:
            ct["mono"] = 0.0
            _monopoly(state, st)


def _monopoly(state, st):
    ct = state.contracts
    for c in list(ct["active"]):
        if c["kind"] in ("delivery", "refined") and c["tier"] <= 2 and not c.get("black") and can_deliver(state, c):
            state.notify("Automated Monopoly: drones fulfilled a contract", C.BLUE)
            deliver_contract(state, c["id"])
    while len(ct["active"]) < st.contract_slots - 1:
        pick = next((c for c in ct["available"] if c["kind"] in ("delivery", "refined") and c["tier"] <= 2
                     and not c.get("black")), None)
        if not pick:
            break
        accept_contract(state, pick["id"])


# ======================================================================================
# workshop purchases
# ======================================================================================
def next_rig_cost(state, key):
    lvl = state.upgrades[key]
    costs = U.RIG_UPGRADES[key]["costs"]
    return costs[lvl + 1] if lvl + 1 < len(costs) else None


def buy_rig_upgrade(state, key):
    cost = next_rig_cost(state, key)
    if cost is None:
        return False, "Maximum level"
    if not state.pay(cost):
        return False, "Insufficient credits / ingots"
    state.upgrades[key] += 1
    state.invalidate()
    lvl = state.upgrades[key]
    return True, f"Installed {U.RIG_UPGRADES[key]['levels'][lvl]}"


def buy_gear(state, key):
    g = U.GEAR[key]
    if key in state.gear:
        return False, "Already installed"
    if g["license"] and not state.has(g["license"]):
        return False, "Licence required (Constellation)"
    if not state.pay(g["cost"]):
        return False, "Insufficient credits / ingots"
    state.gear.add(key)
    state.invalidate()
    return True, f"Installed {g['name']}"


def buy_engine(state):
    nxt = state.fleet["engine"] + 1
    if nxt >= len(U.ENGINES):
        return False, "Maximum drive"
    eng = U.ENGINES[nxt]
    if eng["license"] and not state.has(eng["license"]):
        return False, "Licence required (Constellation)"
    if not state.pay(eng["cost"]):
        return False, "Insufficient credits / ingots"
    state.fleet["engine"] = nxt
    state.invalidate()
    return True, f"Fleet refit: {eng['name']} Drives"


def buy_bay(state):
    nxt = state.fleet["bay"] + 1
    if nxt >= len(U.BAYS):
        return False, "Maximum bay"
    if not state.pay(U.BAYS[nxt]["cost"]):
        return False, "Insufficient credits / ingots"
    state.fleet["bay"] = nxt
    state.invalidate()
    return True, f"Fleet cargo bays expanded to {U.BAYS[nxt]['cap']} t"


def buy_shield(state):
    nxt = state.fleet["shield"] + 1
    if nxt >= len(U.SHIELDS):
        return False, "Maximum shielding"
    if not state.pay(U.SHIELDS[nxt]["cost"]):
        return False, "Insufficient credits / ingots"
    state.fleet["shield"] = nxt
    state.invalidate()
    return True, f"Fleet heat shields: {U.SHIELDS[nxt]['name']}"


def buy_fleet_gear(state, key):
    g = U.FLEET_GEAR[key]
    if state.fleet.get(key):
        return False, "Already installed"
    if not state.has(g["license"]):
        return False, "Licence required (Constellation)"
    if not state.pay(g["cost"]):
        return False, "Insufficient credits / ingots"
    state.fleet[key] = True
    return True, f"Fleet upgrade: {g['name']}"


# ======================================================================================
# planets, megaprojects, rebirth
# ======================================================================================
def galaxy_unlocked(state, gkey):
    g = GALAXY_BY_KEY[gkey]
    if g["universe"] == "fold" and not state.fold_open:
        return False
    return gkey in state.galaxies or g["jump"] == 0


def galaxy_complete(state, gkey):
    return all(state.planets[p.key]["unlocked"] for p in planets_in(gkey))


def jump_cost(state, gkey):
    return int(GALAXY_BY_KEY[gkey]["jump"] * max(0.2, 1 - state.stats()["jump_discount"]))


def galaxy_block(state, gkey):
    """Why a galaxy's jump licence can't be bought yet (None if it can)."""
    g = GALAXY_BY_KEY[gkey]
    if galaxy_unlocked(state, gkey):
        return "already charted"
    if g["universe"] == "fold" and not state.fold_open:
        return "the Fold is sealed"
    prev = previous_galaxy(gkey)
    if prev and not galaxy_complete(state, prev):
        return f"license every world in {GALAXY_BY_KEY[prev]['name']} first"
    if state.credits < jump_cost(state, gkey):
        return "insufficient credits"
    return None


def unlock_galaxy(state, gkey):
    block = galaxy_block(state, gkey)
    if block:
        return False, block[0].upper() + block[1:]
    state.credits -= jump_cost(state, gkey)
    state.galaxies.add(gkey)
    return True, f"Jump licence granted: {GALAXY_BY_KEY[gkey]['name']}"


def prime_progress(state):
    prime = [p for p in PLANETS if GALAXY_BY_KEY[p.galaxy]["universe"] == "prime"]
    return sum(1 for p in prime if state.planets[p.key]["unlocked"]), len(prime)


def check_fold(state):
    """The seam at the bottom of the Magellan Abyss opens once every Prime world is licensed."""
    have, total = prime_progress(state)
    if not state.fold_open and have >= total:
        state.fold_open = True
        state.totals["fold_opened"] += 1
        state.notify("THE FOLD IS OPEN // a second universe waits beyond the Magellan seam", C.VIOLET, "keystone")
        state.notify("New in the Star Map: THE SECOND SKY. New tab: CONCORD.", C.CYAN)
        fill_board(state)
        return True
    return False


def unlock_planet(state, key):
    p = PLANET_BY_KEY[key]
    pd = state.planets[key]
    if pd["unlocked"]:
        return False, "Already licensed"
    if not galaxy_unlocked(state, p.galaxy):
        return False, f"Requires a jump licence for {GALAXY_BY_KEY[p.galaxy]['name']}"
    if state.recovery < p.recovery_req:
        return False, f"Requires {p.recovery_req:.0f}% Earth recovery"
    if state.credits < p.license:
        return False, "Insufficient credits"
    state.credits -= p.license
    pd["unlocked"] = True
    fill_board(state)
    check_fold(state)
    return True, f"Extraction licence granted: {p.name}"


def supply_project(state, key):
    mp = next(m for m in U.MEGAPROJECTS if m["key"] == key)
    if key in state.completed_projects:
        return False
    supplied = state.megaprojects.setdefault(key, {})
    moved = 0
    scale = project_scale(state)
    for ore_key, need in mp["needs"].items():
        need = int(need * scale)
        give = min(need - supplied.get(ore_key, 0), state.ingots.get(ore_key, 0))
        if give > 0:
            _take(state.ingots, ore_key, give)
            supplied[ore_key] = supplied.get(ore_key, 0) + give
            moved += give
    if all(supplied.get(k, 0) >= int(n * scale) for k, n in mp["needs"].items()):
        state.completed_projects.append(key)
        reward = int(mp["credits"] * scale)
        state.add_credits(reward)
        state.gain_insight(5, "megaproject")
        state.notify(f"MEGAPROJECT COMPLETE: {mp['name']}  +{reward:,} cr  // Earth recovery "
                     f"{state.recovery:.0f}%", C.GOLD, "keystone")
    return moved > 0


def project_scale(state):
    scale = 1 + 0.3 * (state.cycle - 1)
    return scale * (0.85 if state.has("meta:projects") else 1.0)


def rebirth_cores(state) -> int:
    cores = 4 + math.sqrt(max(0.0, state.totals.get("cycle_credits", 0)) / 2000) + 2 * (state.cycle - 1)
    if state.has("meta:coresx"):
        cores *= 1.25
    if state.has("meta:cores2"):
        cores += 2
    if state.has("meta:foldcores") and state.fold_open:
        cores += 3
    return int(cores)


def rebirth(state):
    if state.recovery < 100:
        return None
    cores = rebirth_cores(state)
    fresh = new_game(state)
    fresh.cores += cores
    fresh.totals["rebirths"] = fresh.totals.get("rebirths", 0) + 1
    fresh.notify(f"EARTH REBIRTH // Cycle {fresh.cycle} begins. +{cores} Dark Matter Cores", C.VIOLET, "keystone")
    fill_board(fresh)
    return fresh


# ======================================================================================
# narrative logs
# ======================================================================================
def recover_log(state, planet_key):
    """Recover the next undiscovered log for a world ("relay" = SIGNAL-79 transmissions)."""
    found = state.lore["found"]
    for log in LOGS:
        if log["planet"] == planet_key and log["id"] not in found:
            found.append(log["id"])
            state.notify(f"LOG RECOVERED: {log['title']}  [{THREADS[log['thread']]['name']}]",
                         THREADS[log["thread"]]["color"], "lore")
            state.gain_insight(1 + state.stats()["log_insight"], "archive")
            _check_thread(state, log["thread"])
            return log
    return None


def thread_progress(state, thread):
    logs = [log for log in LOGS if log["thread"] == thread]
    return sum(1 for log in logs if log["id"] in state.lore["found"]), len(logs)


def _check_thread(state, thread):
    have, total = thread_progress(state, thread)
    if have < total:
        return
    relic = THREADS[thread]["reward"]
    if relic not in state.relics:
        state.relics.append(relic)
        state.invalidate()
        state.notify(f"THREAD COMPLETE: {THREADS[thread]['name']} - relic: {U.RELICS[relic][0]}", C.VIOLET,
                     "keystone")


def unread_logs(state):
    return [i for i in state.lore["found"] if i not in state.lore["read"]]


def mark_read(state, log_id):
    if log_id in LOG_BY_ID and log_id not in state.lore["read"]:
        state.lore["read"].append(log_id)


def mark_decrypted(state, log_id):
    if log_id in LOG_BY_ID and log_id not in state.lore["decrypted"]:
        state.lore["decrypted"].append(log_id)
