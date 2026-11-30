"""Workshop catalogue: rig upgrades, gear, fleet tech, relics and Earth megaprojects.

Material costs are always paid in refined ingots from the Earth Vault.
"""

# --- Rig upgrades (levelled) -------------------------------------------------
RIG_UPGRADES = {
    "drill": {
        "name": "Drill Assembly",
        "levels": ["Rotary Bit Mk.I", "Carbide Auger Mk.II", "Plasma Lance Mk.III", "Laser Splitter Mk.IV",
                   "Resonant Bore Mk.V", "Singularity Drill Mk.VI", "Prism Lance Mk.VII", "Crown Auger Mk.VIII"],
        "values": [1.0, 1.45, 2.0, 2.8, 3.8, 5.2, 7.0, 9.6],
        "unit": "x drill power",
        "costs": [None, (700, {"iron": 6}), (3200, {"iron": 10, "titanium": 8}),
                  (11000, {"titanium": 14, "pyro": 12}), (38000, {"graviton": 12, "cryo": 10}),
                  (120000, {"chrono": 10, "neutronium": 3}),
                  (450000, {"prism": 25, "spark": 15}), (4000000, {"skyiron": 60, "sunstone": 10})],
    },
    "hull": {
        "name": "Hull Plating",
        "levels": ["Sheet Steel", "Ferrite Ribbing", "Titanium-V Shell", "Pyro-Ceramic Armour",
                   "Graviton Lattice", "Neutronium Weave", "Living Lattice Hull", "Crownsteel Bulwark"],
        "values": [100, 150, 220, 320, 460, 660, 900, 1250],
        "unit": "hull",
        "costs": [None, (500, {"iron": 5}), (2400, {"titanium": 8}), (9000, {"titanium": 12, "pyro": 8}),
                  (30000, {"graviton": 10, "biomerc": 4}), (100000, {"neutronium": 2, "darkmatter": 6}),
                  (400000, {"jade": 20, "repulsite": 10}), (3500000, {"skyiron": 50, "choir": 10})],
    },
    "energy": {
        "name": "Energy Cells",
        "levels": ["Lead-Acid Stack", "Silicon Cells", "Fusion Micro-Cell", "Bio-Mercurite Battery",
                   "Aether Capacitor", "Zero-Point Core", "Lift-Cell Bank", "Solar Heart Core"],
        "values": [100, 150, 220, 320, 460, 660, 900, 1250],
        "unit": "energy",
        "costs": [None, (450, {"silicon": 6}), (2200, {"silicon": 10, "iron": 6}), (8500, {"biomerc": 3, "pyro": 8}),
                  (28000, {"cryo": 8, "biomerc": 6}), (95000, {"darkmatter": 6, "chrono": 6}),
                  (380000, {"levitite": 10, "bloom": 20}), (3500000, {"glasssalt": 60, "sunstone": 8})],
    },
    "cargo": {
        "name": "Cargo Bay",
        "levels": ["Skid Hopper", "Riveted Bins", "Compression Hold", "Sorting Hold", "Graviton Hold",
                   "Pocket-Space Hold", "Levitite Hold", "Umbral Pocket Hold"],
        "values": [12, 18, 26, 36, 50, 70, 95, 130],
        "unit": "slots",
        "costs": [None, (400, {"iron": 4}), (1900, {"iron": 8, "silicon": 6}), (7500, {"titanium": 10}),
                  (26000, {"graviton": 12}), (90000, {"graviton": 20, "chrono": 6}),
                  (350000, {"levitite": 15}), (3000000, {"skyiron": 40, "umbral": 4})],
    },
    "thrusters": {
        "name": "Thrusters",
        "levels": ["Cold-Gas Jets", "Chemical Boosters", "Pyro Nozzles", "Ion Lifters", "Fusion Lifters",
                   "Graviton Drive", "Repulsor Lifters", "Night-Glass Drive"],
        "values": [1.0, 1.25, 1.55, 1.9, 2.35, 2.9, 3.6, 4.5],
        "unit": "x thrust",
        "costs": [None, (500, {"iron": 5}), (2600, {"pyro": 6}), (9500, {"pyro": 10, "titanium": 8}),
                  (32000, {"cryo": 8, "graviton": 8}), (110000, {"graviton": 24, "neutronium": 2}),
                  (420000, {"repulsite": 15, "levitite": 10}), (3800000, {"glasssalt": 40, "nightglass": 4})],
    },
    "coolant": {
        "name": "Coolant System",
        "levels": ["Radiator Fins", "Water Loop", "Pulsed Laser Cooling", "Cryo Jacket", "Superconductor Loop",
                   "Entropy Sink", "Bloom Radiators", "Phoenix Sink"],
        "values": [1.0, 1.3, 1.7, 2.2, 2.8, 3.6, 4.5, 5.6],
        "unit": "x cooling",
        "costs": [None, (450, {"ice": 6}), (2000, {"ice": 10, "silicon": 6}), (8000, {"cryo": 2, "ice": 14}),
                  (27000, {"cryo": 10}), (90000, {"cryo": 18, "darkmatter": 4}),
                  (380000, {"bloom": 15, "jade": 10}), (3500000, {"glasssalt": 50, "phoenix": 3})],
    },
}
RIG_ORDER = ["drill", "hull", "energy", "cargo", "thrusters", "coolant"]

