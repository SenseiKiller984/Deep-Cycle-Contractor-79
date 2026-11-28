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
    Planet("io", "Io", 3, 0.6, 70, 150, 72, 140, 18000, 20,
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


def planet(key: str) -> Planet:
    return PLANET_BY_KEY[key]


# Xeno-7 has gravity 0.9 - too heavy for a kinetic rail
_NO_DRIVER = {"xeno7", "magnetar"}


def mass_driver_allowed(key: str) -> bool:
    return key not in _NO_DRIVER
