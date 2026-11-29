"""Drones, surface outposts, narrative logs and the procedural audio engine."""

import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DEEPCYCLE_DATA_DIR", tempfile.mkdtemp(prefix="deepcycle-test-"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from deepcycle import sim, skilltree  # noqa: E402
from deepcycle.data import upgrades as U  # noqa: E402
from deepcycle.data.lore import LOGS, THREADS, logs_at, logs_for  # noqa: E402
from deepcycle.data.ores import ORE_BY_KEY, ORE_INDEX  # noqa: E402
from deepcycle.data.planets import PLANET_BY_KEY, PLANETS  # noqa: E402
from deepcycle.state import GameState, new_game  # noqa: E402
from deepcycle.world import structures as STR  # noqa: E402
from deepcycle.world import terrain as TR  # noqa: E402
from deepcycle.world.drones import DroneSwarm, bfs  # noqa: E402
from deepcycle.world.effects import Beams, Floaters, Particles  # noqa: E402
from deepcycle.world.rig import Rig  # noqa: E402

T = TR.TILE if hasattr(TR, "TILE") else 32


def run(s, seconds, step=0.05):
    for _ in range(int(seconds / step)):
        sim.update(s, step)


def licensed_state():
    s = new_game()
    s.allocated |= {n.id for n in skilltree.get_tree().nodes
                    if {"lic:gate", "lic:mass_driver", "lic:drones"} & set(n.flags)}
    s.invalidate()
    s.credits = 1e7
    for k in ORE_BY_KEY:
        s.ingots[k] = 500
    return s


# --- narrative logs ---------------------------------------------------------------------------
def test_lore_integrity():
    ids = [log["id"] for log in LOGS]
    assert len(ids) == len(set(ids)) == 48
    from deepcycle.assets import SPEAKERS
    for log in LOGS:
        assert log["planet"] in PLANET_BY_KEY or log["planet"] in ("relay", "concord")
        assert log["thread"] in THREADS and log["kind"] in ("text", "audio")
        assert len(log["body"]) > 120
        assert log["speaker"] in SPEAKERS or log["kind"] == "text", log["id"]
    # one Long Jump log on every new Prime world; Second Sky logs only on Second Sky worlds
    prime_new = [p.key for p in PLANETS if p.galaxy in ("andromeda", "cygnus", "magellan")]
    assert sorted(log["planet"] for log in logs_for("longjump")) == sorted(prime_new)
    assert all(PLANET_BY_KEY[log["planet"]].galaxy in ("aurelian", "umbral", "ember", "crown")
               for log in logs_for("secondsky"))
    assert all(log["planet"] == "concord" for log in logs_for("concord"))
    for th in THREADS.values():
        assert th["reward"] in U.RELICS and th["reward"] in U.LORE_RELICS
    # SIGNAL-79's "Coordinates" log promises a cache count per world - keep it truthful
    counts = {"LUNA": "luna", "MARS": "mars", "CERES": "belt", "EUROPA": "europa", "IO": "io",
              "XENO-7": "xeno7", "MAGNETAR": "magnetar"}
    words = {"ONE": 1, "TWO": 2, "THREE": 3}
    body = next(log for log in LOGS if log["id"] == "sig_02")["body"]
    for label, key in counts.items():
        said = body.split(label + ": ")[1].split(".")[0]
        assert words[said] == len(logs_at(key)), label


def test_recover_logs_and_thread_reward():
    s = new_game()
    for _ in range(len(logs_at("mars"))):
        assert sim.recover_log(s, "mars") is not None
    assert sim.recover_log(s, "mars") is None
    assert "black_box_78" not in s.relics
    for where in [p.key for p in PLANETS] + ["relay", "concord"]:
        while sim.recover_log(s, where):
            pass
    for thread, th in THREADS.items():
        have, total = sim.thread_progress(s, thread)
        assert have == total
        assert th["reward"] in s.relics
    assert s.stats()["hull"] >= 0.10


def test_calibration_unlocks_signal_transmission():
    s = new_game()
    c = sim.gen_contract(s, "calibrate")
    s.contracts["active"].append(c)
    assert sim.complete_calibration(s, c["id"])
    assert "sig_01" in s.lore["found"]


def test_black_market_never_pays_lore_relics():
    s = new_game()
    for _ in range(30):
        c = sim.gen_contract(s, "delivery", black=True)
        s.contracts["active"].append(c)
        sim.complete_contract(s, c)
    assert not (set(s.relics) & U.LORE_RELICS)


