"""THE CONSTELLATION OF THE CONTRACTOR.

A deterministic, procedurally laid-out 360-degree skill web with 1,200+ nodes in six
branches radiating out from [Earth Mechanics Certification], plus the smaller
Meta-Constellation bought with Dark Matter Cores after an Earth Rebirth.

Generation only uses ``random.Random.random()`` (whose output is guaranteed stable
across Python versions and platforms) so a save file made on Windows maps to the
exact same nodes on Linux and vice versa.
"""

import math
import random

from . import config as C
from .data.expanse import (CONTRACT_KIND_NAMES, EXPANSE_MINORS, NEW_STAT_LABELS, PARAGONS, QUAL_LABELS,
                           UNIQUE_FLAG_TEXT, UNIQUES)

# --------------------------------------------------------------------------------------
# stat vocabulary
# --------------------------------------------------------------------------------------
STAT_LABELS = {
    "drill_speed": ("Drill Speed", "pct"),
    "rare_yield": ("Bonus Ore Yield Chance", "pct"),
    "heat_tolerance": ("Heat Tolerance", "pct"),
    "drill_energy": ("Drill Energy Cost", "pct"),
    "insight_gain": ("Insight Gain", "pct"),
    "ship_capacity": ("Freighter Cargo Capacity", "pct"),
    "ship_speed": ("Freighter Speed", "pct"),
    "fuel_cost": ("Freighter Fuel Cost", "pct"),
    "contract_payout": ("Contract Payouts", "pct"),
    "reentry_loss": ("Re-entry Cargo Loss", "pct"),
    "gate_entropy": ("Teleport Entropy Loss", "pct"),
    "gate_stability": ("Gate Stability", "pct"),
    "gate_throughput": ("Gate Throughput", "pct"),
    "driver_accuracy": ("Mass Driver Accuracy", "pct"),
    "refine_speed": ("Refining Speed", "pct"),
    "ingot_value": ("Refined Ingot Value", "pct"),
    "refine_yield": ("Bonus Ingot Chance", "pct"),
    "market_price": ("Market Sell Prices", "pct"),
    "drone_yield": ("Drone Yield", "pct"),
    "drone_speed": ("Drone Speed", "pct"),
    "drone_cap": ("Max Drones", "flat"),
    "hull": ("Hull Integrity", "pct"),
    "energy_cap": ("Energy Capacity", "pct"),
    "energy_regen": ("Energy Regen / sec", "flat"),
    "thrust": ("Thruster Power", "pct"),
    "cargo_cap": ("Rig Cargo Slots", "pct"),
    "weight_limit": ("Rig Weight Limit", "pct"),
    "hazard_resist": ("Hazard Resistance", "pct"),
    "light_radius": ("Headlamp Radius", "pct"),
    "contract_slots": ("Active Contract Slots", "flat"),
    "refine_lines": ("Refinery Lines", "flat"),
    "ore_richness": ("Ore Vein Richness", "pct"),
    "start_credits": ("Starting Credits", "flat"),
}

FLAG_TEXT = {
    "lic:percussion": "Licence: Percussion Drill Head (Workshop)",
    "lic:preheater": "Licence: Thermal Pre-Heater (Workshop)",
    "lic:phase": "Licence: Phase-Anchor Drill (Workshop)",
    "lic:ion": "Licence: Ion Drive for freighters",
    "lic:fusion": "Licence: Fusion Drive for freighters",
    "lic:antimatter": "Licence: Antimatter Drive for freighters",
    "lic:autopilot": "Licence: Autopilot AI for freighters",
    "lic:turrets": "Licence: Freighter Defense Turrets",
    "lic:mass_driver": "Licence: build Kinetic Mass Drivers (Logistics Phase 2)",
    "lic:gate": "Licence: build Aether Gates (Logistics Phase 3)",
    "lic:containment": "Licence: Magnetic Containment Field (Workshop)",
    "lic:drones": "Licence: Drone Bay - buy autonomous mining drones",
    "lic:pressure": "Licence: Pressure Plating (Workshop)",
    "lic:thermal": "Licence: Thermal Shielding (Workshop)",
    "lic:anchor": "Licence: Heavy Anchor Hydraulics (Workshop)",
    "lic:radiation": "Licence: Radiation Hardening Suite (Workshop)",
    "free_recall": "Emergency recall is free and keeps all cargo",
    "demolition": "Gas pockets no longer damage the rig",
    "drill_to_gate": "Drill-to-Gate Transfer: on planets with an Aether Gate, mined ore "
                     "beams straight into the depot (bypasses rig cargo)",
    "alchemical_teleport": "Alchemical Teleportation: 15% of gate-transferred ore arrives refined",
    "thermal_synergy": "+25% drill speed while rig heat is above 50%",
    "auto_smelt_drones": "Drone output is delivered to depots pre-sorted (+20% drone value)",
    "hardened_swarm": "Drones on Tier 3+ worlds suffer no hazard penalty",
    "drill_to_hold": "Drilling restores 0.4 energy per tile broken",
    # keystones
    "ks:shatterpoint": "Breaking an ore vein emits its resonance frequency: every identical vein within "
                       "50 m violently shatters into collectable ore. (8 s cooldown)",
    "ks:overdrill": "Disables heat limiters: drills mine 300% faster and never thermally detonate, but "
                    "running at max heat slowly damages hull integrity.",
    "ks:massslip": "Freighters may load to 150% capacity. Overloaded freighters gain +50% top speed "
                   "instead of suffering penalties.",
    "ks:dropship": "Freighters perform high-speed atmospheric flybys: return trips 35% faster and "
                   "zero re-entry losses.",
    "ks:shadowbroker": "Unlocks high-risk, timed black-market contracts paying out in esoteric relics.",
    "ks:tetherless": "Your drill head beams harvested ore straight into Earth's vault in real time, "
                     "bypassing cargo and freighters. Drilling consumes 400% more energy.",
    "ks:fusiontransit": "Ore teleported through Aether Gates fuses into refined ingots mid-transit.",
    "ks:alchemy": "Subatomic Alchemy: convert 150 Ferrite + 150 Silicon into 1 Chrono-Ferrite (Vault).",
    "ks:coldsmelt": "Cold-Smelting Matrix: refining is instant and doubles yield, consuming 1 raw "
                    "Cryo-Aetherite per 10 units refined.",
    "ks:singularity": "Singularity Furnace: convert 100 raw Tier 1-2 scrap into 1 random rare high-tier "
                      "ingot instantly (Vault).",
    "ks:hivemind": "Drones copy your skill-tree drill speed and ore-yield bonuses.",
    "ks:monopoly": "Drones automatically accept and deliver lower-tier (T1-T2) Earth delivery contracts.",
    "ks:hazardabsorb": "Environmental damage is absorbed by the rig and converted into +100% mining "
                       "speed and energy regeneration for 5 s.",
    "ks:geothermal": "Standing near magma or in extreme heat recharges rig energy at 500% speed.",
    "ks:kineticcargo": "Converts cargo weight into momentum: the heavier your hold, the faster you "
                       "move and drill sideways (up to +200%).",
}


