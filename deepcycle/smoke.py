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
    from .scenes.terminal import DECRYPT_TIME, MAIN, TABS, TerminalScene
    from .data.galaxies import galaxies_in, planets_in
    from .data.upgrades import FOLD_DRIVE
    from .data.lore import LOG_BY_ID
    from .world import structures as STR
    from .world.terrain import ARCHIVE, ORE0, PAD_HALF, SKY_ROWS
    from .data.ores import ORE_INDEX
    from .skilltree import get_tree
    from .scenes.title import TitleScene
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
        app.scene.mode = "slots"
        yield from wait(3)
        shot("01b_save_slots")
        app.scene.mode = "main"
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
        for nid in [n.id for n in tree.nodes if n.kind == "unique"]:
            for step in _path(tree, s.allocated, nid):
                cs.try_allocate(step)
        check(sum(1 for n in tree.nodes if n.kind == "unique" and n.id in s.allocated) == 150,
              "all 150 unique Outer Expanse nodes allocatable")
        cs.zoom = 1.0
        cs.cam_x, cs.cam_y = 60, 1460
        yield from wait(3)
        shot("20b_outer_expanse")
        cs.cam_x = cs.cam_y = 0
        cs.zoom = 0.21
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
        s.cores += 320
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
        ok, _ = sim.place_structure(s, "luna", "driver", None)
        check(ok, "mass driver registers")
        ok, _ = sim.place_structure(s, "mars", "gate", None)
        check(ok, "aether gate registers")
        for world in ("europa", "io"):
            sim.place_structure(s, world, "refinery", None)
            sim.place_structure(s, world, "battery", None)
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
        # --- narrative logs: recover, read, decrypt, play ----------------------------------------
        for where in ("luna", "luna", "mars", "relay"):
            sim.recover_log(s, where)
        check(len(s.lore["found"]) == 4, "logs recovered")
        term.set_tab("ARCHIVE")
        yield from wait(3)
        shot("33_archive_index")
        term.select_log("col_02")
        yield from wait(90)
        shot("34_archive_text")
        check("col_02" in s.lore["read"], "text log opens and is marked read")
        term.select_log("col_01")
        term.decrypting = DECRYPT_TIME
        yield from wait(90)
        shot("35_archive_decrypting")
        yield from wait(150)
        check("col_01" in s.lore["decrypted"], "encrypted audio record decrypts")
        term.voice = app.audio.speak(LOG_BY_ID["col_01"]["body"], LOG_BY_ID["col_01"]["speaker"])
        term.voice_started = False
        term.reveal = 0.0
        yield from wait(150)
        shot("36_archive_playback")
        if app.audio.enabled:
            check(term.voice_started, "audio record plays with synthesised voice")
        term.stop_playback()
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
        # --- field drones + surface outposts on Mars --------------------------------------------
        s.drones["owned"] = max(s.drones["owned"], 6)
        s.drones["assigned"] = {"mars": 6}
        app.switch(MiningScene(app, "mars"))
        yield from wait(3)
        m = app.scene
        m.show_help = False
        m.storm_t, m.storm_active = 999.0, 0.0
        check(s.field_planet == "mars" and len(m.swarm.agents) == 6, "drones board the rig on deploy")
        tr = m.terrain
        x = tr.pad_x + PAD_HALF + 4
        for y in range(1, SKY_ROWS + 8):
            tr.set(x, y, 0)
        for y in range(SKY_ROWS + 2, SKY_ROWS + 8):
            tr.set(x + 1, y, ORE0 + ORE_INDEX["iron"])
            tr.set(x - 1, y, ORE0 + ORE_INDEX["pyro"])
        tr.reveal(x, SKY_ROWS + 5, 6)
        m.rig.x, m.rig.y, m.rig.vx, m.rig.vy = x * 32 + 16, (SKY_ROWS + 7) * 32 + 5, 0.0, 0.0
        shot_taken = False
        for _ in range(1500):
            yield
            if not shot_taken and sum(1 for d in m.swarm.agents if d.state == "mine") >= 3:
                shot("47_drones_mining")
                shot_taken = True
            if m.swarm.deposited >= 6 and shot_taken:
                break
        check(m.swarm.deposited >= 3, "field drones laser-mine veins and haul to the depot")
        # build mode: place a refinery and a battery with the mouse
        m.rig.x, m.rig.y = tr.pad_x * 32 + 16, SKY_ROWS * 32 - 12
        m.rig.vx = m.rig.vy = 0.0
        yield from wait(90)
        _post_key(pygame.K_b)
        yield from wait(2)
        check(m.build_mode, "build mode opens")
        real_get_pos = pygame.mouse.get_pos
        try:
            for key, kind in ((pygame.K_1, "refinery"), (pygame.K_3, "battery")):
                _post_key(key)
                yield from wait(2)
                x0, g = STR.auto_site(tr, m.structures, kind)
                w, h = STR.size(kind)
                pos = (int((x0 + w // 2) * 32 + 8 - m.cam_x), int((g - h) * 32 - m.cam_y))
                pygame.mouse.get_pos = lambda p=pos: p
                yield from wait(3)
                if kind == "refinery":
                    shot("48_build_mode")
                before = sim.structure_count(m.pd, kind)
                _post_click(pos)
                yield from wait(3)
                check(sim.structure_count(m.pd, kind) == before + 1, f"{kind} placed from build mode")
        finally:
            pygame.mouse.get_pos = real_get_pos
        _post_key(pygame.K_b)
        m.pd["depot"]["iron"] = m.pd["depot"].get("iron", 0) + 40
        yield from wait(240)
        shot("49_mars_outpost")
        check(s.totals["outpost_refined"] > 0, "outpost refinery smelts on-site")
        # unique mechanic in the real scene: First Strike Doctrine (+3 on the first vein)
        ore_before = s.totals["ore"]
        tx, ty = m.rig.tile()
        m.first_strike = True
        tr.set(tx + 2, ty + 1, ORE0 + ORE_INDEX["iron"])
        m.break_tile(tx + 2, ty + 1)
        check(s.totals["ore"] - ore_before >= 4, "unique node mechanic fires in the mining scene")
        # archive cache in the ground
        before = len(s.lore["found"])
        tx, ty = m.rig.tile()
        tr.set(tx + 2, ty + 1, ARCHIVE)
        m.break_tile(tx + 2, ty + 1)
        check(len(s.lore["found"]) == before + 1, "drilling an archive cache recovers a log")
        # heat klaxon path
        m.rig.heat = m.st.max_heat * 0.95
        yield from wait(10)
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
        # --- save slots: a fresh contractor in slot 2 leaves slot 1 untouched ----------------------
        app.save_game()
        app.switch(TitleScene(app))
        yield from wait(3)
        title = app.scene
        title.mode = "slots"
        title.refresh_slots()
        yield from wait(3)
        shot("61_save_slots_used")
        title.new_game(2)
        yield from wait(5)
        check(app.state.slot == 2 and GameState.load(2).cycle == 1 and GameState.load(1).cycle == 2,
              "save slots are independent")
        # --- the long jump: galaxy jump licences, the Fold, the Concord ------------------------------
        u = app.state
        u.credits = 1e10
        u.completed_projects = [mp["key"] for mp in MEGAPROJECTS]
        for p in planets_in("sol"):
            if not u.planets[p.key]["unlocked"]:
                sim.unlock_planet(u, p.key)
        term = TerminalScene(app, "STAR MAP")
        app.switch(term)
        yield from wait(3)
        term.boot = 1.0
        detail = pygame.Rect(MAIN.x + 656, MAIN.y + 14, 386, MAIN.h - 14)
        action_btn = (detail.x + 14 + (detail.w - 28) // 2, detail.bottom - 140 + 23)
        real_get_pos = pygame.mouse.get_pos

        def click_at(pos):
            pygame.mouse.get_pos = lambda p=pos: p
            yield from wait(2)
            _post_click(pos)
            yield from wait(3)

        try:
            term.select_galaxy("andromeda")
            yield from wait(3)
            shot("70_star_map_uncharted_galaxy")
            yield from click_at(action_btn)
            check("andromeda" in u.galaxies, "jump licence bought from the star map")
            yield from wait(2)
            yield from click_at(action_btn)
            check(u.planets[term.selected_planet]["unlocked"] and term.selected_planet == "lumen",
                  "extraction licence bought in a new galaxy")
            for g in galaxies_in("prime"):
                sim.unlock_galaxy(u, g["key"])
                for p in planets_in(g["key"]):
                    sim.unlock_planet(u, p.key)
            check(u.fold_open, "licensing every Prime world opens the Fold")
            term.select_galaxy("aurelian")
            yield from wait(3)
            shot("71_star_map_second_sky")
            yield from click_at(action_btn)
            check(u.planets["kesh"]["unlocked"], "Second Sky world licensed from the star map")
            sim.unlock_planet(u, "vey")
            # Concord Exchange
            term.set_tab("CONCORD")
            u.concord["vault"]["skyiron"] = 60
            u.concord["ingots"]["skyiron"] = 5
            yield from wait(3)
            shot("72_concord_exchange")
            info = pygame.Rect(MAIN.x + 706, MAIN.y + 14, 336, 330)
            credits = u.credits
            yield from click_at((info.centerx, info.bottom - 30))
            check(not u.concord["vault"].get("skyiron") and u.credits > credits, "Concord Exchange buys Fold goods")
            # Logistics: route a Second Sky depot to Earth
            term.set_tab("LOGISTICS")
            yield from wait(2)
            worlds = u.unlocked_planets()
            heights = [138 if sim.is_fold(p.key) else 112 for p in worlds]
            idx = [p.key for p in worlds].index("kesh")
            area = pygame.Rect(MAIN.x, MAIN.y + 60, 610, MAIN.h - 60).inflate(-16, -30).move(0, 6)
            off = max(0, min(sum(heights) - area.h, sum(heights[:idx])))
            app.ui._scroll["depots"] = off
            row_y = area.y + sum(heights[:idx]) - off
            yield from wait(2)
            yield from click_at((area.x + 232 + 100, row_y + 108 + 11))
            check(u.planets["kesh"]["route"] == "earth", "Second Sky depot routed to Earth")
            shot("73_logistics_routes")
        finally:
            pygame.mouse.get_pos = real_get_pos
        u.fleet["engine"] = FOLD_DRIVE
        u.planets["kesh"]["depot"] = {"skyiron": 20}
        ok, _ = sim.dispatch(u, 0, "kesh")
        ship = u.fleet["ships"][0]
        check(ok and ship["dest"] == "earth", "Fold Drive freighter launches on the long Earth run")
        # Second Sky fieldwork: hidden pearls under a dark sky, and the Concord's moon
        for key in ("kesh", "hush"):
            app.switch(MiningScene(app, key))
            yield from wait(3)
            fm = app.scene
            fm.show_help = False
            yield from hold([pygame.K_s], 120)
            yield from hold([pygame.K_d], 40)
            yield from hold([pygame.K_s, pygame.K_d], 60)
            check(fm.fold and isinstance(app.scene, MiningScene), f"Second Sky world {key} runs")
            shot(f"74_{key}")
        app.save_game()
        check(GameState.load(2).fold_open, "the open Fold is saved")
        # --- stranded contractor: no credits, nothing in the vault ----------------------------------
        b = new_game()
        b.slot, b.tutorial_seen, b.credits = 3, True, 0.0
        b.planets["luna"].update(visited=True, depot={"iron": 30})
        b.planets["mars"].update(unlocked=True, visited=True, depot={"iron": 20})
        app.state = b
        term = TerminalScene(app, "LOGISTICS")
        app.switch(term)
        yield from wait(3)
        term.boot = 1.0
        area = pygame.Rect(MAIN.x, MAIN.y + 60, 610, MAIN.h - 60).inflate(-16, -30).move(0, 6)
        app.ui._scroll["depots"] = 0
        luna_row = pygame.Rect(area.x, area.y, area.w - 10, 104)
        mars_row = luna_row.move(0, 112)
        try:
            yield from click_at((luna_row.x + 95, luna_row.y + 69))
            check(b.fleet["ships"][0]["state"] == "outbound" and b.debt > 0, "a broke contractor dispatches on credit")
            shot("75_dispatch_on_credit")
            sell_btn = (mars_row.right - 118 + 54, mars_row.y + 17)
            yield from click_at(sell_btn)
            yield from click_at(sell_btn)
            check(not b.planets["mars"]["depot"] and b.credits > 0, "depot cargo sells on-site without a freighter")
        finally:
            pygame.mouse.get_pos = real_get_pos
        app.switch(MiningScene(app, "luna"))
        yield from wait(3)
        fm = app.scene
        fm.rig.hull, b.credits = 5.0, 0.0
        fm.service(0.5)
        check(fm.rig.hull > 5.0, "the pad patches a broke contractor's hull")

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
