"""Persistent game state, stat aggregation and save/load."""

import random
import time
from collections import defaultdict, deque

from . import config as C
from . import paths
from . import skilltree
from .data import upgrades as U
from .data.ores import ORE_BY_KEY, ORES
from .data.planets import PLANETS, PLANET_ORDER


class Stats:
    """Aggregated modifiers (skill nodes + meta + relics + gear) plus derived rig numbers."""

    def __init__(self):
        self.v = defaultdict(float)
        self.flags = set()

    def __getitem__(self, key):
        return self.v.get(key, 0.0)

    def has(self, flag):
        return flag in self.flags


def _new_planet_state(key):
    return {"unlocked": key == "luna", "visited": False, "depot": {}, "driver_budget": 0.0, "gate": None,
            "auto": True, "structures": [], "refine_budget": 0.0, "route": "concord"}


def _new_ship(index):
    return {"name": U.SHIP_NAMES[index % len(U.SHIP_NAMES)], "state": "idle", "planet": None,
            "t": 0.0, "total": 0.0, "cargo": {}}


class GameState:
    def __init__(self, seed=None):
        self.version = C.SAVE_VERSION
        self.slot = 1
        self.seed = seed if seed is not None else random.randrange(1, 2 ** 31)
        self.cycle = 1
        self.credits = 1500.0
        self.insight = 3
        self.insight_progress = 0.0
        self.cores = 0
        self.allocated = {0}
        self.meta = {"core"}
        self.relics = []
        self.upgrades = {k: 0 for k in U.RIG_ORDER}
        self.gear = set()
        self.fleet = {"ships": [_new_ship(0)], "engine": 0, "bay": 0, "shield": 0, "autopilot": False,
                      "turrets": False}
        self.drones = {"owned": 0, "assigned": {}}
        self.planets = {k: _new_planet_state(k) for k in PLANET_ORDER}
        self.vault = {}
        self.ingots = {}
        self.refinery = {"queue": []}
        self.contracts = {"available": [], "active": [], "timer": 0.0, "next_id": 1}
        self.megaprojects = {mp["key"]: {} for mp in U.MEGAPROJECTS}
        self.completed_projects = []
        self.market = {"sat": {}}
        self.totals = defaultdict(float)
        self.last_planet = "luna"
        self.play_time = 0.0
        self.sim_time = 0.0
        self.tutorial_seen = False
        self.lore = {"found": [], "read": [], "decrypted": []}
        self.galaxies = {"sol"}          # galaxies with a jump licence this cycle
        self.fold_open = False           # the Second Sky, once opened, stays open forever
        self.debt = 0.0                  # Earth Command fuel advances, repaid from future earnings
        self.concord = {"vault": {}, "ingots": {}}   # goods at the Vaskari Concord Exchange
        # runtime only
        self.field_planet = None   # planet whose drones are flying in the mining scene
        self.toasts = []
        self.log = deque(maxlen=80)
        self._stats = None
        self.rng = random.Random(self.seed ^ 0x79)

    # ------------------------------------------------------------------------------
    # notifications
    # ------------------------------------------------------------------------------
    def notify(self, text, color=C.CRT, sound=None, audio=None):
        self.toasts.append({"text": text, "color": color, "t": 4.0, "sound": sound})
        self.log.appendleft((text, color))
        if len(self.toasts) > 6:
            self.toasts.pop(0)

    # ------------------------------------------------------------------------------
    # stats
    # ------------------------------------------------------------------------------
    def invalidate(self):
        self._stats = None

    def stats(self) -> Stats:
        if self._stats is None:
            self._stats = self._compute_stats()
        return self._stats

    def _compute_stats(self) -> Stats:
        s = Stats()
        tree = skilltree.get_tree()
        for nid in self.allocated:
            if 0 <= nid < len(tree.nodes):
                node = tree.nodes[nid]
                for k, v in node.effects.items():
                    s.v[k] += v
                s.flags.update(node.flags)
        meta = skilltree.get_meta()
        for key in self.meta:
            node = meta.by_key.get(key)
            if node:
                for k, v in node.effects.items():
                    s.v[k] += v
                s.flags.update(node.flags)
        for r in self.relics:
            rel = U.RELICS.get(r)
            if rel:
                for k, v in rel[1].items():
                    s.v[k] += v
        for g in self.gear:
            s.flags.add("gear:" + g)
        if "meta:drones" in s.flags:
            s.flags.add("lic:drones")
        up = self.upgrades
        s.drill_power = U.RIG_UPGRADES["drill"]["values"][up["drill"]] * (1 + s["drill_speed"])
        s.max_hull = U.RIG_UPGRADES["hull"]["values"][up["hull"]] * (1 + s["hull"])
        s.max_energy = U.RIG_UPGRADES["energy"]["values"][up["energy"]] * (1 + s["energy_cap"])
        s.cargo_slots = int(round(U.RIG_UPGRADES["cargo"]["values"][up["cargo"]] * (1 + s["cargo_cap"])))
        s.thrust = U.RIG_UPGRADES["thrusters"]["values"][up["thrusters"]] * (1 + s["thrust"])
        s.weight_limit = U.WEIGHT_LIMIT[up["thrusters"]] * (1 + s["weight_limit"])
        s.cooling = U.RIG_UPGRADES["coolant"]["values"][up["coolant"]]
        s.max_heat = 100.0 * (1 + s["heat_tolerance"])
        s.hazard_resist = min(0.85, s["hazard_resist"])
        s.contract_slots = 3 + int(s["contract_slots"])
        s.refine_lines = 1 + int(s["refine_lines"])
        s.drone_cap = 4 + int(s["drone_cap"])
        engine = U.ENGINES[self.fleet["engine"]]
        s.ship_speed = engine["speed"] * (1 + s["ship_speed"])
        s.ship_fuel = engine["fuel"] * max(0.2, 1 + s["fuel_cost"])
        s.ship_cap = U.BAYS[self.fleet["bay"]]["cap"] * (1 + s["ship_capacity"])
        s.reentry = U.SHIELDS[self.fleet["shield"]]["loss"] * max(0.0, 1 + s["reentry_loss"])
        s.ore_richness = 1 + s["ore_richness"] + 0.12 * (self.cycle - 1)
        s.hazard_scale = 1 + 0.25 * (self.cycle - 1)
        return s

    def has(self, flag) -> bool:
        return flag in self.stats().flags

    # ------------------------------------------------------------------------------
    # currencies & materials
    # ------------------------------------------------------------------------------
    def add_credits(self, amount, earned=True):
        if earned and amount > 0:
            self.totals["credits_earned"] += amount
            self.totals["cycle_credits"] += amount
            if self.debt > 0:
                # Earth Command garnishes part of every payment until fuel advances are repaid
                repay = min(self.debt, amount * U.DEBT_REPAY_SHARE)
                self.debt -= repay
                amount -= repay
                self.totals["debt_repaid"] += repay
                if self.debt < 0.5:
                    self.debt = 0.0
                    self.notify("Fuel advances repaid in full. Earth Command thanks you.", C.CRT)
        self.credits += amount

    def repay_debt(self) -> float:
        """Pay down fuel advances from cash on hand; returns the amount paid."""
        paid = min(self.debt, max(0.0, self.credits))
        self.credits -= paid
        self.debt -= paid
        self.totals["debt_repaid"] += paid
        if self.debt < 0.5:
            self.debt = 0.0
        return paid

    def can_afford(self, cost) -> bool:
        if cost is None:
            return False
        credits, mats = cost
        if self.credits + 1e-6 < credits:
            return False
        return all(self.ingots.get(k, 0) >= n for k, n in mats.items())

    def pay(self, cost) -> bool:
        if not self.can_afford(cost):
            return False
        credits, mats = cost
        self.credits -= credits
        for k, n in mats.items():
            self.ingots[k] = self.ingots.get(k, 0) - n
        return True

    def gain_insight(self, amount, source=None):
        amount *= 1 + self.stats()["insight_gain"]
        self.insight_progress += amount
        gained = int(self.insight_progress)
        if gained > 0:
            self.insight_progress -= gained
            self.insight += gained
            self.totals["insight"] += gained
            self.notify(f"+{gained} INSIGHT DATA" + (f"  ({source})" if source else ""), C.CYAN, "unlock")
        return gained

    def add_to(self, store: dict, key, n):
        store[key] = store.get(key, 0) + n
        if store[key] <= 0:
            store.pop(key, None)

    def planet(self, key):
        return self.planets[key]

    def unlocked_planets(self):
        return [p for p in PLANETS if self.planets[p.key]["unlocked"]]

    @property
    def recovery(self) -> float:
        return 20.0 * len(self.completed_projects)

    # ------------------------------------------------------------------------------
    # serialisation
    # ------------------------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "version": self.version, "slot": self.slot, "seed": self.seed, "cycle": self.cycle,
            "credits": self.credits,
            "insight": self.insight, "insight_progress": self.insight_progress, "cores": self.cores,
            "allocated": sorted(self.allocated), "meta": sorted(self.meta), "relics": list(self.relics),
            "upgrades": dict(self.upgrades), "gear": sorted(self.gear), "fleet": self.fleet,
            "drones": self.drones, "planets": self.planets, "vault": self.vault, "ingots": self.ingots,
            "refinery": self.refinery, "contracts": self.contracts, "megaprojects": self.megaprojects,
            "completed_projects": self.completed_projects, "market": self.market,
            "totals": dict(self.totals), "last_planet": self.last_planet, "play_time": self.play_time,
            "sim_time": self.sim_time, "tutorial_seen": self.tutorial_seen, "lore": self.lore,
            "galaxies": sorted(self.galaxies), "fold_open": self.fold_open, "concord": self.concord,
            "debt": self.debt,
            "saved_at": time.time(),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "GameState":
        s = cls(seed=d.get("seed"))
        s.cycle = int(d.get("cycle", 1))
        s.credits = float(d.get("credits", 1500))
        s.insight = int(d.get("insight", 0))
        s.insight_progress = float(d.get("insight_progress", 0))
        s.cores = int(d.get("cores", 0))
        tree = skilltree.get_tree()
        s.allocated = {int(n) for n in d.get("allocated", [0]) if 0 <= int(n) < len(tree.nodes)} | {0}
        s.meta = set(d.get("meta", ["core"])) | {"core"}
        s.relics = [r for r in d.get("relics", []) if r in U.RELICS]
        for k in U.RIG_ORDER:
            top = len(U.RIG_UPGRADES[k]["levels"]) - 1
            s.upgrades[k] = max(0, min(top, int(d.get("upgrades", {}).get(k, 0))))
        s.gear = {g for g in d.get("gear", []) if g in U.GEAR}
        fleet = d.get("fleet") or {}
        s.fleet.update({k: fleet[k] for k in ("engine", "bay", "shield", "autopilot", "turrets") if k in fleet})
        ships = fleet.get("ships")
        if isinstance(ships, list) and ships:
            s.fleet["ships"] = [dict(_new_ship(i), **sh) for i, sh in enumerate(ships)]
        drones = d.get("drones") or {}
        s.drones = {"owned": int(drones.get("owned", 0)), "assigned": dict(drones.get("assigned", {}))}
        for key, pdata in (d.get("planets") or {}).items():
            if key in s.planets and isinstance(pdata, dict):
                s.planets[key].update(pdata)
                _migrate_structures(s.planets[key])
        s.vault = {k: int(v) for k, v in (d.get("vault") or {}).items() if k in ORE_BY_KEY and v > 0}
        s.ingots = {k: int(v) for k, v in (d.get("ingots") or {}).items() if k in ORE_BY_KEY and v > 0}
        s.refinery = d.get("refinery") or {"queue": []}
        s.contracts = d.get("contracts") or s.contracts
        for key in ("available", "active"):
            s.contracts.setdefault(key, [])
        s.contracts.setdefault("timer", 0.0)
        s.contracts.setdefault("next_id", 1)
        mp = d.get("megaprojects") or {}
        for key in s.megaprojects:
            s.megaprojects[key] = dict(mp.get(key, {}))
        s.completed_projects = list(d.get("completed_projects", []))
        s.market = d.get("market") or {"sat": {}}
        s.totals.update(d.get("totals") or {})
        s.last_planet = d.get("last_planet", "luna") if d.get("last_planet") in s.planets else "luna"
        s.play_time = float(d.get("play_time", 0))
        s.sim_time = float(d.get("sim_time", 0))
        s.tutorial_seen = bool(d.get("tutorial_seen", False))
        from .data.galaxies import GALAXY_BY_KEY
        s.galaxies = {g for g in d.get("galaxies", ["sol"]) if g in GALAXY_BY_KEY} | {"sol"}
        s.fold_open = bool(d.get("fold_open", False))
        s.debt = max(0.0, float(d.get("debt", 0.0)))
        concord = d.get("concord") or {}
        s.concord = {k: {o: int(n) for o, n in (concord.get(k) or {}).items() if o in ORE_BY_KEY and n > 0}
                     for k in ("vault", "ingots")}
        lore = d.get("lore") or {}
        from .data.lore import LOG_BY_ID
        for k in s.lore:
            s.lore[k] = [i for i in lore.get(k, []) if i in LOG_BY_ID]
        return s

    def save(self):
        paths.write_json_atomic(paths.save_path(self.slot), self.to_dict())

    @staticmethod
    def load(slot=1):
        data = paths.read_json(paths.save_path(slot))
        if not data:
            return None
        try:
            state = GameState.from_dict(data)
        except Exception:
            return None
        state.slot = slot
        return state