# weight limit scales with the thruster level
WEIGHT_LIMIT = [60, 90, 140, 230, 380, 640, 1000, 1600]


# --- Gear (one-off, some require a Constellation licence) ------------------------
GEAR = {
    "scanner": {"name": "Deep Scanner", "license": None, "cost": (900, {"silicon": 4}),
                "desc": "[F] sonar ping marks ore within 14 tiles."},
    "percussion": {"name": "Percussion Drill Head", "license": "lic:percussion", "cost": (1500, {"iron": 8}),
                   "desc": "Mines Lunar Titanium-V at full speed, no ricochet."},
    "thermal": {"name": "Thermal Shielding", "license": "lic:thermal", "cost": (6000, {"pyro": 10}),
                "desc": "Lava contact damage -75%, ignore hot ambient temperatures."},
    "anchor": {"name": "Heavy Anchor Hydraulics", "license": "lic:anchor", "cost": (5000, {"titanium": 10}),
               "desc": "Auto-anchors while drilling; resists time storms."},
    "pressure": {"name": "Pressure Plating", "license": "lic:pressure", "cost": (9000, {"titanium": 16}),
                 "desc": "Immune to Europa's sub-ice pressure damage."},
    "preheater": {"name": "Thermal Pre-Heater", "license": "lic:preheater", "cost": (9000, {"pyro": 12}),
                  "desc": "Cryo-Aetherite and deep cold no longer slow the drill."},
    "containment": {"name": "Magnetic Containment Field", "license": "lic:containment",
                    "cost": (12000, {"titanium": 12, "silicon": 10}),
                    "desc": "Traps Bio-Mercurite so it cannot flee the drill."},
    "phase_anchor": {"name": "Phase-Anchor Drill", "license": "lic:phase", "cost": (30000, {"graviton": 16}),
                     "desc": "Freezes Chrono-Ferrite in time while you drill it."},
    "radiation": {"name": "Radiation Hardening Suite", "license": "lic:radiation",
                  "cost": (50000, {"cryo": 12, "titanium": 20}),
                  "desc": "Immune to Magnetar Core radiation."},
    "acid_bit": {"name": "Acid-Lined Bit", "license": None, "cost": (250000, {"titanium": 30, "bloom": 10}),
                 "desc": "Caustic Jade no longer eats the hull while drilled."},
    "acid_canopy": {"name": "Acid Canopy", "license": None, "cost": (300000, {"jade": 15, "titanium": 20}),
                    "desc": "Immune to acid rain on Cygnus worlds and beyond."},
    "ion_shield": {"name": "Ion Shielding", "license": None, "cost": (220000, {"prism": 12, "silicon": 40}),
                   "desc": "Ion storms no longer drain energy or blind scanners."},
    "lattice_bit": {"name": "Concord Lattice Bit", "license": None, "cost": (6000000, {"skyiron": 80, "choir": 20}),
                    "desc": "The only bit that bites Crownsteel at full speed."},
}
GEAR_ORDER = ["scanner", "percussion", "thermal", "anchor", "pressure", "preheater", "containment",
              "phase_anchor", "radiation", "ion_shield", "acid_bit", "acid_canopy", "lattice_bit"]