STAT_LABELS.update(NEW_STAT_LABELS)
FLAG_TEXT.update(UNIQUE_FLAG_TEXT)


def _qualifier_name(q):
    from .data.ores import ORE_BY_KEY
    from .data.planets import PLANET_BY_KEY
    if q in PLANET_BY_KEY:
        return PLANET_BY_KEY[q].name
    if q in ORE_BY_KEY:
        return ORE_BY_KEY[q].name
    return CONTRACT_KIND_NAMES.get(q, q)


def stat_label(key):
    """(label, mode) for plain and qualified (``base@qualifier``) stat keys."""
    if "@" in key:
        base, q = key.split("@", 1)
        template, mode = QUAL_LABELS.get(base, (base + " ({q})", "pct"))
        return template.format(q=_qualifier_name(q)), mode
    return STAT_LABELS.get(key, (key, "pct"))


def describe_effects(effects: dict, flags=()) -> list:
    out = []
    for key, val in effects.items():
        label, mode = stat_label(key)
        if mode == "pct":
            out.append(f"{'+' if val >= 0 else ''}{val * 100:.1f}% {label}".replace(".0%", "%"))
        else:
            out.append(f"{'+' if val >= 0 else ''}{val:g} {label}")
    for flag in flags:
        if flag in FLAG_TEXT:
            out.append(FLAG_TEXT[flag])
    return out


