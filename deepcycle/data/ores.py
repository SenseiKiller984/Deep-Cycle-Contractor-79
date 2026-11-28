"""The Custom Ore & Exotic Material Catalogue."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ore:
    key: str
    name: str
    tier: int
    base: tuple          # host-rock tint used by the tile renderer
    color: tuple         # main crystal / nodule colour
    accent: tuple        # highlight colour
    glow: bool
    style: str           # tile art style
    hardness: float      # seconds to drill at drill power 1.0
    weight: float        # cargo weight per unit (graviton is negative!)
    value: int           # base credits per raw unit
    insight: float       # insight progress per unit mined
    mechanic: str = ""
    heat: float = 0.0    # heat per second while drilling
    ingot: str = ""      # refined product name ("" = cannot refine)
    visual: str = ""
    hazard: str = ""
    application: str = ""
    salvage: bool = False


ORES = [
    Ore("iron", "Ferrite Ore", 1, (86, 70, 62), (196, 128, 92), (236, 170, 128), False, "nodule",
        0.75, 2.0, 12, 0.03, ingot="Ferrite Ingot",
        visual="Rust-banded nodules packed in grey regolith.",
        hazard="None. The bread-and-butter ore of every contractor.",
        application="Ferrite Ingots: hull frames, rail track, freighter skeletons."),
    Ore("silicon", "Silicon Crystal", 1, (80, 82, 92), (176, 188, 210), (236, 244, 255), False, "crystal",
        0.7, 1.0, 10, 0.03, ingot="Silicon Wafer",
        visual="Pale glassy prisms that catch the headlamp.",
        hazard="None.",
        application="Silicon Wafers: solar arrays, CRT terminals, drone logic boards."),
    Ore("ice", "Water Ice", 1, (70, 86, 100), (168, 220, 255), (240, 250, 255), False, "ice",
        0.45, 1.0, 7, 0.02, mechanic="chill", heat=-18.0, ingot="Purified Water Cell",
        visual="Blue-white frozen lenses inside the crust.",
        hazard="Drilling ice actively cools the rig.",
        application="Purified Water Cells: life support, reaction mass, Earth reservoirs."),
    Ore("titanium", "Lunar Titanium-V", 1, (52, 54, 60), (40, 42, 48), (130, 140, 160), False, "plate",
        1.2, 3.0, 40, 0.05, mechanic="hard", ingot="Titanium-V Plate",
        visual="Matte-black crystalline metal embedded in basalt regolith.",
        hazard="HARDNESS MULTIPLIER: standard drills ricochet. Requires a Percussion Drill Head.",
        application="Structural hulls for medium freighters and cargo bay expansions."),
    Ore("pyro", "Pyro-Silicate", 1, (60, 30, 30), (210, 40, 30), (255, 140, 50), True, "vein",
        0.95, 2.0, 55, 0.05, mechanic="thermal", heat=44.0, ingot="Pyro Heat-Shield Tile",
        visual="Glowing crimson obsidian with bubbling vein fissures.",
        hazard="THERMAL INSTABILITY: mining raises rig heat. Exceeding the limit causes thermal "
               "detonation. Use pulsed laser cooling bursts [Q].",
        application="High-grade heat shields for re-entry and basic thruster nozzles."),
    Ore("graviton", "Graviton-Quartz", 2, (40, 50, 80), (70, 150, 255), (190, 130, 255), True, "crystal",
        1.2, -1.5, 120, 0.07, mechanic="graviton", ingot="Mass-Reduction Module",
        visual="Iridescent blue crystals suspended in zero-g micro-asteroids.",
        hazard="NEGATIVE MASS EFFECT: when detached it pulls loose rock into its orbit and can crush "
               "your rig if unanchored [E]. Its negative mass lightens your cargo.",
        application="Mass-reduction modules for cargo ships, allowing far heavier payloads."),
    Ore("biomerc", "Bio-Mercurite", 3, (56, 58, 66), (200, 206, 218), (255, 255, 255), True, "blob",
        1.1, 3.0, 230, 0.09, mechanic="sentient", ingot="Bio-Neural Core",
        visual="Liquid silver slime that flows like mercury against gravity.",
        hazard="SENTIENT FLOW: flees drill bits and creeps toward active energy sources. Corner it, "
               "or trap it with a Magnetic Containment Field.",
        application="Bio-neural compute cores, drone AI routing, auto-sorting hoppers."),
    Ore("chrono", "Chrono-Ferrite", 3, (70, 64, 52), (206, 176, 96), (246, 236, 176), True, "shard",
        2.2, 3.0, 380, 0.11, mechanic="temporal", ingot="Chrono Overclock Coil",
        visual="Shimmering gold-grey ore that stutters across time intervals.",
        hazard="TEMPORAL SHIFT: the node phases out of reality every 4 seconds, resetting drill "
               "progress. A Phase-Anchor Drill freezes it in place.",
        application="Time-dilation overclock modules, automated craft speed-ups, early warp drives."),
    Ore("cryo", "Cryo-Aetherite", 4, (40, 70, 76), (80, 230, 210), (220, 255, 250), True, "crystal",
        1.5, 2.0, 300, 0.13, mechanic="cryo", heat=-30.0, ingot="Superconductor Lattice",
        visual="Super-chilled translucent teal frost-crystals (-250 C).",
        hazard="FREEZING AURA: flash-freezes equipment on contact, slowing drill speed by 80%. "
               "Requires a Thermal Pre-Heater.",
        application="Superconductors, fusion reactor coolant loops, quantum teleporter stabilisers."),
    Ore("darkmatter", "Exotic Dark Matter", 4, (24, 14, 34), (60, 20, 96), (150, 70, 230), False, "void",
        2.0, 1.0, 650, 0.15, mechanic="void", ingot="Dark Matter Capsule",
        visual="A hole-shaped absence that drinks the headlamp beam.",
        hazard="VOID DRAIN: siphons rig energy while you drill it.",
        application="Gate containment shells and the Earth Central Gateway."),
    Ore("neutronium", "Neutronium-X", 5, (40, 24, 70), (130, 60, 255), (232, 200, 255), True, "core",
        3.0, 50.0, 2200, 0.25, mechanic="dense", ingot="Singularity Core",
        visual="Ultra-dense violet matter. A single 1 cm3 nugget weighs 50 metric tons.",
        hazard="GRAVITATIONAL PULL: drags your rig toward it. Exceeding rig weight limits "
               "immobilises thrusters. Jettison cargo with [J].",
        application="Wormhole Gate Cores, Singularity Generators, permanent instant-teleport links."),
    Ore("scrap", "Alloy Scrap", 1, (60, 70, 72), (130, 150, 150), (200, 230, 220), False, "salvage",
        0.8, 2.0, 22, 0.03, ingot="Recast Alloy", salvage=True,
        visual="Twisted plating from megastructure ruins.",
        hazard="None.",
        application="Recast Alloy: cheap structural filler."),
    Ore("datacore", "Ancient Data Core", 2, (40, 60, 64), (60, 240, 210), (200, 255, 240), True, "salvage",
        0.8, 1.0, 160, 0.0, salvage=True,
        visual="A humming crystal lattice pulled from ancient subterranean ruins.",
        hazard="None. Decoded into +1 Insight when unloaded at a depot.",
        application="Insight Data for the Constellation of the Contractor."),
]

ORE_INDEX = {o.key: i for i, o in enumerate(ORES)}
ORE_BY_KEY = {o.key: o for o in ORES}
REFINABLE = [o.key for o in ORES if o.ingot]
INGOT_MULT = 1.9


def ore(key: str) -> Ore:
    return ORE_BY_KEY[key]


def ingot_name(key: str) -> str:
    return ORE_BY_KEY[key].ingot or ORE_BY_KEY[key].name
