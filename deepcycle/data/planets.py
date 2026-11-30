"""Planetary exploration progression: Earth orbit -> Magnetar Core."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Planet:
    key: str
    name: str
    tier: int
    gravity: float          # multiplier of standard rig gravity
    ambient: float          # ambient temperature (C) the rig drifts toward
    depth: int              # tiles of diggable depth
    width: int
    travel: float           # one-way freighter seconds at Chemical drive
    license: int            # credits to unlock deployment
    recovery_req: float     # Earth recovery % needed to buy the license
    hazards: tuple
    ores: tuple             # (ore_key, depth_min, depth_max, veins_per_1000_tiles, (min_size, max_size))
    caves: float            # cave worm density
    ruins: float            # ruin cluster density
    lava: float = 0.0
    gas: float = 0.0
    sky_top: tuple = (4, 6, 14)
    sky_bottom: tuple = (20, 24, 40)
    soil: tuple = (120, 120, 120)
    rock: tuple = (90, 90, 95)
    deep: tuple = (60, 60, 66)
    backdrop: tuple = (200, 200, 210)   # big body visible in the sky
    orbit_color: tuple = (200, 200, 200)
    desc: str = ""
    mass_driver_ok: bool = True
    hazard_text: tuple = field(default_factory=tuple)
    galaxy: str = "sol"


PLANETS = [
    Planet("luna", "Luna", 1, 0.45, -10, 110, 72, 30, 0, 0,
           ("vacuum",),
           (("iron", 0.0, 1.0, 9, (3, 7)), ("silicon", 0.0, 0.85, 8, (3, 6)), ("ice", 0.05, 0.5, 4, (2, 5)),
            ("titanium", 0.3, 1.0, 5, (2, 5))),
           caves=0.6, ruins=0.25,
           sky_top=(2, 3, 8), sky_bottom=(14, 16, 26), soil=(150, 150, 150), rock=(108, 108, 112), deep=(74, 74, 80),
           backdrop=(70, 130, 220), orbit_color=(200, 200, 210),
           desc="Earth's grey sentinel. Low gravity, safe vacuum, honest Ferrite and Titanium-V seams.",
           hazard_text=("Zero-g drift (low gravity)", "Vacuum decompression on hard landings")),
    Planet("mars", "Mars", 2, 0.65, 0, 140, 72, 70, 2500, 0,
           ("dust_storm", "gas"),
           (("iron", 0.0, 1.0, 7, (3, 6)), ("silicon", 0.0, 1.0, 5, (2, 5)), ("pyro", 0.15, 1.0, 8, (2, 5)),
            ("titanium", 0.4, 1.0, 3, (2, 4)), ("ice", 0.0, 0.3, 3, (2, 4))),
           caves=0.8, ruins=0.35, gas=0.012,
           sky_top=(40, 16, 12), sky_bottom=(150, 80, 50), soil=(170, 92, 60), rock=(126, 66, 48), deep=(84, 44, 36),
           backdrop=(240, 230, 220), orbit_color=(230, 110, 70),
           desc="Rust deserts over Pyro-Silicate veins. Dust storms choke visibility and power.",
           hazard_text=("Dust storms (low visibility, power drain)", "Methane gas pockets")),
    Planet("belt", "Ceres Field", 2, 0.25, -30, 130, 72, 90, 6000, 0,
           ("meteors",),
           (("graviton", 0.1, 1.0, 8, (2, 4)), ("iron", 0.0, 1.0, 6, (3, 6)), ("silicon", 0.0, 1.0, 5, (2, 5)),
            ("ice", 0.0, 0.6, 5, (2, 5)), ("titanium", 0.2, 1.0, 3, (2, 4))),
           caves=2.2, ruins=0.15,
           sky_top=(3, 4, 10), sky_bottom=(18, 18, 30), soil=(120, 112, 100), rock=(92, 86, 80), deep=(64, 60, 58),
           backdrop=(250, 220, 160), orbit_color=(180, 170, 150),
           desc="A rubble-pile dwarf in the Asteroid Belt. Barely any gravity, riddled with voids.",
           hazard_text=("Micro-meteor showers near the surface", "Very low gravity")),
    Planet("europa", "Europa", 3, 0.55, -60, 160, 72, 140, 18000, 20,
           ("pressure", "cold"),
           (("ice", 0.0, 0.8, 14, (4, 9)), ("silicon", 0.0, 1.0, 4, (2, 4)), ("cryo", 0.4, 1.0, 6, (2, 4)),
            ("biomerc", 0.55, 1.0, 2, (1, 2)), ("titanium", 0.2, 1.0, 3, (2, 4))),
           caves=0.7, ruins=0.1,
           sky_top=(2, 4, 12), sky_bottom=(20, 30, 50), soil=(200, 214, 226), rock=(130, 150, 170), deep=(76, 90, 110),
           backdrop=(220, 170, 120), orbit_color=(170, 210, 240),
           desc="An ice shell over a black ocean. Crushing pressure below half depth; brutal cold.",
           hazard_text=("Sub-ice pressure below 50% depth", "Extreme cold slows unheated drills")),
    Planet("io", "Io", 3, 0.6, 55, 150, 72, 140, 18000, 20,
           ("lava", "heat", "gas"),
           (("pyro", 0.0, 1.0, 9, (2, 5)), ("biomerc", 0.25, 1.0, 5, (1, 3)), ("iron", 0.0, 1.0, 6, (3, 5)),
            ("silicon", 0.0, 1.0, 4, (2, 4))),
           caves=0.6, ruins=0.1, lava=1.6, gas=0.01,
           sky_top=(20, 10, 6), sky_bottom=(90, 70, 20), soil=(200, 180, 70), rock=(150, 110, 50), deep=(100, 60, 34),
           backdrop=(230, 190, 140), orbit_color=(240, 210, 90),
           desc="Sulphur plains and molten seas. Lava flows into any shaft you dig.",
           hazard_text=("Flowing lava", "High ambient heat", "Volcanic gas pockets")),
    Planet("xeno7", "Xeno-7", 4, 0.9, 20, 180, 72, 260, 60000, 40,
           ("time_storm", "gas"),
           (("chrono", 0.2, 1.0, 6, (1, 3)), ("darkmatter", 0.5, 1.0, 3, (1, 2)), ("titanium", 0.0, 1.0, 5, (2, 4)),
            ("cryo", 0.45, 1.0, 2, (1, 3)), ("graviton", 0.1, 1.0, 3, (1, 3))),
           caves=1.0, ruins=1.2, gas=0.008,
           sky_top=(16, 6, 30), sky_bottom=(60, 30, 80), soil=(90, 120, 80), rock=(70, 76, 90), deep=(46, 44, 64),
           backdrop=(160, 255, 200), orbit_color=(140, 255, 180),
           desc="A temporal anomaly world ringed in ancient megastructures. Time itself is unreliable.",
           hazard_text=("Time-dilation storms", "Dense megastructure ruins")),
    Planet("magnetar", "Magnetar Core", 5, 1.5, 30, 200, 72, 360, 200000, 60,
           ("radiation", "lava"),
           (("neutronium", 0.55, 1.0, 3, (1, 2)), ("darkmatter", 0.3, 1.0, 4, (1, 2)), ("chrono", 0.2, 1.0, 4, (1, 2)),
            ("graviton", 0.05, 1.0, 6, (2, 3)), ("titanium", 0.0, 1.0, 5, (2, 4))),
           caves=0.5, ruins=0.4, lava=0.5,
           sky_top=(10, 4, 20), sky_bottom=(50, 20, 70), soil=(80, 70, 100), rock=(60, 52, 80), deep=(36, 30, 54),
           backdrop=(200, 160, 255), orbit_color=(190, 120, 255),
           desc="A station bolted to a dead star's crust. Lethal radiation and crushing gravity.",
           mass_driver_ok=False,
           hazard_text=("Hard radiation", "1.5x gravity", "Neutronium gravity wells")),
]

PLANET_BY_KEY = {p.key: p for p in PLANETS}
PLANET_ORDER = [p.key for p in PLANETS]


# ======================================================================================
# The three outer Prime galaxies and the Second Sky (the Fold universe)
# ======================================================================================
def _p(key, name, tier, gravity, ambient, depth, travel, license, hazards, ores, galaxy, colours, desc,
       hazard_text, caves=1.0, ruins=0.5, lava=0.0, gas=0.0):
    sky_top, sky_bottom, soil, rock, deep, backdrop, orbit = colours
    return Planet(key, name, tier, gravity, ambient, depth, 72, travel, license, 0, hazards, ores,
                  caves=caves, ruins=ruins, lava=lava, gas=gas, sky_top=sky_top, sky_bottom=sky_bottom,
                  soil=soil, rock=rock, deep=deep, backdrop=backdrop, orbit_color=orbit, desc=desc,
                  hazard_text=hazard_text, galaxy=galaxy)


PLANETS += [
    # -------------------------------------------------------------- Andromeda Drift
    _p("lumen", "Lumen's Rest", 5, 0.5, 0, 170, 700, 300000, ("ion_storm",),
       (("prism", 0.2, 1.0, 4, (2, 3)), ("silicon", 0.0, 1.0, 5, (2, 5)), ("graviton", 0.1, 1.0, 3, (1, 3)),
        ("titanium", 0.0, 1.0, 3, (2, 4))), "andromeda",
       ((10, 6, 24), (60, 40, 90), (200, 190, 230), (150, 140, 190), (90, 80, 130), (255, 220, 255), (230, 180, 255)),
       "Pale dunes of singing glass. Ion storms crackle across the prism fields.",
       ("Ion storms (energy drain, scanner offline)",)),
    _p("halcyon", "Halcyon Shard", 6, 0.35, -20, 180, 760, 400000, ("meteors", "ion_storm"),
       (("prism", 0.1, 1.0, 5, (2, 4)), ("spark", 0.3, 1.0, 4, (1, 3)), ("cryo", 0.4, 1.0, 2, (1, 2)),
        ("silicon", 0.0, 1.0, 4, (2, 4))), "andromeda",
       ((4, 4, 16), (30, 40, 70), (180, 200, 230), (120, 140, 180), (70, 84, 120), (200, 240, 255), (170, 220, 255)),
       "A splintered moon of crystal caverns, bombarded by glass meteors.",
       ("Glass meteor showers", "Ion storms"), caves=2.0),
    _p("glasswind", "Glasswind", 6, 0.7, 10, 180, 820, 500000, ("dust_storm", "gas"),
       (("spark", 0.1, 1.0, 6, (2, 4)), ("prism", 0.3, 1.0, 3, (1, 3)), ("pyro", 0.0, 1.0, 4, (2, 4)),
        ("iron", 0.0, 1.0, 4, (2, 5))), "andromeda",
       ((30, 20, 30), (150, 110, 120), (210, 170, 150), (160, 120, 110), (100, 76, 72), (255, 200, 170), (240, 170, 150)),
       "Glass sandstorms scour the surface; Sparkstone seams wait under the dunes.",
       ("Glass storms (low visibility)", "Gas pockets"), gas=0.012),
    _p("andros", "Andros Prime", 7, 1.1, 45, 200, 900, 700000, ("lava", "heat", "ion_storm"),
       (("spark", 0.2, 1.0, 6, (2, 4)), ("prism", 0.4, 1.0, 4, (2, 3)), ("chrono", 0.4, 1.0, 2, (1, 2)),
        ("darkmatter", 0.6, 1.0, 2, (1, 2))), "andromeda",
       ((30, 10, 20), (120, 50, 60), (170, 110, 100), (130, 76, 70), (84, 44, 48), (255, 170, 140), (255, 130, 120)),
       "The Drift's molten heart, where the archive of every licensed galaxy was found.",
       ("Lava", "High heat", "Ion storms"), lava=1.0),
    # -------------------------------------------------------------- Cygnus Tangle
    _p("verdance", "Verdance", 6, 0.8, 25, 180, 1000, 800000, ("acid_rain",),
       (("bloom", 0.1, 1.0, 6, (2, 4)), ("jade", 0.3, 1.0, 3, (1, 3)), ("iron", 0.0, 1.0, 4, (2, 4)),
        ("ice", 0.0, 0.5, 4, (2, 4))), "cygnus",
       ((10, 30, 20), (60, 120, 80), (90, 140, 80), (70, 100, 70), (44, 66, 50), (200, 255, 200), (120, 230, 140)),
       "A jungle world grown over the bones of a megastructure. Its rain eats steel.",
       ("Acid rain on the surface",), caves=1.2),
    _p("sporeholm", "Sporeholm", 6, 0.75, 30, 180, 1080, 1000000, ("acid_rain", "gas"),
       (("jade", 0.1, 1.0, 6, (2, 4)), ("bloom", 0.2, 1.0, 4, (1, 3)), ("biomerc", 0.3, 1.0, 3, (1, 2)),
        ("silicon", 0.0, 1.0, 3, (2, 3))), "cygnus",
       ((24, 30, 14), (110, 120, 60), (150, 150, 90), (110, 110, 70), (70, 70, 46), (240, 255, 170), (200, 230, 120)),
       "Humming spore-forests over caustic jade. The air sings.",
       ("Acid rain", "Spore-gas pockets"), ruins=0.6, gas=0.015),
    _p("tanglewood", "Tanglewood Deep", 7, 0.9, 20, 210, 1150, 1300000, ("darkness", "acid_rain"),
       (("bloom", 0.2, 1.0, 5, (2, 4)), ("jade", 0.2, 1.0, 5, (2, 4)), ("chrono", 0.4, 1.0, 3, (1, 2))), "cygnus",
       ((4, 10, 6), (20, 40, 26), (60, 90, 60), (46, 70, 50), (30, 46, 34), (160, 230, 170), (80, 190, 120)),
       "A canopy so thick no light reaches the ground. Old rail lines run under the roots.",
       ("Perpetual darkness", "Acid rain"), caves=1.6, ruins=0.8),
    _p("cygheart", "Cygnus Heart", 7, 1.0, 50, 210, 1250, 1600000, ("lava", "acid_rain", "heat"),
       (("jade", 0.1, 1.0, 6, (2, 4)), ("bloom", 0.3, 1.0, 4, (1, 3)), ("pyro", 0.0, 1.0, 4, (2, 3)),
        ("neutronium", 0.7, 1.0, 1, (1, 1))), "cygnus",
       ((30, 20, 10), (120, 90, 40), (140, 120, 60), (110, 90, 50), (70, 56, 34), (255, 230, 150), (220, 200, 90)),
       "Root-choked lava rivers around a gate that still hums at sixty-one percent.",
       ("Lava", "Acid rain", "High heat"), lava=1.2),
    # -------------------------------------------------------------- Magellan Wells
    _p("wellspring", "Wellspring", 7, 0.6, -10, 200, 1400, 1800000, ("gravity_flux",),
       (("levitite", 0.1, 1.0, 5, (1, 3)), ("repulsite", 0.4, 1.0, 3, (1, 2)), ("graviton", 0.0, 1.0, 5, (2, 3)),
        ("titanium", 0.0, 1.0, 3, (2, 3))), "magellan",
       ((6, 10, 24), (40, 70, 120), (150, 170, 200), (110, 126, 160), (70, 80, 110), (180, 220, 255), (140, 190, 255)),
       "Gravity ebbs and surges here like a tide.",
       ("Gravity flux",)),
    _p("tethys", "Tethys Anomaly", 7, 0.8, 0, 210, 1500, 2200000, ("gravity_flux", "time_storm"),
       (("repulsite", 0.1, 1.0, 5, (1, 3)), ("levitite", 0.2, 1.0, 4, (1, 3)), ("chrono", 0.3, 1.0, 3, (1, 2))),
       "magellan",
       ((16, 6, 24), (70, 40, 90), (140, 110, 160), (100, 80, 120), (64, 50, 80), (230, 180, 255), (200, 150, 255)),
       "A world where gravity and time both refuse to sit still.",
       ("Gravity flux", "Time-dilation storms"), ruins=1.0),
    _p("driftwater", "Driftwater", 8, 0.7, -40, 220, 1600, 2800000, ("pressure", "cold", "gravity_flux"),
       (("levitite", 0.2, 1.0, 5, (1, 3)), ("cryo", 0.3, 1.0, 4, (1, 3)), ("repulsite", 0.4, 1.0, 3, (1, 2)),
        ("ice", 0.0, 0.6, 8, (3, 6))), "magellan",
       ((2, 6, 14), (20, 40, 70), (190, 210, 230), (120, 140, 170), (70, 86, 110), (170, 230, 255), (130, 200, 240)),
       "An ice shell over an ocean that drifts in its own gravity well.",
       ("Pressure below half depth", "Deep cold", "Gravity flux")),
    _p("abyss", "Magellan Abyss", 8, 1.6, 35, 230, 1800, 3500000, ("radiation", "gravity_flux", "darkness"),
       (("repulsite", 0.2, 1.0, 5, (1, 3)), ("levitite", 0.3, 1.0, 4, (1, 3)), ("neutronium", 0.5, 1.0, 3, (1, 2)),
        ("darkmatter", 0.4, 1.0, 3, (1, 2))), "magellan",
       ((4, 2, 8), (24, 10, 30), (90, 70, 100), (66, 50, 76), (40, 30, 50), (255, 140, 255), (220, 110, 230)),
       "The deepest well of all. At its bottom, a gate faces a seam in space.",
       ("Hard radiation", "Gravity flux", "Darkness")),
    # -------------------------------------------------------------- the Second Sky: Aurelian Cluster
    _p("kesh", "Kesh", 8, 0.4, 0, 200, 120, 2000000, ("meteors",),
       (("skyiron", 0.0, 1.0, 9, (3, 6)), ("glasssalt", 0.0, 1.0, 7, (3, 6)), ("choir", 0.3, 1.0, 3, (1, 3))),
       "aurelian",
       ((10, 12, 30), (70, 90, 150), (170, 180, 200), (120, 130, 160), (76, 84, 110), (90, 170, 255), (160, 200, 255)),
       "Aurelion's grey moon, where Concord miners have worked for ten thousand years.",
       ("Meteor showers",), ruins=0.6),
    _p("vey", "Vey", 8, 0.8, 30, 210, 160, 3000000, ("ion_storm", "heat"),
       (("skyiron", 0.0, 1.0, 7, (2, 5)), ("sunstone", 0.3, 1.0, 4, (1, 3)), ("glasssalt", 0.0, 1.0, 5, (2, 4))),
       "aurelian",
       ((40, 24, 10), (170, 120, 60), (210, 170, 110), (160, 120, 80), (100, 76, 52), (255, 230, 160), (255, 200, 110)),
       "A warm desert planet laced with Sunstone. The Concord's battery world.",
       ("Ion storms", "High heat")),
    _p("goldteeth", "Golden Teeth", 9, 1.0, 20, 220, 200, 4000000, ("dust_storm", "gravity_flux"),
       (("choir", 0.1, 1.0, 6, (2, 4)), ("sunstone", 0.3, 1.0, 3, (1, 2)), ("skyiron", 0.0, 1.0, 5, (2, 4))),
       "aurelian",
       ((30, 24, 10), (150, 120, 60), (200, 170, 100), (150, 126, 76), (96, 80, 50), (255, 240, 180), (255, 220, 120)),
       "Gold crystal spires that sing in the wind.",
       ("Dust storms", "Gravity flux")),
    _p("ashenchoir", "Ashen Choir", 9, 1.1, 45, 230, 240, 5000000, ("lava", "time_storm"),
       (("choir", 0.2, 1.0, 5, (1, 3)), ("sunstone", 0.2, 1.0, 5, (1, 3)), ("glasssalt", 0.0, 1.0, 4, (2, 3))),
       "aurelian",
       ((20, 14, 14), (90, 70, 70), (120, 110, 110), (90, 80, 84), (60, 52, 56), (255, 210, 190), (220, 180, 170)),
       "A burnt choir-world. Its crystals still sing, out of time.",
       ("Lava", "Time-dilation storms"), lava=0.8),
    # -------------------------------------------------------------- Umbral Veil
    _p("penumbra", "Penumbra", 9, 0.7, -30, 220, 380, 6000000, ("darkness",),
       (("umbral", 0.2, 1.0, 5, (1, 3)), ("skyiron", 0.0, 1.0, 6, (2, 4)), ("nightglass", 0.5, 1.0, 2, (1, 2))),
       "umbral",
       ((2, 2, 8), (14, 14, 30), (70, 70, 90), (50, 50, 70), (32, 32, 46), (120, 120, 200), (120, 110, 190)),
       "A world on the edge of a dark nebula. Pearls hide in plain rock.",
       ("Perpetual darkness",)),
    _p("hush", "Hush", 9, 0.9, -50, 230, 420, 7000000, ("darkness", "cold", "ion_storm"),
       (("umbral", 0.1, 1.0, 6, (1, 3)), ("glasssalt", 0.0, 1.0, 6, (2, 4)), ("nightglass", 0.4, 1.0, 3, (1, 2))),
       "umbral",
       ((2, 4, 10), (12, 20, 34), (120, 130, 150), (80, 86, 104), (48, 52, 66), (150, 180, 255), (140, 170, 230)),
       "Silent, frozen, dark. The Concord signed its peace treaties here.",
       ("Darkness", "Deep cold", "Ion storms")),
    _p("blackwater", "Blackwater Reach", 10, 1.0, -20, 240, 470, 9000000, ("darkness", "pressure"),
       (("nightglass", 0.2, 1.0, 5, (1, 3)), ("umbral", 0.2, 1.0, 4, (1, 3)), ("skyiron", 0.0, 1.0, 4, (2, 4))),
       "umbral",
       ((0, 2, 6), (6, 12, 24), (50, 60, 80), (36, 44, 60), (22, 28, 40), (80, 120, 200), (90, 130, 210)),
       "An ocean of black water under a starless sky.",
       ("Darkness", "Pressure below half depth")),
    _p("veilheart", "Veil Heart", 10, 1.3, 0, 250, 520, 11000000, ("darkness", "radiation", "time_storm"),
       (("nightglass", 0.1, 1.0, 6, (1, 3)), ("umbral", 0.3, 1.0, 4, (1, 2)), ("starheart", 0.8, 1.0, 1, (1, 1))),
       "umbral",
       ((6, 0, 10), (30, 6, 40), (80, 60, 100), (60, 44, 76), (36, 26, 48), (230, 120, 255), (200, 110, 240)),
       "The nebula's core, lit only by a buried Starheart.",
       ("Darkness", "Hard radiation", "Time-dilation storms")),
    # -------------------------------------------------------------- Ember Spiral
    _p("kindle", "Kindle", 10, 0.9, 50, 230, 560, 12000000, ("lava", "heat"),
       (("phoenix", 0.1, 1.0, 5, (1, 3)), ("cinder", 0.3, 1.0, 3, (1, 2)), ("skyiron", 0.0, 1.0, 5, (2, 4))),
       "ember",
       ((40, 10, 6), (160, 60, 30), (170, 90, 60), (130, 66, 46), (84, 40, 30), (255, 160, 90), (255, 120, 70)),
       "A young world still on fire.",
       ("Lava", "High heat"), lava=1.4),
    _p("pyregardens", "Pyre Gardens", 10, 1.0, 55, 240, 600, 15000000, ("lava", "acid_rain", "gas"),
       (("cinder", 0.1, 1.0, 5, (1, 3)), ("phoenix", 0.2, 1.0, 4, (1, 3)), ("glasssalt", 0.0, 1.0, 4, (2, 3))),
       "ember",
       ((40, 20, 10), (140, 90, 40), (160, 110, 70), (120, 80, 54), (80, 52, 36), (255, 200, 120), (240, 170, 90)),
       "Terraced fire-gardens the Concord once tended. Cinder pearls ripen in the ash.",
       ("Lava", "Acid rain", "Gas pockets"), lava=1.0, gas=0.015),
    _p("ashfall", "Ashfall", 11, 1.2, 60, 250, 650, 18000000, ("dust_storm", "lava", "heat"),
       (("phoenix", 0.1, 1.0, 6, (1, 3)), ("cinder", 0.2, 1.0, 5, (1, 3)), ("sunstone", 0.3, 1.0, 3, (1, 2))),
       "ember",
       ((30, 24, 24), (110, 90, 90), (120, 110, 110), (90, 80, 82), (60, 52, 54), (230, 200, 190), (210, 170, 160)),
       "Endless ash under a burning sky. Graves of two species lie side by side.",
       ("Ash storms", "Lava", "High heat"), lava=1.2),
    _p("emberthrone", "Ember Throne", 11, 1.4, 70, 260, 700, 22000000, ("lava", "heat", "radiation"),
       (("cinder", 0.1, 1.0, 6, (1, 3)), ("phoenix", 0.1, 1.0, 5, (1, 3)), ("starheart", 0.7, 1.0, 1, (1, 1))),
       "ember",
       ((50, 10, 4), (200, 70, 20), (190, 90, 50), (150, 64, 40), (96, 40, 28), (255, 180, 80), (255, 140, 60)),
       "A moon-sized Concord gate, switched off by choice, sinking into a lava sea.",
       ("Lava", "High heat", "Hard radiation"), lava=1.6),
    # -------------------------------------------------------------- the Hollow Crown
    _p("corona", "Corona", 11, 1.2, 30, 250, 760, 25000000, ("radiation", "ion_storm"),
       (("crownsteel", 0.2, 1.0, 4, (1, 3)), ("skyiron", 0.0, 1.0, 5, (2, 4)), ("starheart", 0.7, 1.0, 1, (1, 1))),
       "crown",
       ((24, 20, 6), (110, 96, 40), (170, 150, 100), (130, 114, 76), (84, 74, 50), (255, 240, 170), (240, 220, 130)),
       "A throne-world wreathed in its star's corona.",
       ("Hard radiation", "Ion storms")),
    _p("hollowspire", "Hollow Spire", 11, 1.0, 0, 260, 820, 30000000, ("gravity_flux", "darkness"),
       (("crownsteel", 0.1, 1.0, 5, (1, 3)), ("choir", 0.2, 1.0, 4, (1, 3)), ("umbral", 0.3, 1.0, 3, (1, 2))),
       "crown",
       ((6, 4, 10), (30, 24, 40), (110, 100, 120), (80, 72, 90), (50, 44, 58), (220, 200, 160), (200, 180, 140)),
       "A hollowed planet: the Concord mined out its core and lived inside the shell.",
       ("Gravity flux", "Darkness"), ruins=1.2),
    _p("throneruins", "Throneworld Ruins", 12, 1.5, 20, 270, 900, 38000000, ("radiation", "time_storm", "acid_rain"),
       (("crownsteel", 0.1, 1.0, 6, (1, 3)), ("starheart", 0.5, 1.0, 2, (1, 1)), ("nightglass", 0.3, 1.0, 3, (1, 2))),
       "crown",
       ((20, 10, 20), (90, 60, 80), (130, 110, 120), (100, 84, 96), (64, 52, 62), (255, 200, 230), (230, 170, 210)),
       "Where the first Ledger Engine was built - and broken.",
       ("Hard radiation", "Time-dilation storms", "Acid rain"), ruins=2.0),
    _p("lastcrown", "The Last Crown", 12, 1.8, 40, 280, 1000, 48000000,
       ("radiation", "gravity_flux", "darkness", "lava"),
       (("starheart", 0.3, 1.0, 3, (1, 2)), ("crownsteel", 0.2, 1.0, 5, (1, 3)), ("cinder", 0.3, 1.0, 3, (1, 2))),
       "crown",
       ((10, 4, 6), (60, 20, 30), (100, 70, 70), (76, 50, 52), (48, 30, 34), (255, 120, 160), (255, 100, 140)),
       "The edge of the Second Sky. Nothing lies beyond it but work and what you trade for it.",
       ("Hard radiation", "Gravity flux", "Darkness", "Lava"), lava=0.8),
]

PLANET_BY_KEY = {p.key: p for p in PLANETS}
PLANET_ORDER = [p.key for p in PLANETS]


def planet(key: str) -> Planet:
    return PLANET_BY_KEY[key]




def mass_driver_allowed(key: str) -> bool:
    """Kinetic rails need low gravity (rules out Xeno-7, Magnetar Core and other heavy worlds)."""
    return PLANET_BY_KEY[key].gravity < 0.85


def universe_of(key: str) -> str:
    from .galaxies import GALAXY_BY_KEY
    return GALAXY_BY_KEY[PLANET_BY_KEY[key].galaxy]["universe"]