def slot_summary(slot):
    """Light-weight description of a save slot for menus (None = empty)."""
    path = paths.save_path(slot)
    if not path.exists():
        return None
    data = paths.read_json(path)
    if not isinstance(data, dict):
        return {"corrupt": True}
    from .data.planets import PLANET_BY_KEY
    planet = PLANET_BY_KEY.get(data.get("last_planet"), None)
    return {"corrupt": False, "cycle": int(data.get("cycle", 1)), "credits": float(data.get("credits", 0)),
            "insight": int(data.get("insight", 0)), "play_time": float(data.get("play_time", 0)),
            "recovery": 20.0 * len(data.get("completed_projects", [])),
            "nodes": len(data.get("allocated", [])), "planet": planet.name if planet else "Luna",
            "logs": len((data.get("lore") or {}).get("found", [])), "saved_at": data.get("saved_at")}


def _migrate_structures(pd):
    """Saves from before surface outposts stored a mass-driver flag and a bare gate dict."""
    structs = pd.setdefault("structures", [])
    legacy = pd.pop("driver", None)
    n_drivers = int(legacy) if isinstance(legacy, (bool, int)) else 0
    have = sum(1 for st in structs if st.get("kind") == "driver")
    for _ in range(max(0, n_drivers - have)):
        structs.append({"kind": "driver", "x": None})
    if pd.get("gate") and not any(st.get("kind") == "gate" for st in structs):
        structs.append({"kind": "gate", "x": None})
    pd.setdefault("refine_budget", 0.0)