# --- Fleet ----------------------------------------------------------------------
ENGINES = [
    {"name": "Chemical", "speed": 1.0, "fuel": 1.0, "license": None, "cost": None},
    {"name": "Ion", "speed": 1.6, "fuel": 0.8, "license": "lic:ion", "cost": (6000, {"silicon": 12})},
    {"name": "Fusion", "speed": 2.6, "fuel": 0.6, "license": "lic:fusion", "cost": (25000, {"pyro": 15, "ice": 20})},
    {"name": "Antimatter", "speed": 4.0, "fuel": 0.45, "license": "lic:antimatter",
     "cost": (90000, {"darkmatter": 6, "cryo": 10})},
    {"name": "Fold", "speed": 7.0, "fuel": 0.35, "license": None,
     "cost": (900000, {"levitite": 20, "prism": 20, "spark": 10})},
]
FOLD_DRIVE = 4   # engine index required to fly freight in the Second Sky
BAYS = [
    {"cap": 80, "cost": None},
    {"cap": 130, "cost": (1800, {"iron": 10})},
    {"cap": 200, "cost": (6000, {"titanium": 12})},
    {"cap": 320, "cost": (18000, {"titanium": 20, "graviton": 6})},
    {"cap": 500, "cost": (50000, {"graviton": 18})},
    {"cap": 800, "cost": (140000, {"graviton": 30, "neutronium": 2})},
]
SHIELDS = [
    {"name": "Bare Hull", "loss": 0.12, "cost": None},
    {"name": "Ceramic Tiles", "loss": 0.07, "cost": (1500, {"silicon": 6})},
    {"name": "Pyro Heat-Shield", "loss": 0.03, "cost": (7000, {"pyro": 12})},
    {"name": "Superconducting Shield", "loss": 0.0, "cost": (26000, {"cryo": 8})},
]
FLEET_GEAR = {
    "autopilot": {"name": "Autopilot AI", "license": "lic:autopilot", "cost": (2500, {"silicon": 6}),
                  "desc": "Idle freighters auto-dispatch to depots on automated schedules."},
    "turrets": {"name": "Defense Turrets", "license": "lic:turrets", "cost": (8000, {"iron": 12, "titanium": 6}),
                "desc": "Fleet ignores space-debris and pirate cargo losses."},
}
SHIP_NAMES = ["HX-01 Mule", "HX-02 Pack Ox", "HX-03 Long Haul", "HX-04 Tortoise", "HX-05 Ferrous Dawn",
              "HX-06 Big Bertha", "HX-07 Ceres Belle", "HX-08 Night Freight", "HX-09 Ironside", "HX-10 Bulk Star",
              "HX-11 Hauler Prime", "HX-12 Last Barge"]
MAX_SHIPS = 12


def ship_cost(n_owned: int) -> int:
    return int(1800 * (1.7 ** max(0, n_owned - 1)))


def drone_cost(n_owned: int) -> int:
    return int(1200 * (1.22 ** n_owned))


MASS_DRIVER_COST = (20000, {"titanium": 25, "iron": 20})
GATE_COST = (60000, {"cryo": 20, "graviton": 20, "titanium": 15})
GATE_LEVELS = [0, 3.0, 8.0, 18.0, 40.0]           # weight units / second
GATE_STRAIN = [0, 10.0, 35.0, 65.0, 92.0]         # stability equilibrium loss
DRIVER_RATE = 2.2                                  # weight units / second

# --- Stranded-contractor safety net -----------------------------------------------------
FUEL_ADVANCE_FEE = 0.15        # Earth Command fronts missing fuel money for a 15% fee...
DEBT_REPAY_SHARE = 0.5         # ...and keeps half of every later payment until it is repaid
ON_SITE_SALE_RATE = 0.4        # a local salvage broker buys depot cargo for 40% of market price