# --------------------------------------------------------------------------------------
# branch definitions
# --------------------------------------------------------------------------------------
BRANCHES = [
    {"key": "extraction", "name": "I. Extraction & Resonance Drilling", "short": "EXTRACTION",
     "color": (240, 76, 64), "angle": -150, "sector": "Red Sector",
     "gateway": ("Extraction Certification", {"drill_speed": 0.04}),
     "minors": [
         ("drill_speed", 0.02, ["Torque Coupling", "Bit Tempering", "Kerf Optimisation", "Rotor Balancing",
                                "Laser Frequency Split", "Spall Control"]),
         ("rare_yield", 0.015, ["Acoustic Shimmer", "Seam Reading", "Fracture Mapping", "Vein Sense"]),
         ("heat_tolerance", 0.03, ["Thermal Dissipation", "Heat-Sink Fins", "Coolant Lacing"]),
         ("drill_energy", -0.02, ["Efficient Bore", "Pulse Modulation", "Lean Cutting"]),
     ],
     "majors": [
         (2, "Percussion Drill Head", {"drill_speed": 0.05}, ("lic:percussion",)),
         (4, "Deep-Core Scanner Array", {"light_radius": 0.25, "rare_yield": 0.03}, ()),
         (6, "Thermal Pre-Heater Schematic", {"heat_tolerance": 0.05}, ("lic:preheater",)),
         (8, "Laser Frequency Splitting", {"drill_speed": 0.10, "rare_yield": 0.05}, ()),
         (10, "Phase-Anchor Drill Schematic", {"drill_speed": 0.05}, ("lic:phase",)),
         (12, "Heavy Demolition Charges", {"drill_speed": 0.08}, ("demolition",)),
     ],
     "keystones": [("Shatterpoint Resonance", "ks:shatterpoint"), ("Over-Drill Protocol", "ks:overdrill")],
     "notables": ["Harmonic Lattice", "Fault-Line Reader", "Crimson Bore", "Shockwave Coupler", "Rockbreaker's Creed",
                  "Seismic Ear", "Bit of the Deep", "Red Spiral", "Strata Dancer", "Fissure Song"]},
    {"key": "logistics", "name": "II. Logistics & Deep-Space Freighters", "short": "LOGISTICS",
     "color": (245, 196, 70), "angle": -90, "sector": "Gold Sector",
     "gateway": ("Haulage Certification", {"ship_speed": 0.05}),
     "minors": [
         ("ship_capacity", 0.03, ["Hyper-Compressive Stacking", "Pallet Geometry", "Hold Bracing"]),
         ("ship_speed", 0.02, ["Atmospheric Drift", "Burn Scheduling", "Orbital Window Timing"]),
         ("fuel_cost", -0.02, ["Lean Mixture", "Slingshot Routing", "Coast Phases"]),
         ("contract_payout", 0.02, ["Priority Billing", "Broker Rapport", "Reputation Ledger"]),
         ("reentry_loss", -0.04, ["Tile Inspection", "Shallow Re-entry"]),
     ],
     "majors": [
         (2, "Autopilot AI License", {"ship_speed": 0.04}, ("lic:autopilot",)),
         (3, "Priority Shipping Lines", {"contract_slots": 1, "contract_payout": 0.04}, ()),
         (4, "Ion Drive Certification", {"fuel_cost": -0.05}, ("lic:ion",)),
         (5, "Defense Turret Permit", {"ship_capacity": 0.04}, ("lic:turrets",)),
         (6, "Kinetic Rail Engineering", {"driver_accuracy": 0.10}, ("lic:mass_driver",)),
         (8, "Fusion Drive Certification", {"ship_speed": 0.06}, ("lic:fusion",)),
         (10, "Hyper-Compressive Stacking", {"ship_capacity": 0.12}, ()),
         (12, "Antimatter Drive Certification", {"ship_speed": 0.08}, ("lic:antimatter",)),
     ],
     "keystones": [("Mass-Slip Navigation", "ks:massslip"), ("Shadow Broker", "ks:shadowbroker"),
                   ("Orbital Drop-Shipping", "ks:dropship")],
     "notables": ["Golden Corridor", "Tonnage Baron", "Freight Psalm", "Long-Haul Union", "Manifest Mastery",
                  "Burn Ledger", "Escape Velocity", "Convoy Doctrine", "Cargo Cult", "Dock Whisperer"]},
    {"key": "teleport", "name": "III. Subatomic Teleportation", "short": "TELEPORTATION",
     "color": (176, 104, 255), "angle": -30, "sector": "Purple Sector",
     "gateway": ("Quantum Certification", {"gate_stability": 0.05}),
     "minors": [
         ("gate_entropy", -0.03, ["Quantum Harmonic Tuning", "Entropy Damping", "Decoherence Shield"]),
         ("gate_stability", 0.02, ["Magnetic Containment Tuning", "Field Symmetry", "Wave Lock"]),
         ("gate_throughput", 0.03, ["Entangled Buffer", "Bandwidth Folding", "Qubit Packing"]),
         ("energy_cap", 0.02, ["Battery Entanglement", "Capacitor Bloom"]),
     ],
     "majors": [
         (2, "Phase-Shift Recall", {"energy_cap": 0.05}, ("free_recall",)),
         (3, "Quantum Harmonic Tuning", {"gate_entropy": -0.10}, ()),
         (4, "Magnetic Containment Field", {"gate_stability": 0.05}, ("lic:containment",)),
         (6, "Aether Gate Construction", {"gate_stability": 0.05}, ("lic:gate",)),
         (8, "Entangled Buffer Array", {"gate_throughput": 0.15}, ()),
         (10, "Drill-to-Gate Transfer", {"gate_entropy": -0.05}, ("drill_to_gate",)),
     ],
     "keystones": [("Tetherless Singularity", "ks:tetherless"), ("Matter Fusion Transit", "ks:fusiontransit")],
     "notables": ["Bell State", "Spooky Action", "Planck Weaver", "Wormhole Psalm", "Aether Choir",
                  "Superposition", "Zero-Point Tap", "Violet Horizon", "Qubit Forge", "Gate Warden"]},
    {"key": "transmute", "name": "IV. Transmutation & Metallurgy", "short": "METALLURGY",
     "color": (50, 214, 196), "angle": 30, "sector": "Teal Sector",
     "gateway": ("Metallurgy Certification", {"refine_speed": 0.05}),
     "minors": [
         ("refine_speed", 0.03, ["Catalytic Heating", "Crucible Flow", "Slag Skimming"]),
         ("ingot_value", 0.02, ["Isotope Enrichment", "Purity Assay", "Hallmarking"]),
         ("refine_yield", 0.015, ["Alloy Blending", "Dross Recovery"]),
         ("market_price", 0.01, ["Commodity Sense", "Futures Reading"]),
     ],
     "majors": [
         (2, "Refinery Line II", {"refine_lines": 1}, ()),
         (4, "Catalytic Heating Array", {"refine_speed": 0.15}, ()),
         (5, "Isotope Enrichment Plant", {"ingot_value": 0.10}, ()),
         (7, "Refinery Line III", {"refine_lines": 1}, ()),
         (9, "Alloy Arbitrage", {"market_price": 0.08}, ()),
         (11, "Refinery Line IV", {"refine_lines": 1, "refine_yield": 0.05}, ()),
     ],
     "keystones": [("Subatomic Alchemy", "ks:alchemy"), ("Cold-Smelting Matrix", "ks:coldsmelt"),
                   ("Singularity Furnace", "ks:singularity")],
     "notables": ["Philosopher's Crucible", "Teal Flame", "Lattice Perfection", "Mercurial Mind", "Annealer",
                  "Grain Boundary", "Molten Covenant", "Assayer's Eye", "Bessemer Echo", "Hot Isostatic Press"]},
    {"key": "swarm", "name": "V. Autonomous Swarms & AI", "short": "SWARMS",
     "color": (84, 150, 255), "angle": 90, "sector": "Blue Sector",
     "gateway": ("Automation Certification", {"insight_gain": 0.03}),
     "minors": [
         ("drone_yield", 0.03, ["Swarm Telemetry", "Load Balancing", "Ore Triage"]),
         ("drone_speed", 0.02, ["Self-Repairing Chassis", "Rotor Tuning", "Path Optimiser"]),
         ("insight_gain", 0.015, ["Telemetry Mining", "Pattern Harvest", "Signal Parsing"]),
     ],
     "majors": [
         (2, "Drone Bay License", {"drone_cap": 1}, ("lic:drones",)),
         (4, "Swarm Telemetry Uplink", {"drone_cap": 2}, ()),
         (6, "Self-Repairing Chassis", {"drone_yield": 0.10}, ()),
         (8, "Auto-Sorting Hoppers", {"drone_speed": 0.15}, ()),
         (10, "Collective Insight", {"insight_gain": 0.10, "drone_cap": 2}, ()),
         (12, "Swarm Doctrine", {"drone_cap": 3, "drone_yield": 0.10}, ()),
     ],
     "keystones": [("Hivemind Sub-Core", "ks:hivemind"), ("Automated Monopoly", "ks:monopoly")],
     "notables": ["Blue Murmuration", "Many Hands", "Silicon Shepherd", "Machine Chorus", "Distributed Will",
                  "Queen Protocol", "Idle Hands", "Clockwork Tithe", "Echo Mind", "Nest Logic"]},
    {"key": "adapt", "name": "VI. Planetary Adaptation", "short": "ADAPTATION",
     "color": (100, 224, 96), "angle": 150, "sector": "Green Sector",
     "gateway": ("Survival Certification", {"hull": 0.05}),
     "minors": [
         ("hull", 0.03, ["Radiation Hardening", "Armour Ribs", "Impact Foam"]),
         ("energy_cap", 0.025, ["Cell Packing", "Reserve Tanks"]),
         ("thrust", 0.02, ["Grapple Assist", "Nozzle Flare", "Lift Trim"]),
         ("cargo_cap", 0.02, ["Strap Points", "Nested Bins"]),
         ("hazard_resist", 0.03, ["Hazard Sealing", "Thermal Wrap", "Shock Mounts"]),
         ("weight_limit", 0.03, ["Hydraulic Struts", "Load Spreading"]),
     ],
     "majors": [
         (2, "Thermal Shielding", {"hazard_resist": 0.05}, ("lic:thermal",)),
         (3, "Pressure Plating Schematic", {"hull": 0.05}, ("lic:pressure",)),
         (4, "Grapple-Assisted Climb", {"thrust": 0.10}, ()),
         (5, "Heavy Anchor Hydraulics", {"weight_limit": 0.10}, ("lic:anchor",)),
         (7, "Reinforced Cargo Frame", {"cargo_cap": 0.10, "weight_limit": 0.15}, ()),
         (9, "Radiation Hardening Suite", {"hazard_resist": 0.10}, ("lic:radiation",)),
     ],
     "keystones": [("Hazard Absorption Converter", "ks:hazardabsorb"), ("Kinetic Cargo", "ks:kineticcargo"),
                   ("Geo-Thermal Battery", "ks:geothermal")],
     "notables": ["Green Endurance", "Survivor's Grit", "Iron Lung", "Storm Walker", "Magma Skin", "Pressure Hymn",
                  "Wild Frontier", "Unbroken", "Long Night", "Deep Breath"]},
]