def new_game(previous: "GameState" = None) -> GameState:
    """Fresh state. When ``previous`` is given this is an Earth Rebirth: skill nodes,
    meta nodes, relics, insight and cores carry over and meta perks are applied."""
    s = GameState()
    if previous is None:
        return s
    s.slot = previous.slot
    s.cycle = previous.cycle + 1
    s.allocated = set(previous.allocated)
    s.meta = set(previous.meta)
    s.relics = list(previous.relics)
    s.insight = previous.insight
    s.insight_progress = previous.insight_progress
    s.cores = previous.cores
    s.totals = defaultdict(float, previous.totals)
    s.totals["cycle_credits"] = 0
    s.play_time = previous.play_time
    s.tutorial_seen = True
    s.lore = {k: list(v) for k, v in previous.lore.items()}
    s.fold_open = previous.fold_open
    st = s.stats()
    s.credits = 1500 + st["start_credits"]
    keep = 0.25 if "meta:bank2" in st.flags else (0.10 if "meta:bank" in st.flags else 0.0)
    s.credits += previous.credits * keep
    extra_ships = int("meta:ship" in st.flags) + int("meta:ship2" in st.flags)
    for i in range(extra_ships):
        s.fleet["ships"].append(_new_ship(len(s.fleet["ships"])))
    if "meta:ship2" in st.flags:
        s.fleet["engine"] = 1
    if "meta:routes" in st.flags:
        for k in ("mars", "belt"):
            s.planets[k]["unlocked"] = True
    if "meta:deeproutes" in st.flags:
        for k in ("europa", "io"):
            s.planets[k]["unlocked"] = True
    if "meta:gate" in st.flags:
        s.planets["luna"]["gate"] = {"level": 1, "stability": 100.0, "offline": 0.0, "budget": 0.0}
        s.planets["luna"]["structures"].append({"kind": "gate", "x": None})
    drones = 3 * int("meta:drones" in st.flags) + 3 * int("meta:drones2" in st.flags)
    if drones:
        s.drones["owned"] = drones
        s.drones["assigned"] = {"luna": drones}
    if "meta:veteran" in st.flags:
        for k in s.upgrades:
            s.upgrades[k] = 1
    apply_meta_assets(s, st.flags)
    s.invalidate()
    return s