# --- Relics (black-market rewards) ---------------------------------------------------
RELICS = {
    "halo_lens": ("Fractured Halo Lens", {"drill_speed": 0.12}),
    "ceres_compass": ("Pilot's Compass of Ceres", {"ship_speed": 0.12}),
    "obsidian_glass": ("Obsidian Hourglass", {"refine_speed": 0.2}),
    "signal_shard": ("SIGNAL-79 Memory Shard", {"insight_gain": 0.15}),
    "broker_ledger": ("Broker's Black Ledger", {"contract_payout": 0.15}),
    "void_seed": ("Void Seed", {"rare_yield": 0.1}),
    "mercury_heart": ("Mercurial Heart", {"drone_yield": 0.2}),
    "aether_bell": ("Aether Bell", {"gate_stability": 0.15}),
    "titan_rivet": ("Titan's Last Rivet", {"hull": 0.15}),
    "solar_coal": ("Ember of Old Sol", {"heat_tolerance": 0.2}),
    "atlas_strap": ("Atlas Cargo Strap", {"cargo_cap": 0.15, "weight_limit": 0.15}),
    "market_idol": ("Gilded Market Idol", {"market_price": 0.1}),
    # lore relics: awarded for completing a narrative thread, never sold on the black market
    "black_box_78": ("Contractor 78's Black Box", {"rare_yield": 0.08, "hull": 0.10}),
    "varga_codex": ("Varga's Aether Codex", {"gate_stability": 0.15, "gate_entropy": -0.15}),
    "signal_key": ("SIGNAL-79 Handshake Key", {"insight_gain": 0.20, "contract_payout": 0.10}),
    "jump_compass": ("Quist's Jump Compass", {"jump_discount": 0.15, "galaxy_richness": 0.08}),
    "fold_lens": ("Contractor 31's Fold Lens", {"fold_drill": 0.15, "fold_hazard": -0.15}),
    "concord_seal": ("Seal of the Concord", {"concord_price": 0.15, "xeno_price": 0.10}),
}
LORE_RELICS = {"black_box_78", "varga_codex", "signal_key", "jump_compass", "fold_lens", "concord_seal"}

# --- Earth megaprojects (each worth 20% Earth recovery) ---------------------------------
MEGAPROJECTS = [
    {"key": "recycling_ring", "name": "Orbital Recycling Ring",
     "desc": "Re-open the scrap orbitals so Earth can feed its own foundries.",
     "needs": {"iron": 60, "silicon": 40, "ice": 30}, "credits": 8000},
    {"key": "lunar_shield", "name": "Lunar Shield Grid",
     "desc": "Titanium-V and Pyro shield arrays to stop the debris rain over the megacities.",
     "needs": {"titanium": 90, "pyro": 50, "silicon": 40}, "credits": 25000},
    {"key": "city_delta", "name": "Orbital City Delta",
     "desc": "A habitat ring for ten million refugees from the dust belts.",
     "needs": {"titanium": 200, "graviton": 70, "iron": 150}, "credits": 70000},
    {"key": "reclamation_spire", "name": "Atmospheric Reclamation Spire",
     "desc": "Superconducting scrubbers to pull the ash out of the sky.",
     "needs": {"cryo": 70, "biomerc": 50, "pyro": 80}, "credits": 160000},
    {"key": "central_gateway", "name": "Earth Central Gateway",
     "desc": "The hub of the Aether network. When it opens, Earth is whole again.",
     "needs": {"chrono": 40, "darkmatter": 25, "neutronium": 6}, "credits": 400000},
]


# --- Surface outposts (placed on the terrain from the rig's build mode [B]) -------------------
STRUCTURES = {
    "refinery": {"name": "Outpost Refinery", "w": 3, "h": 2, "max": 2, "license": None,
                 "cost": (15000, {"titanium": 15, "iron": 10}),
                 "desc": "Smelts raw ore in this world's depot into ingots on-site, so it ships home refined."},
    "driver": {"name": "Mass-Driver Cannon", "w": 2, "h": 4, "max": 3, "license": "lic:mass_driver",
               "cost": MASS_DRIVER_COST,
               "desc": "Fires depot cargo to Earth in kinetic pods: 2.2 t/s per cannon, zero fuel."},
    "battery": {"name": "Battery Station", "w": 2, "h": 2, "max": 3, "license": None,
                "cost": (6000, {"silicon": 12, "iron": 6}),
                "desc": "Recharges the rig in range, powers outpost refineries (+50%) and steadies gates."},
    "gate": {"name": "Aether Gate Ring", "w": 4, "h": 4, "max": 1, "license": "lic:gate",
             "cost": GATE_COST,
             "desc": "Instant transfer to Earth Central. Throughput trades against stability."},
}
STRUCT_ORDER = ["refinery", "driver", "battery", "gate"]
BATTERY_RANGE = 3.5          # tiles
BATTERY_CHARGE = 14.0        # energy / second
BATTERY_GATE_BONUS = 12.0    # stability equilibrium points per battery (max 2 count)
OUTPOST_REFINE_SLOWDOWN = 2.0