def test_every_world_has_archive_caches():
    for p in PLANETS:
        t = TR.generate(p, 1234)
        assert sum(1 for v in t.tiles if v == TR.ARCHIVE) >= 2, p.key


def test_lore_survives_save_and_rebirth(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPCYCLE_DATA_DIR", str(tmp_path))
    s = new_game()
    sim.recover_log(s, "luna")
    sim.mark_read(s, "col_01")
    s.save()
    loaded = GameState.load()
    assert loaded.lore["found"] == ["col_01"] and loaded.lore["read"] == ["col_01"]
    assert new_game(loaded).lore["found"] == ["col_01"]


# --- surface outposts -----------------------------------------------------------------------
def test_site_rules_and_foundation():
    tr = TR.generate(PLANET_BY_KEY["mars"], 99)
    x0, g = STR.auto_site(tr, [], "refinery")
    assert x0 is not None
    ok, reason, g2 = STR.check_site(tr, [], "refinery", x0)
    assert ok and g2 == g
    ok, reason, _ = STR.check_site(tr, [], "refinery", tr.pad_x - 1)
    assert not ok and "pad" in reason
    s = {"kind": "refinery", "x": x0}
    STR.place(tr, s, g)
    assert all(tr.get(c, g) == TR.FOUNDATION for c in range(x0, x0 + 3))
    assert all(tr.get(c, y) == TR.AIR for c in range(x0, x0 + 3) for y in range(g - 2, g))
    ok, reason, _ = STR.check_site(tr, [s], "battery", x0 + 1)
    assert not ok and "overlaps" in reason


def test_structures_reseat_on_new_terrain():
    tr = TR.generate(PLANET_BY_KEY["europa"], 5)
    structs = [{"kind": "battery", "x": None}, {"kind": "gate", "x": None}]
    STR.seat_all(tr, structs)
    assert all(st["x"] is not None for st in structs)
    xs = [st["x"] for st in structs]
    tr2 = TR.generate(PLANET_BY_KEY["europa"], 6)          # a new dig site
    STR.unseat(structs)
    STR.seat_all(tr2, structs)
    assert [st["x"] for st in structs] == xs
    for st in structs:
        w, h = STR.size(st["kind"])
        assert all(tr2.get(c, st["y"] + h) == TR.FOUNDATION for c in range(st["x"], st["x"] + w))


def test_outpost_refinery_ships_ingots_home():
    s = licensed_state()
    s.ingots = {k: 500 for k in ORE_BY_KEY}
    assert sim.place_structure(s, "mars", "refinery", None)[0]
    s.planets["mars"]["unlocked"] = True
    s.planets["mars"]["depot"] = {"iron": 20}
    run(s, 40)
    depot = s.planets["mars"]["depot"]
    assert depot.get("iron:i", 0) >= 10
    before = s.ingots.get("iron", 0)
    s.fleet["ships"][0]["state"] = "idle"
    assert sim.dispatch(s, 0, "mars")[0]
    run(s, 200)
    assert s.ingots.get("iron", 0) > before


def test_battery_speeds_refinery_and_steadies_gate():
    a, b = licensed_state(), licensed_state()
    for st in (a, b):
        sim.place_structure(st, "luna", "refinery", None)
        st.planets["luna"]["depot"] = {"silicon": 200}
    sim.place_structure(b, "luna", "battery", None)
    run(a, 20)
    run(b, 20)
    assert b.planets["luna"]["depot"].get("silicon:i", 0) > a.planets["luna"]["depot"].get("silicon:i", 0)
    assert sim.gate_equilibrium(b, 3, "luna") > sim.gate_equilibrium(a, 3, "luna")


def test_multiple_mass_drivers_add_throughput_and_demolish_refunds():
    a, b = licensed_state(), licensed_state()
    sim.place_structure(a, "luna", "driver", None)
    for _ in range(2):
        sim.place_structure(b, "luna", "driver", None)
    for st in (a, b):
        st.planets["luna"]["depot"] = {"iron": 400}
        run(st, 10)
    assert b.vault.get("iron", 0) > a.vault.get("iron", 0) * 1.5
    credits = b.credits
    ok, _ = sim.demolish_structure(b, "luna", b.planets["luna"]["structures"][0])
    assert ok and b.credits > credits and sim.structure_count(b.planets["luna"], "driver") == 1


def test_gate_stability_bands_announce_with_sound():
    s = licensed_state()
    sim.place_structure(s, "luna", "gate", None)
    sim.set_gate_level(s, "luna", 4)
    s.toasts.clear()
    run(s, 60)
    sounds = {t["sound"] for t in s.toasts} | {None}
    assert {"gate_warn"} <= sounds or {"gate_crit"} <= sounds


def test_legacy_save_migrates_driver_and_gate():
    s = new_game()
    d = s.to_dict()
    d["planets"]["luna"]["driver"] = True
    d["planets"]["luna"]["gate"] = {"level": 2, "stability": 90.0, "offline": 0.0, "budget": 0.0}
    d["planets"]["luna"].pop("structures")
    loaded = GameState.from_dict(d)
    kinds = sorted(st["kind"] for st in loaded.planets["luna"]["structures"])
    assert kinds == ["driver", "gate"]


# --- field drones ------------------------------------------------------------------------------
class _Audio:
    def play(self, *a, **k):
        pass


class _Host:
    def __init__(self, state, terrain, rig):
        self.state, self.terrain, self.rig, self.pk = state, terrain, rig, "luna"
        self.particles, self.floaters, self.beams = Particles(), Floaters(), Beams()
        self.audio = _Audio()
        self.rng = random.Random(1)

    def depot_point(self):
        return (self.terrain.pad_x + TR.PAD_HALF) * 32 - 8, TR.SKY_ROWS * 32 - 70


def _dig_test_site():
    tr = TR.generate(PLANET_BY_KEY["luna"], 77)
    x = tr.pad_x + TR.PAD_HALF + 3
    for y in range(TR.SKY_ROWS - 2, TR.SKY_ROWS + 8):          # open shaft from the sky
        tr.set(x, y, TR.AIR)
    iron = TR.ORE0 + ORE_INDEX["iron"]
    for y in range(TR.SKY_ROWS + 2, TR.SKY_ROWS + 8):          # iron seam along the shaft wall
        tr.set(x + 1, y, iron)
    for i in range(len(tr.revealed)):
        tr.revealed[i] = 1
    return tr, x


def test_bfs_paths_only_through_air():
    tr, x = _dig_test_site()
    path = bfs(tr, (x, TR.SKY_ROWS + 7), lambda c: c[1] <= TR.SKY_ROWS - 2)
    assert path and all(tr.get(*c) == TR.AIR for c in path)


def test_drones_mine_exposed_veins_and_deposit():
    s = licensed_state()
    s.drones = {"owned": 3, "assigned": {"luna": 3}}
    tr, x = _dig_test_site()
    rig = Rig(x * 32 + 16, (TR.SKY_ROWS + 7) * 32 + 5, s.stats(), 0)
    host = _Host(s, tr, rig)
    swarm = DroneSwarm(host, 3)
    for _ in range(60 * 60):
        swarm.update(1 / 60)
        if swarm.deposited >= 6:
            break
    assert swarm.deposited >= 6
    assert sum(s.planets["luna"]["depot"].values()) >= 6     # iron seam (+ any natural ore it exposes)
    assert sum(1 for y in range(TR.SKY_ROWS + 2, TR.SKY_ROWS + 8) if tr.get(x + 1, y) == TR.AIR) >= 6


def test_field_planet_suspends_abstract_drone_output():
    s = licensed_state()
    s.drones = {"owned": 4, "assigned": {"luna": 4}}
    s.planets["luna"]["visited"] = True
    s.field_planet = "luna"
    run(s, 60)
    assert not s.planets["luna"]["depot"]
    s.field_planet = None
    run(s, 60)
    assert s.planets["luna"]["depot"]


# --- audio -------------------------------------------------------------------------------------
def test_music_moods_and_voice_render():
    pygame.init()
    from deepcycle.assets import DRILL_VARIANTS, Audio
    a = Audio({"master_volume": 0.5, "music_volume": 0.5, "sfx_volume": 0.5})
    if not a.enabled:
        return  # no mixer available at all on this machine
    assert all(f"drill{i}" in a.sounds for i in range(len(DRILL_VARIANTS)))
    a.finish_jobs()
    for name in ("klaxon_fast", "gate_warn", "gate_crit", "gate_stable", "gate_hum2", "lore", "build"):
        assert name in a.sounds
    a.music.set_mood("europa")
    a.finish_jobs()
    data = a.music.cache["europa"]
    assert len(data["pads"]) == 4 and data["bass"] is not None and len(data["plucks"]) >= 14
    for _ in range(240):
        a.update(1 / 60)
    assert a.music.playing and a.music.mood == "europa"
    h = a.speak("Hello, seventy-nine. You hold the drill the way I did.", "SIGNAL-79")
    a.finish_jobs()
    assert h.ready and 1.5 < h.duration < 14