def apply_meta_assets(s, flags):
    """Starting assets granted by Meta-Constellation perks (idempotent)."""
    flags = set(flags)
    for flag, galaxy in (("meta:gal_andromeda", "andromeda"), ("meta:gal_cygnus", "cygnus"),
                         ("meta:gal_magellan", "magellan")):
        if flag in flags:
            s.galaxies.add(galaxy)
    if "meta:folddrive" in flags:
        s.fleet["engine"] = max(s.fleet["engine"], U.FOLD_DRIVE)
    if "meta:acidkit" in flags:
        s.gear.update({"acid_bit", "acid_canopy"})
    if "meta:ionkit" in flags:
        s.gear.add("ion_shield")
    if "meta:latticekit" in flags:
        s.gear.add("lattice_bit")
    if "meta:aurelian" in flags and s.fold_open:
        for p in ("kesh", "vey", "goldteeth", "ashenchoir"):
            s.planets[p]["unlocked"] = True
    if "meta:insight5" in flags:
        s.insight += 5
    if "meta:xenoroute" in flags:
        s.planets["xeno7"]["unlocked"] = True
    if "meta:magroute" in flags:
        s.planets["magnetar"]["unlocked"] = True
    if "meta:fleetkit" in flags:
        s.fleet["bay"] = max(s.fleet["bay"], 1)
        s.fleet["shield"] = max(s.fleet["shield"], 1)
    luna = s.planets["luna"].setdefault("structures", [])
    for flag, kind in (("meta:battery", "battery"), ("meta:refinery", "refinery")):
        if flag in flags and not any(st.get("kind") == kind for st in luna):
            luna.append({"kind": kind, "x": None})
    if "meta:veteran2" in flags:
        for k in ("drill", "thrusters"):
            s.upgrades[k] = max(s.upgrades[k], 2)
    if "meta:starterkit" in flags:
        s.gear.update({"scanner", "percussion"})
    if "meta:gearkit" in flags:
        s.gear.update({"thermal", "pressure"})
    s.invalidate()
