"""Core logic tests (no window needed). Run with:  python -m pytest -q"""

import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DEEPCYCLE_DATA_DIR", tempfile.mkdtemp(prefix="deepcycle-test-"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from deepcycle import config as C  # noqa: E402
from deepcycle import sim, skilltree  # noqa: E402
from deepcycle.data.ores import ORE_BY_KEY, ORES  # noqa: E402
from deepcycle.data.planets import PLANETS  # noqa: E402
from deepcycle.data.upgrades import MEGAPROJECTS  # noqa: E402
from deepcycle.state import GameState, new_game  # noqa: E402
from deepcycle.world import terrain as TR  # noqa: E402


# --- Constellation ------------------------------------------------------------------------
def test_constellation_size_and_shapes():
    tree = skilltree.get_tree()
    assert len(tree.nodes) >= 1200
    kinds = {n.kind for n in tree.nodes}
    assert {"minor", "major", "keystone", "mastery"} <= kinds
    assert sum(1 for n in tree.nodes if n.kind == "keystone") == 15
    assert sum(1 for n in tree.nodes if n.kind == "mastery") == 12


def test_constellation_fully_connected():
    tree = skilltree.get_tree()
    seen, stack = {tree.root}, [tree.root]
    while stack:
        for nb in tree.nodes[stack.pop()].neighbors:
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    assert len(seen) == len(tree.nodes)


def test_constellation_is_deterministic():
    a = skilltree.build_constellation()
    b = skilltree.build_constellation()
    assert [(n.name, round(n.x, 6), round(n.y, 6), n.kind) for n in a.nodes] == \
           [(n.name, round(n.x, 6), round(n.y, 6), n.kind) for n in b.nodes]


def test_every_license_is_reachable_in_tree():
    tree = skilltree.get_tree()
    flags = {f for n in tree.nodes for f in n.flags}
    from deepcycle.data.upgrades import ENGINES, FLEET_GEAR, GEAR
    needed = {g["license"] for g in GEAR.values() if g["license"]}
    needed |= {e["license"] for e in ENGINES if e["license"]}
    needed |= {g["license"] for g in FLEET_GEAR.values()}
    needed |= {"lic:mass_driver", "lic:gate", "lic:drones"}
    assert needed <= flags


def test_allocate_and_refund_rules():
    tree = skilltree.get_tree()
    alloc = {tree.root}
    gateway = tree.nodes[tree.root].neighbors[0]
    assert tree.can_allocate(alloc, gateway)
    far = max(tree.nodes, key=lambda n: math.hypot(n.x, n.y)).id
    assert not tree.can_allocate(alloc, far)
    alloc.add(gateway)
    child = next(nb for nb in tree.nodes[gateway].neighbors if nb != tree.root)
    alloc.add(child)
    assert not tree.can_refund(alloc, gateway)      # child depends on it
    assert tree.can_refund(alloc, child)
    assert tree.path_cost({tree.root}, child) == 2


# --- terrain -------------------------------------------------------------------------------
def test_terrain_generates_for_every_planet():
    for p in PLANETS:
        t = TR.generate(p, 42)
        assert t.w == p.width and t.h == TR.SKY_ROWS + p.depth
        assert t.get(t.pad_x, TR.SKY_ROWS) == TR.PAD
        assert t.get(t.pad_x, TR.SKY_ROWS - 1) == TR.AIR
        ore_keys = {TR.ore_of(v).key for v in t.tiles if TR.is_ore(v)}
        assert {e[0] for e in p.ores} & ore_keys, p.key
        assert all(t.get(0, y) == TR.BEDROCK for y in range(t.h))


def test_relay_placement():
    t = TR.generate(PLANETS[0], 7)
    t.place_relay(99, 0.5, 0.2)
    x, y = t.relays[99]
    assert t.get(x, y) == TR.RELAY


# --- state & save --------------------------------------------------------------------------
def test_save_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    s = new_game()
    s.credits = 12345
    s.allocated |= {1, 2}
    s.vault["iron"] = 10
    s.ingots["titanium"] = 3
    s.planets["mars"]["unlocked"] = True
    s.save()
    loaded = GameState.load()
    assert loaded.credits == 12345
    assert loaded.allocated == s.allocated
    assert loaded.vault == {"iron": 10}
    assert loaded.ingots == {"titanium": 3}
    assert loaded.planets["mars"]["unlocked"]