MASTERIES = [
    # (branch a, branch b, inner?, name, effects, flags)
    (0, 1, True, "Drill-to-Hold Conveyor", {"cargo_cap": 0.15, "drill_speed": 0.05}, ("drill_to_hold",)),
    (0, 1, False, "Extraction Logistics Nexus", {"ship_capacity": 0.15, "drill_speed": 0.10}, ()),
    (1, 2, True, "Hybrid Transit Corridors", {"ship_speed": 0.15, "gate_stability": 0.10}, ()),
    (1, 2, False, "Wormhole Freight Charter", {"gate_throughput": 0.20, "fuel_cost": -0.15}, ()),
    (2, 3, True, "Alchemical Teleportation", {"gate_entropy": -0.10}, ("alchemical_teleport",)),
    (2, 3, False, "Transit Smelting", {"refine_speed": 0.20, "gate_stability": 0.10}, ()),
    (3, 4, True, "Auto-Smelter Drones", {"refine_speed": 0.15, "drone_yield": 0.10}, ("auto_smelt_drones",)),
    (3, 4, False, "Foundry Mind", {"ingot_value": 0.12, "drone_cap": 2}, ()),
    (4, 5, True, "Hazard-Hardened Swarms", {"hazard_resist": 0.10, "drone_yield": 0.05}, ("hardened_swarm",)),
    (4, 5, False, "Feral Swarm Doctrine", {"drone_yield": 0.20, "hull": 0.10}, ()),
    (5, 0, True, "Thermal Drill Synergy", {"heat_tolerance": 0.15}, ("thermal_synergy",)),
    (5, 0, False, "Tectonic Instinct", {"drill_speed": 0.12, "hazard_resist": 0.12}, ()),
]

RINGS = 17
GATEWAY_RADIUS = 110.0
RING0 = 150.0
RING_STEP = 64.0
SECTOR_HALF = math.radians(23.5)


def ring_radius(k: int) -> float:
    return RING0 + RING_STEP * k


class Node:
    __slots__ = ("id", "x", "y", "kind", "branch", "name", "effects", "flags", "neighbors", "ring", "cost", "key")

    def __init__(self, nid, x, y, kind, branch, name, effects=None, flags=(), ring=0, cost=1, key=None):
        self.id = nid
        self.x = x
        self.y = y
        self.kind = kind  # root | gateway | minor | notable | major | keystone | mastery
        self.branch = branch
        self.name = name
        self.effects = dict(effects or {})
        self.flags = tuple(flags)
        self.neighbors = []
        self.ring = ring
        self.cost = cost
        self.key = key

    def lines(self):
        return describe_effects(self.effects, self.flags)


class Tree:
    def __init__(self, title, currency):
        self.title = title
        self.currency = currency
        self.original_count = 0
        self.nodes = []
        self.edges = []
        self.root = 0
        self.by_key = {}

    def add(self, node):
        node.id = len(self.nodes)
        if node.key is None:
            node.key = node.id
        self.nodes.append(node)
        self.by_key[node.key] = node
        return node

    def link(self, a, b):
        if a is b or b.id in a.neighbors:
            return
        a.neighbors.append(b.id)
        b.neighbors.append(a.id)
        self.edges.append((a.id, b.id))

    def can_allocate(self, allocated, nid):
        if nid in allocated:
            return False
        node = self.nodes[nid]
        return any(n in allocated for n in node.neighbors)

    def can_refund(self, allocated, nid):
        """A node can be refunded if the remaining allocation stays connected to the root."""
        if nid not in allocated or nid == self.root:
            return False
        remaining = set(allocated)
        remaining.discard(nid)
        seen = {self.root}
        stack = [self.root]
        while stack:
            cur = stack.pop()
            for n in self.nodes[cur].neighbors:
                if n in remaining and n not in seen:
                    seen.add(n)
                    stack.append(n)
        return seen >= remaining

    def path_cost(self, allocated, nid):
        """Shortest number of unallocated nodes needed to reach nid (BFS)."""
        if nid in allocated:
            return 0
        from collections import deque
        dist = {n: 0 for n in allocated}
        q = deque(allocated)
        while q:
            cur = q.popleft()
            for n in self.nodes[cur].neighbors:
                if n not in dist:
                    dist[n] = dist[cur] + 1
                    if n == nid:
                        return dist[n]
                    q.append(n)
        return None


