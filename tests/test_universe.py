"""Galaxies, the Second Sky (the Fold), the Concord Exchange, freight routes and the new
Meta-Constellation perks."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DEEPCYCLE_DATA_DIR", tempfile.mkdtemp(prefix="deepcycle-test-"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from deepcycle import sim, skilltree  # noqa: E402
from deepcycle.data import upgrades as U  # noqa: E402
from deepcycle.data.galaxies import (EARTH_ROUTE_MULT, EARTH_XENO_PRICE, GALAXIES, GALAXY_BY_KEY,  # noqa: E402
                                     galaxies_in, planets_in)
from deepcycle.data.ores import ORE_BY_KEY, ORES  # noqa: E402
from deepcycle.data.planets import PLANET_BY_KEY, PLANETS, universe_of  # noqa: E402
from deepcycle.state import GameState, new_game  # noqa: E402


def run(s, seconds, step=0.05):
    for _ in range(int(seconds / step)):
        sim.update(s, step)


def rich_state():
    s = new_game()
    s.credits = 1e10
    s.completed_projects = [mp["key"] for mp in U.MEGAPROJECTS]
    return s


def license_universe(s, universe):
    for g in galaxies_in(universe):
        if not sim.galaxy_unlocked(s, g["key"]):
            ok, msg = sim.unlock_galaxy(s, g["key"])
            assert ok, msg
        for p in planets_in(g["key"]):
            if not s.planets[p.key]["unlocked"]:
                ok, msg = sim.unlock_planet(s, p.key)
                assert ok, (p.key, msg)
    return s


def fold_state():
    s = license_universe(rich_state(), "prime")
    assert s.fold_open
    for p in planets_in("aurelian"):
        assert sim.unlock_planet(s, p.key)[0]
    return s


def with_meta(state, keys):
    state.meta |= set(keys)
    state.invalidate()
    return state


# --- data ------------------------------------------------------------------------------------
def test_two_universes_of_four_galaxies():
    assert len(GALAXIES) == 8
    for uni in ("prime", "fold"):
        gals = galaxies_in(uni)
        assert len(gals) == 4
        assert gals[0]["jump"] == 0 and all(g["jump"] > 0 for g in gals[1:])
    for g in GALAXIES:
        n = len(planets_in(g["key"]))
        assert n == (7 if g["key"] == "sol" else 4), g["key"]
    assert sum(1 for p in PLANETS if universe_of(p.key) == "prime") == 19
    assert sum(1 for p in PLANETS if universe_of(p.key) == "fold") == 16
    # the Second Sky is harder: every Fold world is at least tier 8
    assert min(p.tier for p in PLANETS if universe_of(p.key) == "fold") >= 8


def test_every_new_galaxy_has_its_own_unique_ores():
    for g in GALAXIES:
        if g["key"] in ("sol",):
            continue
        native = {e[0] for p in planets_in(g["key"]) for e in p.ores}
        elsewhere = {e[0] for p in PLANETS if p.galaxy != g["key"] for e in p.ores}
        assert native - elsewhere or g["universe"] == "fold", g["key"]
    # Second Sky ores only grow in the Second Sky
    for o in ORES:
        homes = {universe_of(p.key) for p in PLANETS if any(e[0] == o.key for e in p.ores)}
        if o.universe == "fold":
            assert homes == {"fold"}, o.key
    assert sum(1 for o in ORES if o.universe == "fold") >= 10


# --- galaxy jump licences ---------------------------------------------------------------------
def test_galaxies_unlock_in_order():
    s = rich_state()
    assert sim.galaxy_unlocked(s, "sol") and not sim.galaxy_unlocked(s, "andromeda")
    ok, _ = sim.unlock_planet(s, "lumen")
    assert not ok and not s.planets["lumen"]["unlocked"]
    assert "every world in Sol Reach" in sim.galaxy_block(s, "andromeda")
    for p in planets_in("sol"):
        if not s.planets[p.key]["unlocked"]:
            assert sim.unlock_planet(s, p.key)[0]
    assert sim.galaxy_block(s, "andromeda") is None
    credits = s.credits
    ok, _ = sim.unlock_galaxy(s, "andromeda")
    assert ok and credits - s.credits == sim.jump_cost(s, "andromeda")
    assert "every world" in sim.galaxy_block(s, "cygnus")
    for p in planets_in("andromeda"):
        assert sim.unlock_planet(s, p.key)[0]
    assert sim.galaxy_block(s, "cygnus") is None
    # the Second Sky stays sealed until the Fold opens
    assert sim.galaxy_block(s, "umbral") == "the Fold is sealed"
    assert not sim.galaxy_unlocked(s, "aurelian")


def test_fold_opens_once_every_prime_world_is_licensed(tmp_path, monkeypatch):
    s = rich_state()
    for g in galaxies_in("prime"):
        sim.unlock_galaxy(s, g["key"])
        for p in planets_in(g["key"]):
            assert not s.fold_open
            sim.unlock_planet(s, p.key)
    assert s.fold_open and sim.prime_progress(s) == (19, 19)
    assert sim.galaxy_unlocked(s, "aurelian") and not sim.galaxy_unlocked(s, "umbral")
    license_universe(s, "fold")
    assert all(s.planets[p.key]["unlocked"] for p in PLANETS)
    # the Fold stays open through saves and Earth Rebirth
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    s.save()
    loaded = GameState.load(s.slot)
    assert loaded.fold_open and "crown" in loaded.galaxies
    reborn = sim.rebirth(loaded)
    assert reborn.fold_open and reborn.galaxies == {"sol"}
    assert sim.galaxy_unlocked(reborn, "aurelian")


# --- freight routes & the Concord Exchange -------------------------------------------------------
def _haul(s, planet, ore, qty):
    s.planets[planet]["depot"] = {ore: qty}
    ok, msg = sim.dispatch(s, 0, planet)
    assert ok, msg
    ship = s.fleet["ships"][0]
    total = ship["total"]
    run(s, total * 2.5 + 5, step=0.25)         # a loaded hold slows the return leg by up to 35%
    assert ship["state"] == "idle"
    return total


def test_second_sky_freight_needs_fold_drives_and_routes_to_concord():
    s = fold_state()
    s.planets["kesh"]["depot"] = {"skyiron": 10}
    assert s.fleet["engine"] < U.FOLD_DRIVE
    ok, msg = sim.dispatch(s, 0, "kesh")
    assert not ok and "Fold" in msg
    s.fleet["engine"] = U.FOLD_DRIVE
    assert sim.freight_dest(s, "kesh") == "concord"
    _haul(s, "kesh", "skyiron", 10)
    assert s.concord["vault"].get("skyiron", 0) > 0 and not s.vault.get("skyiron")


def test_earth_route_takes_3_75x_longer_and_pays_3x():
    s = fold_state()
    s.fleet["engine"] = U.FOLD_DRIVE
    assert EARTH_ROUTE_MULT == 3.75 and EARTH_XENO_PRICE == 3.0
    fuel_c = sim.fuel_cost(s, "vey")
    t_concord = _haul(s, "vey", "skyiron", 10)
    s.planets["vey"]["route"] = "earth"
    assert sim.fuel_cost(s, "vey") >= int(fuel_c * 3.7)
    t_earth = _haul(s, "vey", "skyiron", 10)
    assert abs(t_earth / t_concord - 3.75) < 0.01
    assert s.vault.get("skyiron", 0) > 0
    # same moment, same saturation: Earth pays ~3x the Concord's everyday price
    ratio = sim.price(s, "choir") / sim.concord_price(s, "choir")
    assert 2.4 < ratio < 3.8
    # Prime worlds never take the Fold route
    assert sim.freight_dest(s, "mars") == "earth" and sim.route_mult(s, "mars") == 1.0


def test_concord_market_sells_and_saturates():
    s = fold_state()
    s.concord["vault"]["skyiron"] = 400
    p0 = sim.concord_price(s, "skyiron")
    credits = s.credits
    got = sim.sell_concord(s, "skyiron", 400)
    assert got > 0 and abs((s.credits - credits) - got) < 1e-3
    assert "skyiron" not in s.concord["vault"] or s.concord["vault"]["skyiron"] == 0
    assert sim.concord_price(s, "skyiron") < p0
    assert sim.sell_concord(s, "skyiron", 5) == 0


def test_concord_contracts_pay_from_the_exchange_and_carry_lore():
    s = fold_state()
    for p in planets_in("aurelian"):
        s.planets[p.key]["visited"] = True
    c = sim.gen_contract(s, "concord")
    assert c["kind"] == "concord" and ORE_BY_KEY[c["ore"]].universe == "fold" and c["faction"] == "concord"
    s.contracts["active"].append(c)
    assert not sim.can_deliver(s, c)
    s.vault[c["ore"]] = c["qty"]                       # ore on Earth does not count for the Concord
    assert not sim.can_deliver(s, c)
    s.concord["vault"][c["ore"]] = c["qty"]
    assert sim.can_deliver(s, c)
    before = s.credits
    assert sim.deliver_contract(s, c["id"])
    assert s.credits > before and "cc_01" in s.lore["found"]
    kinds = {sim.gen_contract(s)["kind"] for _ in range(200)}
    assert "concord" in kinds


def test_second_sky_delivery_contracts_pay_earth_premium():
    s = fold_state()
    for _ in range(100):
        c = sim.gen_contract(s, "delivery")
        if ORE_BY_KEY[c["ore"]].universe == "fold":
            assert c["faction"] == "xenobureau"
            break
    else:
        raise AssertionError("no Second Sky delivery contract generated")


# --- meta-constellation & relics ------------------------------------------------------------------
def test_new_meta_perks_apply_on_rebirth():
    s = fold_state()
    meta_keys = {"andro_charts", "cygnus_charts", "magellan_charts", "second_sky", "fold_drive_bp", "fold_cores",
                 "acid_legacy", "ion_legacy", "lattice_inherit"}
    tree = skilltree.get_meta()
    assert meta_keys <= {n.key for n in tree.nodes}
    plain_cores = sim.rebirth_cores(s)
    with_meta(s, meta_keys)
    assert sim.rebirth_cores(s) == plain_cores + 3
    fresh = sim.rebirth(s)
    assert {"andromeda", "cygnus", "magellan"} <= fresh.galaxies
    assert fresh.fleet["engine"] == U.FOLD_DRIVE
    assert {"acid_bit", "acid_canopy", "ion_shield", "lattice_bit"} <= fresh.gear
    assert all(fresh.planets[p.key]["unlocked"] for p in planets_in("aurelian"))


def test_new_meta_stats_shift_the_economy():
    base = fold_state()
    perks = with_meta(fold_state(), {"cartographer", "courier_pact", "concord_amb", "xeno_appraiser",
                                     "drift_futures", "crown_futures"})
    assert sim.jump_cost(perks, "umbral") < sim.jump_cost(base, "umbral")
    assert sim.route_speed(perks, "kesh") > sim.route_speed(base, "kesh")
    assert sim.route_speed(perks, "mars") == sim.route_speed(base, "mars")
    assert sim.concord_price(perks, "skyiron") > sim.concord_price(base, "skyiron")
    assert sim.price(perks, "skyiron") > sim.price(base, "skyiron")
    assert sim.price(perks, "prism") > sim.price(base, "prism")
    assert sim.price(perks, "starheart") > sim.price(base, "starheart")


def test_thread_relics_carry_galaxy_stats():
    s = fold_state()
    cost = sim.jump_cost(s, "crown")
    s.relics += ["jump_compass", "fold_lens", "concord_seal"]
    s.invalidate()
    st = s.stats()
    assert sim.jump_cost(s, "crown") < cost
    assert st["fold_drill"] > 0 and st["fold_hazard"] < 0
    assert st["concord_price"] > 0 and st["xeno_price"] > 0
    assert all(GALAXY_BY_KEY[g]["universe"] == "prime" for g in ("sol", "andromeda", "cygnus", "magellan"))
    assert PLANET_BY_KEY["lastcrown"].galaxy == "crown"