def test_corrupt_save_is_ignored(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    (tmp_path / "save.json").write_text("{not json", encoding="utf-8")
    assert GameState.load() is None


def test_stats_respond_to_nodes():
    s = new_game()
    base = s.stats().drill_power
    tree = skilltree.get_tree()
    red_gateway = next(n for n in tree.nodes if n.kind == "gateway" and n.branch == 0)
    s.allocated.add(red_gateway.id)
    s.invalidate()
    assert s.stats().drill_power > base


# --- simulation -----------------------------------------------------------------------------
def run(s, seconds, step=0.05):
    for _ in range(int(seconds / step)):
        sim.update(s, step)


def test_freighter_round_trip():
    s = new_game()
    s.planets["luna"]["depot"] = {"iron": 20, "graviton": 4}
    ok, _ = sim.dispatch(s, 0, "luna")
    assert ok
    run(s, 120)
    assert s.fleet["ships"][0]["state"] == "idle"
    assert s.vault.get("iron", 0) + s.vault.get("graviton", 0) > 15
    assert not s.planets["luna"]["depot"]


def test_refinery_and_market():
    s = new_game()
    s.vault["iron"] = 10
    assert sim.queue_refine(s, "iron", 10) == 10
    run(s, 30)
    assert s.ingots.get("iron", 0) >= 10
    before = s.credits
    sim.sell(s, "iron", 5, refined=True)
    assert s.credits > before


def test_contract_lifecycle():
    s = new_game()
    sim.fill_board(s)
    c = sim.gen_contract(s, "delivery")
    s.contracts["available"].append(c)
    ok, _ = sim.accept_contract(s, c["id"])
    assert ok
    s.vault[c["ore"]] = c["qty"]
    credits = s.credits
    assert sim.deliver_contract(s, c["id"])
    assert s.credits > credits
    assert c not in s.contracts["active"]


def test_harvest_condition_resets_progress():
    s = new_game()
    c = sim.gen_contract(s, "harvest")
    c["condition"] = "heat80"
    s.contracts["active"].append(c)
    sim.record_harvest(s, c["planet"], c["ore"], 1)
    assert c["progress"] == min(1, c["qty"]) or c not in s.contracts["active"]
    if c in s.contracts["active"]:
        sim.check_conditions(s, c["planet"], 0.95, 1.0)
        assert c["progress"] == 0


def test_gate_decay_and_mass_driver():
    s = new_game()
    s.allocated |= {n.id for n in skilltree.get_tree().nodes if "lic:gate" in n.flags or "lic:mass_driver" in n.flags}
    s.invalidate()
    s.credits = 1e7
    for k in ORE_BY_KEY:
        s.ingots[k] = 500
    assert sim.place_structure(s, "luna", "driver", None)[0]
    assert not sim.place_structure(s, "magnetar", "driver", None)[0]
    assert sim.place_structure(s, "mars", "gate", None)[0]
    assert not sim.place_structure(s, "mars", "gate", None)[0]      # one ring per world
    assert sim.gate_decay(s, 100) == 0
    assert 0.1 <= sim.gate_decay(s, 59) < 0.5
    s.planets["luna"]["depot"] = {"iron": 30}
    s.planets["mars"]["depot"] = {"iron": 30}
    sim.set_gate_level(s, "mars", 2)
    run(s, 60)
    assert s.vault.get("iron", 0) > 30


def test_megaprojects_and_rebirth():
    random.seed(3)
    s = new_game()
    s.allocated |= {1, 2}
    for mp in MEGAPROJECTS:
        for k, n in mp["needs"].items():
            s.ingots[k] = s.ingots.get(k, 0) + n
        sim.supply_project(s, mp["key"])
    assert s.recovery == 100
    fresh = sim.rebirth(s)
    assert fresh.cycle == 2
    assert fresh.allocated == s.allocated
    assert fresh.cores >= 4
    assert fresh.recovery == 0 and not fresh.vault


def test_all_ores_have_sane_numbers():
    for o in ORES:
        assert o.hardness > 0 and o.value > 0
        assert 1 <= o.tier <= 10 and o.tier in C.TIER_COLORS
        assert o.universe in ("prime", "fold")