class _Rng:
    """Platform-stable helpers built only on Random.random()."""

    def __init__(self, seed):
        self.r = random.Random(seed)

    def random(self):
        return self.r.random()

    def uniform(self, a, b):
        return a + (b - a) * self.r.random()

    def randint(self, a, b):
        return a + int(self.r.random() * (b - a + 1)) if b > a else a

    def choice(self, seq):
        return seq[int(self.r.random() * len(seq)) % len(seq)]


def _polar(angle, radius):
    return math.cos(angle) * radius, math.sin(angle) * radius


def build_constellation(seed=79) -> Tree:
    rng = _Rng(seed)
    tree = Tree("THE CONSTELLATION OF THE CONTRACTOR", "Insight")
    root = tree.add(Node(0, 0.0, 0.0, "root", -1, "Earth Mechanics Certification",
                         {"drill_speed": 0.0}, ring=0, cost=0))
    root.effects = {}
    branch_rings = []  # per branch list of rings (list of node lists), ring 0 = [gateway]

    for b, br in enumerate(BRANCHES):
        base = math.radians(br["angle"])
        gx, gy = _polar(base, GATEWAY_RADIUS)
        gname, geff = br["gateway"]
        gate = tree.add(Node(0, gx, gy, "gateway", b, gname, geff, ring=0))
        tree.link(root, gate)
        rings = [[gate]]
        stat_pool = br["minors"]
        for k in range(1, RINGS + 1):
            n = 4 + k
            step = 2 * SECTOR_HALF / n
            ring = []
            for j in range(n):
                if k > 1 and rng.random() < 0.07 and n - (j - len(ring)) > 4:
                    continue  # voids give the web an organic look
                ang = base - SECTOR_HALF + (j + 0.5) * step + rng.uniform(-0.28, 0.28) * step
                rad = ring_radius(k) + rng.uniform(-11, 11)
                x, y = _polar(ang, rad)
                stat, amount, names = stat_pool[int(rng.random() * len(stat_pool)) % len(stat_pool)]
                node = tree.add(Node(0, x, y, "minor", b, rng.choice(names), {stat: amount}, ring=k))
                ring.append((ang, node))
            ring.sort(key=lambda t: t[0])
            prev = rings[-1]
            prev_angles = [math.atan2(p.y, p.x) for p in prev]
            for ang, node in ring:
                order = sorted(range(len(prev)), key=lambda i: abs(_angdiff(prev_angles[i], ang)))
                tree.link(node, prev[order[0]])
                if len(order) > 1 and rng.random() < 0.28:
                    tree.link(node, prev[order[1]])
            for i in range(len(ring) - 1):
                if rng.random() < 0.22:
                    tree.link(ring[i][1], ring[i + 1][1])
            rings.append([node for _, node in ring])
        branch_rings.append(rings)

        # majors: replace a minor at the given ring, avoiding the sector edges
        used = set()
        for ring_k, name, eff, flags in br["majors"]:
            cands = rings[ring_k]
            lo, hi = max(1, len(cands) // 4), max(2, len(cands) - len(cands) // 4)
            idx = lo + int(rng.random() * max(1, hi - lo))
            idx = min(idx, len(cands) - 1)
            node = cands[idx]
            tries = 0
            while (node.id in used or any(nb in used for nb in node.neighbors)) and tries < 10:
                idx = (idx + 1) % len(cands)
                node = cands[idx]
                tries += 1
            node.kind = "major"
            node.name = name
            node.effects = dict(eff)
            node.flags = tuple(flags)
            used.add(node.id)

        # keystones on outer rings, spread across the sector
        ks = br["keystones"]
        fracs = [0.22, 0.78] if len(ks) == 2 else [0.14, 0.5, 0.86]
        for (name, flag), frac in zip(ks, fracs):
            outer = rings[RINGS] if len(ks) == 2 else rings[RINGS - (0 if frac == 0.5 else 1)]
            target = base - SECTOR_HALF + frac * 2 * SECTOR_HALF
            node = min(outer, key=lambda nd: abs(_angdiff(math.atan2(nd.y, nd.x), target)))
            # push the keystone out a little so it reads as a terminus
            ang = math.atan2(node.y, node.x)
            rad = math.hypot(node.x, node.y) + 46
            ks_node = tree.add(Node(0, *_polar(ang, rad), "keystone", b, name, {}, (flag,), ring=RINGS + 1, cost=1))
            tree.link(ks_node, node)

        # notables: bundles of three minor-sized bonuses
        notable_names = list(br["notables"])
        for i, nname in enumerate(notable_names):
            ring_k = 3 + int((i + rng.random()) * (RINGS - 4) / len(notable_names))
            cands = [nd for nd in rings[ring_k] if nd.kind == "minor"]
            if not cands:
                continue
            node = rng.choice(cands)
            stat_a = stat_pool[int(rng.random() * len(stat_pool)) % len(stat_pool)]
            stat_b = stat_pool[int(rng.random() * len(stat_pool)) % len(stat_pool)]
            eff = {stat_a[0]: round(stat_a[1] * 2.5, 4)}
            eff[stat_b[0]] = round(eff.get(stat_b[0], 0) + stat_b[1] * 1.5, 4)
            node.kind = "notable"
            node.name = nname
            node.effects = eff

    # mastery bridges between neighbouring branches
    for a, b, inner, name, eff, flags in MASTERIES:
        ring_k = 6 if inner else 13
        ra, rb = branch_rings[a][ring_k], branch_rings[b][ring_k]
        ang_a = math.radians(BRANCHES[a]["angle"]) + SECTOR_HALF   # clockwise edge of branch a
        ang_b = math.radians(BRANCHES[b]["angle"]) - SECTOR_HALF   # counter-clockwise edge of b
        edge_a = min(ra, key=lambda nd: abs(_angdiff(math.atan2(nd.y, nd.x), ang_a)))
        edge_b = min(rb, key=lambda nd: abs(_angdiff(math.atan2(nd.y, nd.x), ang_b)))
        mid = math.radians(BRANCHES[a]["angle"] + 30)
        x, y = _polar(mid, ring_radius(ring_k) + 6)
        m = tree.add(Node(0, x, y, "mastery", -1, name, eff, flags, ring=ring_k))
        tree.link(m, edge_a)
        tree.link(m, edge_b)

    tree.original_count = len(tree.nodes)
    _build_expanse(tree, branch_rings, seed)
    return tree


# --------------------------------------------------------------------------------------
# THE OUTER EXPANSE (appended after the original nodes so their ids never change)
# --------------------------------------------------------------------------------------
EXPANSE_R0 = 1340.0
EXPANSE_STEP = 64.0
EXPANSE_COUNTS = [[14, 15, 16, 18, 19]] * 4 + [[14, 15, 17, 18, 19]] * 2
UNIQUES_PER_RING = [4, 5, 5, 5, 5]


def _build_expanse(tree, branch_rings, seed):
    rng = _Rng(seed * 7919 + 17)
    expanse = []
    for b, br in enumerate(BRANCHES):
        base = math.radians(br["angle"])
        pool = EXPANSE_MINORS[br["key"]]
        prev = branch_rings[b][RINGS]
        rings = []
        for k, n in enumerate(EXPANSE_COUNTS[b]):
            step = 2 * SECTOR_HALF / n
            ring = []
            for j in range(n):
                ang = base - SECTOR_HALF + (j + 0.5) * step + rng.uniform(-0.25, 0.25) * step
                rad = EXPANSE_R0 + EXPANSE_STEP * k + rng.uniform(-9, 9)
                stat, amount, names = pool[int(rng.random() * len(pool)) % len(pool)]
                node = tree.add(Node(0, *_polar(ang, rad), "minor", b, rng.choice(names), {stat: amount},
                                     ring=RINGS + 2 + k))
                ring.append((ang, node))
            ring.sort(key=lambda t: t[0])
            prev_angles = [math.atan2(p.y, p.x) for p in prev]
            for ang, node in ring:
                order = sorted(range(len(prev)), key=lambda i: abs(_angdiff(prev_angles[i], ang)))
                tree.link(node, prev[order[0]])
                if len(order) > 1 and rng.random() < 0.28:
                    tree.link(node, prev[order[1]])
            for i in range(len(ring) - 1):
                if rng.random() < 0.22:
                    tree.link(ring[i][1], ring[i + 1][1])
            prev = [node for _, node in ring]
            rings.append(prev)
        # hand-authored uniques, spread evenly across each ring
        uniques = iter(UNIQUES[br["key"]])
        for k, count in enumerate(UNIQUES_PER_RING):
            ring = rings[k]
            for i in range(count):
                node = ring[min(len(ring) - 1, int((i + 0.5) * len(ring) / count))]
                name, eff, flags = next(uniques)
                node.kind = "unique"
                node.name = name
                node.effects = dict(eff)
                node.flags = tuple(flags)
        expanse.append(rings)
    # cross-branch Paragons on the middle Expanse ring
    for a, b, name, eff in PARAGONS:
        ra, rb = expanse[a][2], expanse[b][2]
        ang_a = math.radians(BRANCHES[a]["angle"]) + SECTOR_HALF
        ang_b = math.radians(BRANCHES[b]["angle"]) - SECTOR_HALF
        edge_a = min(ra, key=lambda nd: abs(_angdiff(math.atan2(nd.y, nd.x), ang_a)))
        edge_b = min(rb, key=lambda nd: abs(_angdiff(math.atan2(nd.y, nd.x), ang_b)))
        x, y = _polar(math.radians(BRANCHES[a]["angle"] + 30), EXPANSE_R0 + EXPANSE_STEP * 2 + 6)
        p = tree.add(Node(0, x, y, "unique", -1, name, eff, (), ring=RINGS + 4))
        tree.link(p, edge_a)
        tree.link(p, edge_b)


def _angdiff(a, b):
    d = (a - b + math.pi) % (2 * math.pi) - math.pi
    return d


# --------------------------------------------------------------------------------------
# Meta-Constellation (bought with Dark Matter Cores after an Earth Rebirth)
# --------------------------------------------------------------------------------------
META_NODES = [
    # key, name, angle deg, radius, cost, effects, flags, parent key
    ("core", "Frequency Core Matrix", 0, 0, 0, {}, (), None),
    ("seed1", "Seed Capital I", -90, 120, 1, {"start_credits": 5000}, (), "core"),
    ("seed2", "Seed Capital II", -90, 220, 2, {"start_credits": 20000}, (), "seed1"),
    ("seed3", "Seed Capital III", -90, 320, 4, {"start_credits": 60000}, (), "seed2"),
    ("bank", "Quantum Bank", -70, 400, 5, {}, ("meta:bank",), "seed3"),
    ("fleet1", "Inherited Fleet I", -30, 120, 1, {}, ("meta:ship",), "core"),
    ("fleet2", "Inherited Fleet II", -30, 220, 2, {}, ("meta:ship2",), "fleet1"),
    ("routes", "Pre-Licensed Routes", -45, 300, 2, {}, ("meta:routes",), "fleet2"),
    ("deep_routes", "Deep Licences", -45, 400, 4, {}, ("meta:deeproutes",), "routes"),
    ("gate", "Gate Inheritance", -15, 330, 5, {}, ("meta:gate",), "fleet2"),
    ("drones1", "Initial Drone Fleet I", 30, 120, 1, {}, ("meta:drones",), "core"),
    ("drones2", "Initial Drone Fleet II", 30, 220, 2, {"drone_cap": 3}, ("meta:drones2",), "drones1"),
    ("swarm", "Infinite Swarm Protocol", 30, 320, 4, {"drone_cap": 6, "drone_yield": 0.25}, (), "drones2"),
    ("drill1", "Baseline Overclock I", 90, 120, 1, {"drill_speed": 0.10}, (), "core"),
    ("drill2", "Baseline Overclock II", 90, 220, 2, {"drill_speed": 0.15}, (), "drill1"),
    ("drill3", "Baseline Overclock III", 90, 320, 3, {"drill_speed": 0.25}, (), "drill2"),
    ("veteran", "Veteran Rig", 110, 400, 4, {}, ("meta:veteran",), "drill3"),
    ("ore1", "Hyper-Dense Ore Spawning I", 150, 120, 1, {"ore_richness": 0.20}, (), "core"),
    ("ore2", "Hyper-Dense Ore Spawning II", 150, 220, 3, {"ore_richness": 0.30}, (), "ore1"),
    ("hazard", "Hazard Memory", 170, 310, 2, {"hazard_resist": 0.15, "hull": 0.10}, (), "ore2"),
    ("insight1", "Insight Resonance I", -150, 120, 1, {"insight_gain": 0.15}, (), "core"),
    ("insight2", "Insight Resonance II", -150, 220, 2, {"insight_gain": 0.25}, (), "insight1"),
    ("market", "Market Memory", -170, 310, 2, {"market_price": 0.10, "contract_payout": 0.10}, (), "insight2"),
    ("prestige", "Contract Prestige", -130, 320, 3, {"contract_slots": 1, "contract_payout": 0.15}, (), "insight2"),
    # --- outer band -------------------------------------------------------------------------
    ("bank2", "Quantum Bank II", -78, 510, 6, {}, ("meta:bank2",), "bank"),
    ("insight_seed", "Insight Inheritance", -100, 425, 3, {}, ("meta:insight5",), "seed3"),
    ("cores1", "Core Resonance", -96, 530, 4, {}, ("meta:cores2",), "insight_seed"),
    ("cores2", "Long Cycle", -104, 635, 7, {}, ("meta:coresx",), "cores1"),
    ("xeno_route", "Charter Licences", -52, 505, 5, {}, ("meta:xenoroute",), "deep_routes"),
    ("mag_route", "Magnetar Clearance", -54, 615, 8, {}, ("meta:magroute",), "xeno_route"),
    ("fleetkit", "Seasoned Hauler", -30, 425, 3, {}, ("meta:fleetkit",), "fleet2"),
    ("freight_card", "Freight Union Card", -30, 535, 3, {"fuel_cost": -0.20, "ship_cost": -0.20}, (), "fleetkit"),
    ("gatewright", "Gatewright's Oath", -12, 445, 4, {"gate_stability": 0.15, "gate_throughput": 0.15}, (),
     "gate"),
    ("kinetic_legacy", "Kinetic Legacy", -8, 560, 4, {"driver_rate": 0.25, "driver_accuracy": 0.20}, (),
     "gatewright"),
    ("hangar", "Hangar Legacy", 16, 425, 3, {"drone_hopper": 1}, (), "swarm"),
    ("swarm_memory", "Swarm Memory", 20, 535, 4, {"drone_power": 0.30, "drone_speed": 0.15}, (), "hangar"),
    ("blueprints", "Outpost Blueprints", 52, 330, 2, {"build_discount": 0.20}, (), "drones2"),
    ("prefab_battery", "Prefab Battery Station", 50, 440, 3, {}, ("meta:battery",), "blueprints"),
    ("prefab_refinery", "Prefab Outpost Refinery", 46, 550, 4, {}, ("meta:refinery",), "prefab_battery"),
    ("habits", "Old Contractor's Habits", 74, 430, 2, {"cool_power": 0.25, "cool_cd": 0.20}, (), "drill3"),
    ("deep_memory", "Deep Memory", 93, 445, 3, {"deep_drill": 0.05}, (), "drill3"),
    ("veteran2", "Field Promotion", 112, 520, 6, {}, ("meta:veteran2",), "veteran"),
    ("starterkit", "Scanner Inheritance", 127, 475, 2, {}, ("meta:starterkit",), "veteran"),
    ("gearkit", "Cold Start Protocol", 143, 425, 3, {}, ("meta:gearkit",), "hazard"),
    ("armour", "Armoured Legacy", 160, 430, 3, {"hull": 0.20, "fall_resist": 0.30}, (), "hazard"),
    ("tireless", "Tireless Rig", 176, 445, 3, {"energy_cap": 0.20, "energy_regen": 0.5}, (), "armour"),
    ("ferro_pact", "Ferro Pact", -168, 425, 2, {"value@iron": 0.30, "value@titanium": 0.20}, (), "market"),
    ("exotic_futures", "Exotic Futures", -170, 535, 4,
     {"value@chrono": 0.20, "value@darkmatter": 0.20, "value@neutronium": 0.20}, (), "ferro_pact"),
    ("board_memory", "Board Memory", -134, 430, 3, {"contract_slots": 1, "board_refresh": -0.50}, (), "prestige"),
    ("brokers_favour", "Broker's Favour", -128, 545, 5, {}, ("ks:shadowbroker",), "board_memory"),
    ("lore_echo", "Echo of 78", -150, 330, 2, {"insight_gain": 0.10, "log_insight": 1}, (), "insight2"),
    ("refinery_legacy", "Refinery Legacy", -151, 445, 3, {"refine_lines": 1, "refine_speed": 0.20}, (),
     "lore_echo"),
    ("projects", "Earth Remembers", -112, 330, 4, {}, ("meta:projects",), "prestige"),
    # --- the long jump & the second sky -----------------------------------------------------
    ("andro_charts", "Andromeda Star Charts", -60, 720, 6, {}, ("meta:gal_andromeda",), "mag_route"),
    ("cygnus_charts", "Cygnus Star Charts", -66, 820, 8, {}, ("meta:gal_cygnus",), "andro_charts"),
    ("magellan_charts", "Magellan Star Charts", -72, 920, 10, {}, ("meta:gal_magellan",), "cygnus_charts"),
    ("cartographer", "Cartographer's Guild", -48, 760, 5, {"jump_discount": 0.25}, (), "andro_charts"),
    ("second_sky", "Second Sky Charter", -80, 1020, 12, {}, ("meta:aurelian",), "magellan_charts"),
    ("fold_drive_bp", "Fold Drive Blueprints", -30, 660, 8, {}, ("meta:folddrive",), "freight_card"),
    ("courier_pact", "Long-Haul Pact", -22, 760, 6, {"fold_speed": 0.25}, (), "fold_drive_bp"),
    ("fold_cores", "Fold Resonance", -96, 760, 8, {}, ("meta:foldcores",), "cores2"),
    ("acid_legacy", "Acid-Proof Legacy", 140, 540, 4, {}, ("meta:acidkit",), "gearkit"),
    ("ion_legacy", "Storm-Chaser Legacy", 138, 650, 5, {}, ("meta:ionkit",), "acid_legacy"),
    ("lattice_inherit", "Lattice Inheritance", 136, 760, 8, {}, ("meta:latticekit",), "ion_legacy"),
    ("fold_hardening", "Fold Hardening", 165, 560, 6, {"fold_hazard": -0.25, "hull": 0.10}, (), "armour"),
    ("xeno_geology1", "Xeno-Geology I", 95, 560, 5, {"fold_drill": 0.20}, (), "deep_memory"),
    ("xeno_geology2", "Xeno-Geology II", 95, 680, 8, {"fold_drill": 0.30, "galaxy_richness": 0.10}, (),
     "xeno_geology1"),
    ("wider_galaxies", "Wider Galaxies", 150, 330, 4, {"galaxy_richness": 0.20}, (), "ore2"),
    ("drift_futures", "Drift Futures", -172, 645, 5,
     {"value@prism": 0.25, "value@spark": 0.25, "value@levitite": 0.25, "value@repulsite": 0.25}, (),
     "exotic_futures"),
    ("verdant_futures", "Verdant Futures", -174, 755, 6, {"value@bloom": 0.30, "value@jade": 0.30}, (),
     "drift_futures"),
    ("crown_futures", "Crown Futures", -176, 865, 9,
     {"value@crownsteel": 0.20, "value@starheart": 0.20, "value@phoenix": 0.20}, (), "verdant_futures"),
    ("concord_amb", "Concord Ambassador", -140, 650, 6, {"concord_price": 0.20, "payout@concord": 0.20}, (),
     "brokers_favour"),
    ("xeno_appraiser", "Xeno Appraiser", -155, 700, 6, {"xeno_price": 0.20}, (), "concord_amb"),
]

META_FLAG_TEXT = {
    "meta:bank": "Keep 10% of your credits through each Earth Rebirth",
    "meta:ship": "Start each cycle with +1 freighter",
    "meta:ship2": "Start each cycle with +1 freighter and Ion Drives",
    "meta:routes": "Start each cycle with Mars and Ceres Field licensed",
    "meta:deeproutes": "Start each cycle with Europa and Io licensed",
    "meta:gate": "Start each cycle with an Aether Gate on Luna",
    "meta:drones": "Start each cycle with 3 mining drones (Drone Bay pre-licensed)",
    "meta:drones2": "Start each cycle with 3 more mining drones",
    "meta:veteran": "Start each cycle with every rig upgrade at level 1",
    "meta:bank2": "Keep 25% of your credits through each Earth Rebirth",
    "meta:insight5": "Start each cycle with +5 Insight",
    "meta:cores2": "+2 Dark Matter Cores from every Earth Rebirth",
    "meta:coresx": "+25% Dark Matter Cores from every Earth Rebirth",
    "meta:xenoroute": "Start each cycle with Xeno-7 licensed",
    "meta:magroute": "Start each cycle with Magnetar Core licensed",
    "meta:fleetkit": "Start each cycle with expanded cargo bays and ceramic heat tiles",
    "meta:battery": "Start each cycle with a Battery Station on Luna",
    "meta:refinery": "Start each cycle with an Outpost Refinery on Luna",
    "meta:veteran2": "Start each cycle with the Drill Assembly and Thrusters at level 2",
    "meta:starterkit": "Start each cycle with the Deep Scanner and a Percussion Drill Head",
    "meta:gearkit": "Start each cycle with Thermal Shielding and Pressure Plating",
    "meta:projects": "Earth megaprojects need 15% fewer ingots",
    "meta:gal_andromeda": "Start each cycle holding the Andromeda Drift jump licence",
    "meta:gal_cygnus": "Start each cycle holding the Cygnus Tangle jump licence",
    "meta:gal_magellan": "Start each cycle holding the Magellan Wells jump licence",
    "meta:aurelian": "Once the Fold is open, start each cycle with all four Aurelian Cluster worlds licensed",
    "meta:folddrive": "Start each cycle with Fold Drives on the freighter fleet",
    "meta:foldcores": "+3 Dark Matter Cores from every Earth Rebirth once the Fold is open",
    "meta:acidkit": "Start each cycle with the Acid-Lined Bit and the Acid Canopy",
    "meta:ionkit": "Start each cycle with Ion Shielding",
    "meta:latticekit": "Start each cycle with the Concord Lattice Bit (cuts Crownsteel)",
}
FLAG_TEXT.update(META_FLAG_TEXT)


def build_meta() -> Tree:
    tree = Tree("META-CONSTELLATION", "Dark Matter Cores")
    by_key = {}
    for key, name, ang, rad, cost, eff, flags, parent in META_NODES:
        x, y = _polar(math.radians(ang), rad)
        kind = "root" if parent is None else ("keystone" if cost >= 4 else ("major" if cost >= 2 else "minor"))
        node = tree.add(Node(0, x, y, kind, -1, name, eff, flags, cost=cost, key=key))
        by_key[key] = node
        if parent:
            tree.link(node, by_key[parent])
    return tree


_TREE = None
_META = None


def get_tree() -> Tree:
    global _TREE
    if _TREE is None:
        _TREE = build_constellation()
    return _TREE


def get_meta() -> Tree:
    global _META
    if _META is None:
        _META = build_meta()
    return _META


def node_color(node) -> tuple:
    if node.branch >= 0:
        return BRANCHES[node.branch]["color"]
    if node.kind == "mastery":
        return (240, 240, 255)
    return C.WHITE
