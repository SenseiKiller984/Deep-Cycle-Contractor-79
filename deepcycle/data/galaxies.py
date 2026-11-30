"""Universes and galaxies.

The PRIME universe holds Earth and four galaxies (Sol Reach plus three outer galaxies).
THE SECOND SKY (the Fold) is a parallel universe reached through a seam at the bottom of the
Magellan Abyss. It opens permanently once every planet in every Prime galaxy has been licensed.
Its four galaxies orbit Aurelion, homeworld of the alien Vaskari Concord, where goods can be
sold locally - or routed home to Earth, a 3.75x longer haul, for 3x the price.
"""

UNIVERSES = {
    "prime": {"name": "THE PRIME CONTINUUM", "hub": "Earth", "color": (110, 255, 170)},
    "fold": {"name": "THE SECOND SKY", "hub": "Aurelion", "color": (190, 140, 255)},
}

GALAXIES = [
    {"key": "sol", "name": "Sol Reach", "universe": "prime", "star": (255, 230, 140), "jump": 0,
     "faction": "consortium",
     "desc": "Home. Seven worlds between Earth and the Magnetar Core."},
    {"key": "andromeda", "name": "Andromeda Drift", "universe": "prime", "star": (230, 190, 255), "jump": 500000,
     "faction": "lumen",
     "desc": "Crystal worlds of prism light and volatile Sparkstone."},
    {"key": "cygnus", "name": "Cygnus Tangle", "universe": "prime", "star": (150, 255, 170), "jump": 1500000,
     "faction": "verdant",
     "desc": "Jungle worlds that regrow what you cut, under acid rain."},
    {"key": "magellan", "name": "Magellan Wells", "universe": "prime", "star": (150, 200, 255), "jump": 3000000,
     "faction": "anomaly",
     "desc": "Gravity-anomaly worlds of Levitite and Repulsite. The Fold seam lies here."},
    {"key": "aurelian", "name": "Aurelian Cluster", "universe": "fold", "star": (255, 220, 120), "jump": 0,
     "faction": "concord",
     "desc": "Home cluster of the Vaskari Concord, around their world Aurelion."},
    {"key": "umbral", "name": "Umbral Veil", "universe": "fold", "star": (160, 140, 255), "jump": 8000000,
     "faction": "concord",
     "desc": "Dark-nebula worlds where pearls hide as rock."},
    {"key": "ember", "name": "Ember Spiral", "universe": "fold", "star": (255, 140, 80), "jump": 15000000,
     "faction": "concord",
     "desc": "Burning worlds of Phoenix Ash and Cinder Pearls."},
    {"key": "crown", "name": "The Hollow Crown", "universe": "fold", "star": (255, 240, 190), "jump": 30000000,
     "faction": "concord",
     "desc": "Dead throne-worlds of Crownsteel and captured stars."},
]

GALAXY_BY_KEY = {g["key"]: g for g in GALAXIES}
GALAXY_ORDER = [g["key"] for g in GALAXIES]

HOMEWORLD = {"key": "aurelion", "name": "Aurelion", "color": (90, 200, 255),
             "desc": "Ocean homeworld of the Vaskari Concord - the Earth that never broke. The Concord "
                     "Exchange buys Fold materials here at local prices."}

EARTH_ROUTE_MULT = 3.75     # Fold -> Earth freight takes 3.75x as long as Fold -> Concord ...
EARTH_XENO_PRICE = 3.0      # ... and Fold materials sell on Earth for 3x the Concord price


def galaxies_in(universe):
    return [g for g in GALAXIES if g["universe"] == universe]


def planets_in(galaxy_key):
    from .planets import PLANETS
    return [p for p in PLANETS if p.galaxy == galaxy_key]


def previous_galaxy(galaxy_key):
    g = GALAXY_BY_KEY[galaxy_key]
    same = galaxies_in(g["universe"])
    i = same.index(g)
    return same[i - 1]["key"] if i > 0 else None
