"""Scripted, headless playthrough used by CI on Windows and Linux.

It drives the real App/main loop with synthetic input: digs on every planet,
opens every terminal tab, allocates Constellation nodes (incl. keystones),
exercises freighters, mass drivers, gates, drones, the refinery, contracts,
megaprojects and an Earth Rebirth, then round-trips the save file.
"""

import os
import sys
import tempfile
import traceback

import pygame


def _post_key(key, down=True):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN if down else pygame.KEYUP, key=key, mod=0, unicode="",
                                         scancode=0))


def _post_click(pos, button=1):
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=button))


def run_smoke(shot_dir=None) -> int:
    os.environ.setdefault("DEEPCYCLE_DATA_DIR", tempfile.mkdtemp(prefix="deepcycle-smoke-"))
    from .app import App
    from . import sim
    from .data.planets import PLANET_ORDER
    from .data.upgrades import MEGAPROJECTS, RIG_ORDER
    from .scenes.constellation import ConstellationScene
    from .scenes.mining import MiningScene
    from .scenes.terminal import TABS, TerminalScene
    from .skilltree import get_tree
    from .state import GameState, new_game

    if shot_dir:
        os.makedirs(shot_dir, exist_ok=True)
    report = {"frames": 0, "checks": []}

    app = App(fast=True, fullscreen=False)

    def shot(name):
        if shot_dir:
            pygame.image.save(app.screen, os.path.join(shot_dir, f"{name}.png"))

    def wait(n=1):
        for _ in range(n):
            yield

    def hold(keys, frames):
        for k in keys:
            _post_key(k, True)
        yield from wait(frames)
        for k in keys:
            _post_key(k, False)
        yield

    def check(cond, label):
        report["checks"].append((label, bool(cond)))
        if not cond:
            raise AssertionError(label)

    def script():
        yield from wait(20)
        shot("01_title")
        app.start(new_game())
        yield from wait(5)
        check(isinstance(app.scene, MiningScene), "new game starts on Luna")
        shot("02_field_manual")
        _post_key(pygame.K_RETURN)
        yield from wait(3)
        s = app.state
        mining = app.scene
        # --- dig on Luna ------------------------------------------------------------------
        yield from hold([pygame.K_s], 300)
        yield from hold([pygame.K_d], 90)
        yield from hold([pygame.K_s], 200)
        yield from hold([pygame.K_a], 120)
        shot("03_luna_dig")
        check(s.totals["tiles"] > 5, "rig drilled tiles")
        _post_key(pygame.K_q)
        _post_key(pygame.K_e)
        yield from wait(3)
        _post_key(pygame.K_e)
        _post_key(pygame.K_TAB)
        yield from wait(3)
        shot("04_contracts_overlay")
        _post_key(pygame.K_TAB)
        yield
        # pause menu + recall back to the pad
        _post_key(pygame.K_ESCAPE)
        yield from wait(2)
        shot("05_pause")
        mining.recall()
        yield from wait(30)
        check(mining.on_pad, "recall returns rig to the pad")
        # --- terminal: every tab ------------------------------------------------------------
        s.credits += 2_000_000
        s.insight += 1400
        for k in ("iron", "silicon", "ice", "titanium", "pyro", "graviton", "cryo", "biomerc", "chrono",
                  "darkmatter", "neutronium"):
            s.vault[k] = s.vault.get(k, 0) + 400
            s.ingots[k] = s.ingots.get(k, 0) + 600
        _post_key(pygame.K_RETURN)
        yield from wait(4)
        check(isinstance(app.scene, TerminalScene), "uplink opens terminal")
        term = app.scene
        for i, tab in enumerate(TABS):
            term.set_tab(tab)
            yield from wait(30 if i == 0 else 3)
            shot(f"1{i}_tab_{tab.lower().replace(' ', '_')}")
        # --- constellation: allocate a large connected chunk incl. all keystones --------------
        tree = get_tree()
        app.push(ConstellationScene(app))
        yield from wait(3)
        cs = app.scene
        targets = [n.id for n in tree.nodes if n.kind in ("keystone", "major", "mastery")]
        for nid in targets:
            path = _path(tree, s.allocated, nid)
            for step in path:
                cs.try_allocate(step)
        check(all(n.id in s.allocated for n in tree.nodes if n.kind == "keystone"), "all keystones allocated")
        cs.zoom = 0.3
        yield from wait(3)
        shot("20_constellation_overview")
        cs.zoom = 1.2
        cs.cam_x, cs.cam_y = -420, -300
        _post_key(pygame.K_SLASH)
        yield
        for ch in "drill":
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=0, unicode=ch, scancode=0))
        yield from wait(3)
        shot("21_constellation_zoom")
        app.pop()
        yield from wait(3)
        # meta constellation
        s.cores += 80
        app.push(ConstellationScene(app, meta=True))
        yield from wait(2)
        ms = app.scene
        for n in ms.tree.nodes:
            ms.try_allocate(n.id)
        for n in ms.tree.nodes:
            ms.try_allocate(n.id)
        yield from wait(2)
        shot("22_meta_constellation")
        app.pop()
        yield from wait(2)
        # --- workshop purchases --------------------------------------------------------------
        for _ in range(6):
            for key in RIG_ORDER:
                sim.buy_rig_upgrade(s, key)
            sim.buy_engine(s)
            sim.buy_bay(s)
            sim.buy_shield(s)
        for g in ("scanner", "percussion", "thermal", "anchor", "pressure", "preheater", "containment",
                  "phase_anchor", "radiation"):
            sim.buy_gear(s, g)
        sim.buy_fleet_gear(s, "autopilot")
        sim.buy_fleet_gear(s, "turrets")
        for _ in range(4):
            sim.buy_ship(s)
        for _ in range(6):
            sim.buy_drone(s)
        check(s.upgrades["drill"] == 5, "rig upgrades purchasable")
        check(s.drones["owned"] >= 6, "drones purchasable")
        # --- logistics ------------------------------------------------------------------------
        s.credits += 2_000_000
        for key in PLANET_ORDER:
            s.planets[key]["unlocked"] = True
        s.completed_projects = ["recycling_ring", "lunar_shield", "city_delta"]
        for key in PLANET_ORDER:
            s.planets[key]["visited"] = True
            s.planets[key]["depot"] = {"iron": 30, "titanium": 12, "graviton": 6}
        ok, _ = sim.build_driver(s, "luna")
        check(ok, "mass driver builds")
        ok, _ = sim.build_gate(s, "mars")
        check(ok, "aether gate builds")
        sim.set_gate_level(s, "mars", 4)
        for key in PLANET_ORDER:
            sim.assign_drone(s, key, +1)
        term.set_tab("LOGISTICS")
        yield from wait(240)
        shot("30_logistics_live")
        check(sum(1 for sh in s.fleet["ships"] if sh["state"] != "idle") > 0, "autopilot dispatches freighters")
        # refinery & market
        sim.queue_refine(s, "iron", 30)
        sim.sell(s, "silicon", 50)
        term.set_tab("VAULT")
        yield from wait(120)
        shot("31_vault_live")
        # contracts: accept and deliver everything we can
        sim.fill_board(s)
        for c in list(s.contracts["available"]):
            sim.accept_contract(s, c["id"])
        for c in list(s.contracts["active"]):
            sim.deliver_contract(s, c["id"])
        term.set_tab("CONTRACTS")
        yield from wait(5)
        shot("32_contracts")
        # --- every planet: deploy and dig ------------------------------------------------------
        for i, key in enumerate(PLANET_ORDER):
            app.switch(MiningScene(app, key))
            yield from wait(3)
            m = app.scene
            m.show_help = False
            m.storm_t = 0.1
            yield from hold([pygame.K_s], 150)
            yield from hold([pygame.K_d], 50)
            yield from hold([pygame.K_s, pygame.K_d], 80)
            yield from hold([pygame.K_w], 40)
            _post_key(pygame.K_f)
            _post_key(pygame.K_j)
            yield from wait(20)
            shot(f"4{i}_mining_{key}")
            check(not isinstance(app.scene, TerminalScene), f"{key} scene runs")
        # force the dramatic paths: graviton collapse, thermal detonation, death & respawn
        m = app.scene
        m.graviton_event(*m.rig.tile())
        m.rig.heat = 999
        yield from wait(5)
        m.damage(99999)
        yield from wait(200)
        check(not m.rig.dead, "rig respawns after destruction")
        # --- megaprojects & rebirth ----------------------------------------------------------------
        for mp in MEGAPROJECTS:
            for k, n in mp["needs"].items():
                s.ingots[k] = s.ingots.get(k, 0) + n * 3
            sim.supply_project(s, mp["key"])
        check(s.recovery >= 100, "megaprojects reach 100% recovery")
        app.switch(TerminalScene(app, "EARTH"))
        yield from wait(30)
        shot("50_earth")
        allocated_before = set(s.allocated)
        fresh = sim.rebirth(s)
        check(fresh is not None and fresh.cycle == 2, "rebirth starts cycle 2")
        check(fresh.allocated == allocated_before, "rebirth keeps skill nodes")
        app.state = fresh
        app.terrain_cache.clear()
        app.switch(TerminalScene(app, "EARTH"))
        yield from wait(5)
        # --- save / load round trip ---------------------------------------------------------------
        app.save_game()
        loaded = GameState.load()
        check(loaded is not None and loaded.cycle == 2 and loaded.allocated == fresh.allocated,
              "save/load round trip")
        app.switch(MiningScene(app, "luna"))
        yield from wait(30)
        shot("60_cycle2_luna")

    app.script = script()
    code = 0
    try:
        app.run(max_frames=20000)
        report["frames"] = app.frame
    except Exception:
        traceback.print_exc()
        code = 1
    finally:
        pygame.quit()
    passed = sum(1 for _, ok in report["checks"] if ok)
    for label, ok in report["checks"]:
        print(("  ok   " if ok else "  FAIL ") + label)
    print(f"smoke test: {passed}/{len(report['checks'])} checks passed in {report['frames']} frames "
          f"({sys.platform})")
    if code == 0 and app.script is not None:
        print("smoke test did not finish its script")
        code = 1
    return code


def _path(tree, allocated, target):
    """Shortest path of unallocated nodes from the allocated set to target (BFS)."""
    from collections import deque
    if target in allocated:
        return []
    prev = {n: None for n in allocated}
    q = deque(allocated)
    while q:
        cur = q.popleft()
        if cur == target:
            break
        for nb in tree.nodes[cur].neighbors:
            if nb not in prev:
                prev[nb] = cur
                q.append(nb)
    path = []
    cur = target
    while cur is not None and cur not in allocated:
        path.append(cur)
        cur = prev.get(cur)
    return list(reversed(path))
