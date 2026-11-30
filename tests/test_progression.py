"""Save slots, the Outer Expanse (500 new Constellation nodes), the expanded
Meta-Constellation and the star-map bounds fix."""

import hashlib
import math
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DEEPCYCLE_DATA_DIR", tempfile.mkdtemp(prefix="deepcycle-test-"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from deepcycle import paths, sim, skilltree  # noqa: E402
from deepcycle.data import upgrades as U  # noqa: E402
from deepcycle.data.expanse import PARAGONS, UNIQUES  # noqa: E402
from deepcycle.data.ores import ORE_BY_KEY  # noqa: E402
from deepcycle.state import GameState, new_game, slot_summary  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
ORIGINAL_FINGERPRINT = "eb8257d7db94626748005112378228607b61751e214a378ba3251296d267c141"


def run(s, seconds, step=0.05):
    for _ in range(int(seconds / step)):
        sim.update(s, step)


def with_nodes(state, names=(), flags=()):
    tree = skilltree.get_tree()
    for n in tree.nodes:
        if n.name in names or set(flags) & set(n.flags):
            state.allocated.add(n.id)
    state.invalidate()
    return state


# --- save slots ---------------------------------------------------------------------------
def test_three_independent_slots(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    for slot, credits in ((1, 111), (2, 222), (3, 333)):
        s = new_game()
        s.slot = slot
        s.credits = credits
        s.save()
    for slot, credits in ((1, 111), (2, 222), (3, 333)):
        loaded = GameState.load(slot)
        assert loaded.slot == slot and loaded.credits == credits
        assert slot_summary(slot)["credits"] == credits
    paths.delete_save(2)
    assert GameState.load(2) is None and slot_summary(2) is None
    assert GameState.load(1).credits == 111 and GameState.load(3).credits == 333


def test_rebirth_stays_in_its_slot(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    s = new_game()
    s.slot = 3
    s.completed_projects = [mp["key"] for mp in U.MEGAPROJECTS]
    fresh = sim.rebirth(s)
    assert fresh.slot == 3
    fresh.save()
    assert GameState.load(3).cycle == 2 and GameState.load(1) is None


def test_legacy_single_save_migrates_to_slot_1(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    s = new_game()
    s.credits = 4242
    paths.write_json_atomic(paths.legacy_save_path(), s.to_dict())
    paths.migrate_legacy_save()
    assert not paths.legacy_save_path().exists()
    assert GameState.load(1).credits == 4242


def test_corrupt_slot_is_reported_not_fatal(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    paths.save_path(2).write_text("{broken", encoding="utf-8")
    assert slot_summary(2) == {"corrupt": True}
    assert GameState.load(2) is None


# --- the Outer Expanse ------------------------------------------------------------------------
def test_expanse_adds_exactly_500_nodes_with_150_uniques():
    tree = skilltree.get_tree()
    new = tree.nodes[tree.original_count:]
    assert tree.original_count == 1289 and len(new) == 500 and len(tree.nodes) == 1789
    uniques = [n for n in tree.nodes if n.kind == "unique"]
    assert len(uniques) == 150 == sum(len(v) for v in UNIQUES.values()) + len(PARAGONS)
    names = [n.name for n in uniques]
    assert len(set(names)) == 150
    assert not set(names) & {n.name for n in tree.nodes if n.kind != "unique"}
    signatures = {(tuple(sorted(n.effects.items())), n.flags) for n in uniques}
    assert len(signatures) == 150, "every unique node must have its own effect signature"
    assert sum(1 for n in uniques if any(f.startswith("u:") for f in n.flags)) == 29


def test_original_nodes_unchanged_so_old_saves_still_map():
    tree = skilltree.build_constellation()
    orig = tree.nodes[:tree.original_count]
    blob = "|".join(f"{n.id}:{n.kind}:{n.name}:{round(n.x, 3)}:{round(n.y, 3)}:{sorted(n.effects.items())}:"
                    f"{n.flags}:{sorted(x for x in n.neighbors if x < tree.original_count)}" for n in orig)
    assert hashlib.sha256(blob.encode()).hexdigest() == ORIGINAL_FINGERPRINT


def test_expanse_reachable_and_outside_the_original_web():
    tree = skilltree.get_tree()
    seen, stack = {tree.root}, [tree.root]
    while stack:
        for nb in tree.nodes[stack.pop()].neighbors:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    assert len(seen) == len(tree.nodes)
    for n in tree.nodes[tree.original_count:]:
        assert math.hypot(n.x, n.y) > skilltree.EXPANSE_R0 - 20


def _code_text():
    files = list((ROOT / "deepcycle").glob("*.py")) + list((ROOT / "deepcycle" / "scenes").glob("*.py")) + \
        list((ROOT / "deepcycle" / "world").glob("*.py")) + [ROOT / "deepcycle" / "data" / "upgrades.py"]
    skip = {"skilltree.py", "expanse.py", "smoke.py"}
    return "\n".join(f.read_text(encoding="utf-8") for f in files if f.name not in skip)


def test_every_stat_and_flag_on_every_node_is_used_by_game_code():
    code = _code_text()
    trees = [skilltree.get_tree(), skilltree.get_meta()]
    keys = {k for t in trees for n in t.nodes for k in n.effects}
    flags = {f for t in trees for n in t.nodes for f in n.flags}
    for key in keys:
        base = key.split("@", 1)[0]
        if "@" in key:
            assert f'{base}@{{' in code, f"qualified stat {key} is never read"
        else:
            assert f'"{key}"' in code, f"stat {key} is never read"
        label, _ = skilltree.stat_label(key)
        assert "{" not in label and label != key, f"stat {key} has no label"
    for flag in flags:
        assert f'"{flag}"' in code or flag.startswith("lic:"), f"flag {flag} has no implementation"
        assert flag in skilltree.FLAG_TEXT, f"flag {flag} has no description"


def test_qualified_stats_change_the_economy():
    base = new_game()
    perks = with_nodes(new_game(), names=("Red Planet Run", "Relay Retainer", "Ferro Futures", "Ferrite Crucible",
                                          "Martian Nest", "Rail Overclock", "Prefab Foundations", "Mass Production",
                                          "Shipwright's Discount", "Ares Harmonic", "Board Insider"))
    assert sim.fuel_cost(perks, "mars") < sim.fuel_cost(base, "mars")
    assert sim.route_speed(perks, "mars") > sim.route_speed(base, "mars")
    assert sim.price(perks, "iron") > sim.price(base, "iron")
    assert sim.refine_time(perks, "iron") < sim.refine_time(base, "iron")
    assert sim.drone_rate(perks, "mars") > sim.drone_rate(base, "mars")
    assert sim.structure_cost(perks, "battery")[0] < sim.structure_cost(base, "battery")[0]
    assert sim.drone_price(perks) < sim.drone_price(base)
    assert sim.ship_price(perks) < sim.ship_price(base)
    assert sim.gate_equilibrium(perks, 3, "mars") > sim.gate_equilibrium(base, 3, "mars")
    assert sim.board_refresh_cost(perks) < sim.board_refresh_cost(base)
    c = sim.gen_contract(perks, "calibrate")
    perks.contracts["active"].append(c)
    before = perks.credits
    sim.complete_contract(perks, c)
    assert perks.credits - before >= int(c["reward_cr"] * 1.3)


def test_unique_mechanics_in_the_simulation():
    s = with_nodes(new_game(), flags=("u:driver_volley", "u:bulk_discount", "u:black_ledger", "lic:mass_driver"))
    assert sim.driver_miss_chance(s) == 0.0
    s.vault["iron"] = 60
    sim.queue_refine(s, "iron", 60)
    assert s.ingots.get("iron", 0) == 6
    assert sim.gen_contract(s, "delivery", black=True)["deadline"] > 600
    shepherd = with_nodes(new_game(), flags=("u:gate_shepherd", "lic:gate"))
    shepherd.credits = 1e7
    shepherd.ingots = {k: 500 for k in ORE_BY_KEY}
    sim.place_structure(shepherd, "luna", "gate", None)
    shepherd.planets["luna"]["depot"] = {"iron": 1000}
    gate = shepherd.planets["luna"]["gate"]
    gate.update(level=1, stability=2.0)
    shepherd.rng.random = lambda: 0.0          # force the shockwave roll
    sim._tick_gates(shepherd, shepherd.stats(), 1.0)
    # the shockwave fired (gate offline) but the depot only lost the few units in transit, not 30%
    assert gate["offline"] > 0 and shepherd.planets["luna"]["depot"]["iron"] >= 990


# --- meta-constellation -------------------------------------------------------------------------
def test_meta_constellation_expanded_and_readable():
    meta = skilltree.get_meta()
    assert len(meta.nodes) >= 50
    for i, a in enumerate(meta.nodes):
        for b in meta.nodes[i + 1:]:
            assert math.hypot(a.x - b.x, a.y - b.y) > 70, (a.name, b.name)


def test_meta_perks_apply_on_rebirth():
    s = new_game()
    s.meta |= {"bank", "bank2", "insight_seed", "cores1", "cores2", "xeno_route", "mag_route", "fleetkit",
               "prefab_battery", "prefab_refinery", "veteran2", "starterkit", "gearkit", "projects",
               "brokers_favour"}
    s.invalidate()
    s.credits = 100000
    s.completed_projects = [mp["key"] for mp in U.MEGAPROJECTS]
    plain = new_game()
    plain.completed_projects = list(s.completed_projects)
    assert sim.rebirth_cores(s) >= int(sim.rebirth_cores(plain) * 1.25) + 2
    fresh = sim.rebirth(s)
    assert fresh.credits >= 1500 + 25000
    assert fresh.insight >= s.insight + 5
    assert fresh.planets["xeno7"]["unlocked"] and fresh.planets["magnetar"]["unlocked"]
    assert fresh.fleet["bay"] >= 1 and fresh.fleet["shield"] >= 1
    kinds = {st["kind"] for st in fresh.planets["luna"]["structures"]}
    assert {"battery", "refinery"} <= kinds
    assert fresh.upgrades["drill"] >= 2 and {"scanner", "percussion", "thermal", "pressure"} <= fresh.gear
    assert sim.project_scale(fresh) < 1 + 0.3 * (fresh.cycle - 1)
    assert fresh.has("ks:shadowbroker")


# --- star map ------------------------------------------------------------------------------------
def test_star_map_planets_never_leave_the_map_panel():
    from deepcycle.data.galaxies import GALAXIES, planets_in
    from deepcycle.scenes.terminal import MAIN, star_map_layout
    panel = pygame.Rect(MAIN.x, MAIN.y + 14, 640, MAIN.h - 14)
    area = pygame.Rect(panel.x + 4, panel.y + 48, panel.w - 8, panel.h - 52)
    orbit = pygame.Rect(area.x, area.y, area.w, area.h - 36)   # bottom strip holds the universe toggle
    for g in GALAXIES:
        worlds = planets_in(g["key"])
        assert worlds
        for t in range(0, 6000, 7):
            spots = []
            for i, p in enumerate(worlds):
                sun, (x, y), _, _ = star_map_layout(i, t / 3.0, orbit, len(worlds))
                size = 8 + (i + 1) * 3
                assert orbit.contains(pygame.Rect(x - size - 6, y - size - 6, size * 2 + 12, size * 2 + 12))
                assert x > sun[0]
                spots.append((x, y))
            # worlds never sit on top of each other (or on the star)
            for a in range(len(spots)):
                assert math.hypot(spots[a][0] - sun[0], spots[a][1] - sun[1]) > 40
                for b in range(a + 1, len(spots)):
                    assert math.hypot(spots[a][0] - spots[b][0], spots[a][1] - spots[b][1]) > 40
