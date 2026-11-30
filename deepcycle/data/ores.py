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
    universe: str = "prime"      # "prime" or "fold" (the second universe)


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

    # ------------------------------------------------------------------ Prime galaxies
    Ore("prism", "Prism Opal", 5, (60, 60, 82), (230, 180, 255), (140, 255, 230), True, "prism",
        2.4, 2.0, 3200, 0.30, mechanic="prismatic", ingot="Refraction Lens",
        visual="Opalescent shards that split headlamp light into seven colours.",
        hazard="PRISMATIC SPLIT: shatters into bonus fragments of other ores when broken.",
        application="Refraction lenses for gate-targeting optics and Fold navigation."),
    Ore("spark", "Sparkstone", 5, (62, 42, 30), (255, 210, 90), (255, 255, 200), True, "vein",
        2.0, 3.0, 2800, 0.28, mechanic="volatile", heat=10.0, ingot="Spark Capacitor",
        visual="Gold-veined stone that crackles with static.",
        hazard="VOLATILE: once exposed to open air it fuses and detonates after 3 seconds. Drill it first.",
        application="Spark capacitors for Fold Drive ignition banks."),
    Ore("bloom", "Bloomcrystal", 6, (40, 70, 52), (120, 255, 150), (255, 180, 240), True, "bloom",
        2.6, 2.0, 4200, 0.32, mechanic="regrow", ingot="Living Lattice",
        visual="Crystal flowers with petals of green glass.",
        hazard="REGROWTH: a broken bloom re-seeds into nearby rock within seconds - harvest the seam again.",
        application="Self-healing hull lattice and regrowing coolant fins."),
    Ore("jade", "Caustic Jade", 6, (40, 62, 40), (90, 200, 80), (200, 255, 120), False, "nodule",
        2.8, 3.0, 5000, 0.34, mechanic="corrosive", ingot="Etched Jade Plate",
        visual="Wet green stone that hisses on contact.",
        hazard="CORROSIVE: its acid eats the hull while you drill. Fit an Acid-Lined Bit.",
        application="Etched jade armour plate and acid-proof cargo liners."),
    Ore("levitite", "Levitite", 7, (50, 60, 92), (180, 220, 255), (255, 255, 255), True, "orb",
        3.0, -4.0, 7500, 0.40, mechanic="levitate", ingot="Lift Cell",
        visual="Pale blue spheres that drift upward out of the rock face.",
        hazard="LEVITATION: every unit in the hold loosens gravity's grip on the rig.",
        application="Lift cells for heavy-lift thrusters and freighter keels."),
    Ore("repulsite", "Repulsite", 7, (72, 40, 42), (255, 90, 120), (255, 200, 210), True, "shard",
        3.4, 6.0, 8800, 0.44, mechanic="repulsor", ingot="Repulsor Coil",
        visual="Crimson needles that bristle away from anything that approaches.",
        hazard="REPULSION: violently shoves the rig away. Only an anchored rig [E] can bite into it.",
        application="Repulsor coils for meteor shields and deep-gravity thrusters."),

    # ------------------------------------------------------------------ the Second Sky (Fold)
    Ore("skyiron", "Sky-Iron", 6, (70, 80, 100), (150, 180, 230), (220, 235, 255), False, "nodule",
        2.2, 3.0, 1500, 0.20, ingot="Sky-Iron Billet", universe="fold",
        visual="Blue-tinged iron that rings like a bell when struck.",
        hazard="None. The Concord's everyday metal.",
        application="Sky-Iron billets: Concord hull stock, prized on Earth as a curiosity."),
    Ore("glasssalt", "Glass Salt", 6, (90, 92, 104), (230, 240, 255), (255, 255, 255), False, "crystal",
        1.8, 1.0, 1200, 0.18, mechanic="chill", heat=-20.0, ingot="Salt-Glass Pane", universe="fold",
        visual="Clear cubic salt that never quite melts.",
        hazard="Drilling it chills the rig.",
        application="Salt-glass panes for cryo-shielding and Concord windows."),
    Ore("choir", "Choir Quartz", 7, (60, 50, 82), (255, 230, 160), (255, 255, 230), True, "crystal",
        3.6, 2.0, 9000, 0.45, mechanic="harmonic", ingot="Resonance Bell", universe="fold",
        visual="Honey-gold crystal that hums a chord when touched.",
        hazard="HARMONIC CASCADE: break one crystal and the whole connected seam sings itself apart.",
        application="Resonance bells for Concord gate tuning."),
    Ore("sunstone", "Sunstone", 7, (90, 62, 22), (255, 190, 40), (255, 255, 180), True, "core",
        3.2, 3.0, 11000, 0.50, mechanic="solar", heat=55.0, ingot="Solar Heart", universe="fold",
        visual="Amber stone with a tiny sun trapped inside.",
        hazard="SOLAR BLEED: pours energy into the rig while you drill it - and far more heat.",
        application="Solar hearts: the Concord's batteries."),
    Ore("umbral", "Umbral Pearl", 8, (30, 30, 42), (90, 80, 122), (200, 180, 255), False, "orb",
        3.8, 2.0, 15000, 0.55, mechanic="mimic", ingot="Shadow Pearl", universe="fold",
        visual="Black pearls with a faint violet rim.",
        hazard="MIMICRY: looks exactly like bare rock until scanned or lit up close.",
        application="Shadow pearls for stealth hulls and Concord jewellery."),
    Ore("nightglass", "Night-Glass", 8, (14, 10, 26), (40, 30, 82), (130, 90, 255), False, "void",
        4.0, 1.0, 18000, 0.60, mechanic="void", ingot="Night Mirror", universe="fold",
        visual="Glass so dark it seems to be a hole in the tunnel wall.",
        hazard="VOID DRAIN: siphons rig energy while you drill it.",
        application="Night mirrors for Fold-courier navigation."),
    Ore("phoenix", "Phoenix Ash", 9, (82, 32, 22), (255, 110, 40), (255, 230, 120), True, "vein",
        4.4, 2.0, 22000, 0.65, mechanic="thermal", heat=80.0, ingot="Phoenix Feather Alloy", universe="fold",
        visual="Glowing ash veins that re-ignite in open air.",
        hazard="EXTREME THERMAL INSTABILITY: heat climbs twice as fast as Pyro-Silicate. Pulse-cool [Q].",
        application="Phoenix feather alloy for re-entry-proof hulls."),
    Ore("cinder", "Cinder Pearl", 9, (62, 30, 30), (255, 80, 60), (255, 210, 160), True, "orb",
        4.0, 3.0, 26000, 0.70, mechanic="volatile", heat=20.0, ingot="Cinder Core", universe="fold",
        visual="Red pearls that tick like cooling metal.",
        hazard="VOLATILE: exposed pearls detonate after 3 seconds.",
        application="Cinder cores: compact explosives for Concord terraforming."),
    Ore("crownsteel", "Crownsteel", 10, (50, 50, 58), (200, 170, 90), (255, 240, 190), False, "plate",
        5.0, 5.0, 40000, 0.80, mechanic="crown_hard", ingot="Crownsteel Ingot", universe="fold",
        visual="Brushed-gold plates fused into the bedrock of dead throne-worlds.",
        hazard="LATTICE-HARD: shrugs off even Singularity drills. Fit a Concord Lattice Bit.",
        application="Crownsteel: the material the Concord built its engines from."),
    Ore("starheart", "Starheart", 10, (42, 20, 62), (255, 120, 220), (255, 240, 255), True, "core",
        5.5, 80.0, 60000, 1.00, mechanic="dense", ingot="Captured Star", universe="fold",
        visual="A fist-sized star, still burning, wrapped in collapsed matter.",
        hazard="GRAVITATIONAL PULL: 80 t per unit. Drags the rig in and locks overloaded thrusters.",
        application="Captured stars: power for whole Concord cities."),
]

ORE_INDEX = {o.key: i for i, o in enumerate(ORES)}
ORE_BY_KEY = {o.key: o for o in ORES}
REFINABLE = [o.key for o in ORES if o.ingot]
INGOT_MULT = 1.9


def ore(key: str) -> Ore:
    return ORE_BY_KEY[key]


def ingot_name(key: str) -> str:
    return ORE_BY_KEY[key].ingot or ORE_BY_KEY[key].name
