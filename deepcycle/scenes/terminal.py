"""The old-school CRT rig terminal: uplink to Earth Command.

Tabs: CONTRACTS, LOGISTICS, VAULT (refinery & market), WORKSHOP, STAR MAP, EARTH, CODEX.
"""

import math
import random

import pygame

from .. import config as C
from .. import sim
from ..assets import VoiceHandle
from ..data import upgrades as U
from ..data.galaxies import (EARTH_ROUTE_MULT, EARTH_XENO_PRICE, GALAXY_BY_KEY, HOMEWORLD, UNIVERSES, galaxies_in,
                              planets_in)
from ..data.lore import LOG_BY_ID, THREAD_ORDER, THREADS, logs_for
from ..data.ores import ORE_BY_KEY, ORE_INDEX, ORES
from ..data.planets import PLANET_BY_KEY, PLANETS, mass_driver_allowed
from ..skilltree import BRANCHES, FLAG_TEXT, get_tree
from ..ui import fmt_num, fmt_time, lerp_color, scale_color
from .base import Scene

TABS = ["CONTRACTS", "LOGISTICS", "VAULT", "WORKSHOP", "STAR MAP", "EARTH", "CONCORD", "ARCHIVE", "CODEX"]
PLANET_NAMES = {p.key: p.name for p in PLANETS}
PLANET_NAMES.update({"relay": "relay calibrations", "concord": "Concord contracts"})
GLYPHS = "#$%&*+=?@[]{}<>/\\|~^01"


def star_map_layout(i, t, rect, n=7):
    """Sun, planet centre and orbit radii for planet ``i`` on the star map.

    Planets sway gently on the sunward-facing right half of their orbits instead of
    circling the sun, so they always stay inside ``rect`` (and never slide under the
    navigation buttons on the left)."""
    sun = (rect.x + 60, rect.centery)
    step = 1.0 / max(1, n - 1)
    r0 = 70 if n >= 7 else 96  # small galaxies: keep the first world clear of the star's glyph
    radius = r0 + i * (514 - r0) * step
    rx, ry = radius * 0.9, radius * 0.62
    ang = -0.9 + i * 1.6 * step + 0.07 * math.sin(t * 0.15 + i * 1.3)
    cx = sun[0] + math.cos(ang) * rx
    cy = sun[1] + math.sin(ang) * ry
    size = 8 + (i + 1) * 3
    cx = max(rect.x + size + 12, min(rect.right - size - 60, cx))
    cy = max(rect.y + size + 16, min(rect.bottom - size - 26, cy))
    return sun, (cx, cy), rx, ry


DECRYPT_TIME = 3.5
MAIN = pygame.Rect(226, 70, 1042, 612)


class TerminalScene(Scene):
    def __init__(self, app, tab=None):
        super().__init__(app)
        self.state = app.state
        self.tab = tab or getattr(app, "last_tab", "CONTRACTS")
        self.t = 0.0
        self.selected_planet = self.state.last_planet
        self.map_galaxy = PLANET_BY_KEY[self.selected_planet].galaxy
        self.codex_sel = 0
        self.confirm = None
        self.boot = 0.0
        self.music_mood = "terminal"
        self.archive_sel = None
        self.reveal = 0.0
        self.type_tick = 0.0
        self.decrypting = None
        self.voice = None
        self.voice_started = False
        sim.fill_board(self.state)

    # ------------------------------------------------------------------------------
    def handle(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    if self.confirm:
                        self.confirm = None
                    else:
                        self.deploy(self.state.last_planet)
                elif pygame.K_1 <= e.key <= pygame.K_9:
                    self.set_tab(TABS[e.key - pygame.K_1])
                elif e.key == pygame.K_c:
                    self.open_constellation()

    def set_tab(self, tab):
        if tab != self.tab:
            self.app.audio.play("click")
            self.stop_playback()
        self.tab = tab
        self.app.last_tab = tab
        self.confirm = None

    def stop_playback(self):
        self.app.audio.stop_voice()
        self.app.audio.loop("decrypt", False)
        self.voice = None
        self.voice_started = False
        self.decrypting = None

    def exit(self):
        self.stop_playback()

    def open_constellation(self, meta=False):
        from .constellation import ConstellationScene
        self.app.push(ConstellationScene(self.app, meta=meta))

    def deploy(self, key):
        from .mining import MiningScene
        if not self.state.planets[key]["unlocked"]:
            return
        self.app.audio.play("launch", 0.6)
        self.app.save_game()
        self.app.switch(MiningScene(self.app, key))

    def update(self, dt):
        self.t += dt
        self.boot = min(1.0, self.boot + dt * 2.5)
        if self.tab == "ARCHIVE":
            self.update_archive(dt)

    def result(self, res):
        ok, msg = res
        self.state.notify(msg, C.CRT if ok else C.RED, "coin" if ok else "error")
        return ok

    # ------------------------------------------------------------------------------
    def draw(self, surf):
        ui = self.app.ui
        surf.fill(C.BG)
        # faint grid
        for x in range(0, C.SCREEN_W, 40):
            pygame.draw.line(surf, (10, 22, 18), (x, 0), (x, C.SCREEN_H))
        for y in range(0, C.SCREEN_H, 40):
            pygame.draw.line(surf, (10, 22, 18), (0, y), (C.SCREEN_W, y))
        self.draw_header(surf)
        self.draw_nav(surf)
        getattr(self, "tab_" + self.tab.lower().replace(" ", "_"))(surf)
        # log ticker
        if self.state.log:
            text, col = self.state.log[0]
            ui.text(surf, "> " + text, (14, C.SCREEN_H - 26), 13, scale_color(col, 0.8))
        if self.app.settings.get("crt_effect", True):
            self.app.crt.draw(surf, 1 / 60)
        if self.boot < 1:
            h = int(C.SCREEN_H * (1 - self.boot))
            pygame.draw.rect(surf, (0, 0, 0), (0, C.SCREEN_H // 2 - h // 2, C.SCREEN_W, h))

    def draw_header(self, surf):
        ui = self.app.ui
        s = self.state
        pygame.draw.rect(surf, (8, 20, 16), (0, 0, C.SCREEN_W, 56))
        pygame.draw.line(surf, C.CRT_DIM, (0, 56), (C.SCREEN_W, 56))
        cursor = "_" if int(self.t * 2) % 2 == 0 else " "
        ui.text(surf, "C-79 RIG TERMINAL // UPLINK: EARTH COMMAND" + cursor, (16, 10), 20, C.CRT, bold=True)
        ui.text(surf, f"SLOT {s.slot}  |  CYCLE {s.cycle}  |  CONTRACTOR 79  |  SECTOR LINK {s.last_planet.upper()}",
                (16, 34), 12,
                C.CRT_DIM)
        items = [
            (f"{fmt_num(s.credits)} cr", C.GOLD),
            (f"INSIGHT {s.insight}", C.CYAN),
            (f"RELICS {len(s.relics)}", C.VIOLET),
            (f"EARTH {s.recovery:.0f}%", C.GREEN),
        ]
        if s.cores:
            items.append((f"CORES {s.cores}", (200, 150, 255)))
        if s.debt > 0:
            items.append((f"DEBT {fmt_num(s.debt)}", C.RED))
        x = C.SCREEN_W - 16
        for text, col in reversed(items):
            r = ui.text(surf, text, (x, 18), 17, col, anchor="topright", bold=True)
            x = r.left - 26

    def draw_nav(self, surf):
        ui = self.app.ui
        y = 70
        for i, tab in enumerate(TABS):
            label = f"{i + 1} {tab}"
            badge = ""
            if tab == "CONTRACTS":
                ready = sum(1 for c in self.state.contracts["active"] if sim.can_deliver(self.state, c))
                badge = f" ({ready}!)" if ready else ""
            elif tab == "ARCHIVE":
                unread = len(sim.unread_logs(self.state))
                badge = f" ({unread} new)" if unread else ""
            if ui.button(surf, (12, y, 200, 40), label + badge, selected=self.tab == tab, size=15):
                self.set_tab(tab)
            y += 46
        y += 8
        glow = 0.6 + 0.4 * math.sin(self.t * 3)
        col = lerp_color(C.CYAN, C.WHITE, glow * 0.3) if self.state.insight > 0 else C.CYAN
        if ui.button(surf, (12, y, 200, 52), "CONSTELLATION", color=col, size=16,
                     tooltip=[(f"Spend Insight on the {len(get_tree().nodes):,}-node skill web  [C]", C.CYAN)]):
            self.open_constellation()
        if self.state.insight:
            ui.text(surf, f"{self.state.insight} pts", (112, y + 44), 11, C.WHITE, anchor="center")
        y += 62
        lp = PLANET_BY_KEY[self.state.last_planet]
        if ui.button(surf, (12, y, 200, 52), f"DEPLOY: {lp.name.upper()}", color=C.GOLD, size=15,
                     tooltip="Return to the rig on this world  [ESC]"):
            self.deploy(lp.key)
        y += 62
        if ui.button(surf, (12, y, 200, 34), "SAVE & QUIT", color=C.RED, size=13):
            from .title import TitleScene
            self.app.save_game()
            self.app.switch(TitleScene(self.app))

    # ------------------------------------------------------------------------------
    # shared drawing helpers
    # ------------------------------------------------------------------------------
    def draw_cost(self, surf, pos, cost, size=13):
        """Draw '1,500 cr + 8 Ferrite Ingot' with affordability colouring; returns width."""
        ui = self.app.ui
        if cost is None:
            return 0
        credits, mats = cost
        x, y = pos
        x0 = x
        col = C.GOLD if self.state.credits >= credits else C.RED
        r = ui.text(surf, f"{fmt_num(credits)} cr", (x, y), size, col)
        x = r.right
        for k, n in mats.items():
            have = self.state.ingots.get(k, 0)
            col = C.CRT if have >= n else C.RED
            r = ui.text(surf, f"  +{n} {ORE_BY_KEY[k].ingot}", (x, y), size, col)
            x = r.right
        return x - x0

    def cost_tooltip(self, cost):
        if cost is None:
            return []
        credits, mats = cost
        lines = [(f"{credits:,} credits (have {int(self.state.credits):,})",
                  C.GOLD if self.state.credits >= credits else C.RED)]
        for k, n in mats.items():
            have = self.state.ingots.get(k, 0)
            lines.append((f"{n} x {ORE_BY_KEY[k].ingot} (have {have})", C.CRT if have >= n else C.RED))
        return lines

    def ore_chip(self, surf, x, y, key, size=10):
        """Colour chip for an ore; depot keys ending in ':i' (outpost-refined ingots) get a gold rim."""
        ingot = key.endswith(":i")
        o = ORE_BY_KEY[sim.base_key(key)]
        pygame.draw.rect(surf, o.color, (x, y, size, size))
        pygame.draw.rect(surf, C.GOLD if ingot else o.accent, (x, y, size, size), 2 if ingot else 1)

    # ==================================================================================
    # CONTRACTS
    # ==================================================================================
    def tab_contracts(self, surf):
        ui = self.app.ui
        s = self.state
        st = s.stats()
        left = pygame.Rect(MAIN.x, MAIN.y + 14, 508, MAIN.h - 14)
        right = pygame.Rect(MAIN.x + 524, MAIN.y + 14, 518, MAIN.h - 14)
        ui.panel(surf, left, "CONTRACT BOARD")
        ui.panel(surf, right, f"ACTIVE CONTRACTS  {len(s.contracts['active'])}/{st.contract_slots}")
        refresh = sim.board_refresh_cost(s)
        if ui.button(surf, (left.right - 170, left.y + 12, 158, 26), f"REFRESH  -{refresh} cr", size=12,
                     enabled=s.credits >= refresh, tooltip="Replace every offer on the board"):
            sim.refresh_board(s)
        ui.text(surf, "Offers expire. Factions pay on completion.", (left.x + 14, left.y + 18), 12, C.CRT_DIM)
        # available
        area = pygame.Rect(left.x + 8, left.y + 48, left.w - 16, left.h - 56)
        cards = s.contracts["available"]
        h = 112
        off = ui.scroll("board", area, len(cards) * h)
        ui.push_clip(surf, area)
        full = len(s.contracts["active"]) >= st.contract_slots
        for i, c in enumerate(list(cards)):
            r = pygame.Rect(area.x, area.y + i * h - off, area.w - 8, h - 8)
            self.draw_contract_card(surf, r, c, False)
            if ui.button(surf, (r.right - 106, r.bottom - 34, 96, 26), "ACCEPT", enabled=not full, size=13,
                         tooltip="No free slots" if full else None):
                self.result(sim.accept_contract(s, c["id"]))
        ui.pop_clip(surf)
        # active
        area = pygame.Rect(right.x + 8, right.y + 18, right.w - 16, right.h - 26)
        cards = s.contracts["active"]
        off = ui.scroll("active", area, len(cards) * (h + 8))
        ui.push_clip(surf, area)
        if not cards:
            ui.wrapped(surf, "No active contracts. Accept offers from the board. Delivery contracts are paid "
                             "from the Earth Vault (Concord contracts from the Concord Exchange); harvest, "
                             "salvage and calibration contracts are completed in the field.",
                       (area.x + 8, area.y + 8, area.w - 16, 200), 14, C.GREY)
        for i, c in enumerate(list(cards)):
            r = pygame.Rect(area.x, area.y + i * (h + 8) - off, area.w - 8, h)
            self.draw_contract_card(surf, r, c, True)
            if c["kind"] in ("delivery", "refined", "concord"):
                ok = sim.can_deliver(s, c)
                store = {"delivery": s.vault, "refined": s.ingots, "concord": s.concord["vault"]}[c["kind"]]
                have = store.get(c["ore"], 0)
                where = "concord" if c["kind"] == "concord" else "vault"
                ui.text(surf, f"{where}: {have}/{c['qty']}", (r.x + 12, r.bottom - 28), 13,
                        C.CRT if ok else C.AMBER)
                if ui.button(surf, (r.right - 214, r.bottom - 34, 100, 26), "DELIVER", enabled=ok, color=C.GOLD,
                             size=13, sound="coin"):
                    sim.deliver_contract(s, c["id"])
            elif c["kind"] in ("harvest", "salvage"):
                ui.bar(surf, (r.x + 12, r.bottom - 24, 200, 8), c["progress"] / c["qty"], C.CRT_MID)
                ui.text(surf, f"{c['progress']}/{c['qty']}", (r.x + 220, r.bottom - 28), 13, C.WHITE)
            if self.confirm == ("abandon", c["id"]):
                if ui.button(surf, (r.right - 106, r.bottom - 34, 96, 26), "CONFIRM?", color=C.RED, size=12):
                    sim.abandon_contract(s, c["id"])
                    self.confirm = None
            elif ui.button(surf, (r.right - 106, r.bottom - 34, 96, 26), "ABANDON", color=C.RED, size=12):
                self.confirm = ("abandon", c["id"])
        ui.pop_clip(surf)

    def draw_contract_card(self, surf, r, c, active):
        ui = self.app.ui
        black = c.get("black")
        edge = C.RED if black else (C.CRT_MID if active else C.CRT_DIM)
        pygame.draw.rect(surf, (14, 24, 22) if not black else (30, 12, 12), r)
        pygame.draw.rect(surf, edge, r, 1)
        fac, fcol = sim.FACTIONS.get(c.get("faction"), ("?", C.WHITE))
        ui.text(surf, fac, (r.x + 12, r.y + 8), 12, fcol, bold=True)
        tier_col = C.TIER_COLORS.get(c["tier"], C.WHITE)
        ui.text(surf, f"T{c['tier']}", (r.right - 12, r.y + 8), 12, tier_col, anchor="topright", bold=True)
        lines = ui.wrap(sim.contract_title(c), r.w - 24, 15)
        for j, line in enumerate(lines[:2]):
            ui.text(surf, line, (r.x + 12, r.y + 26 + j * 18), 15, C.WHITE)
        reward = int(c["reward_cr"] * (1 + self.state.stats()["contract_payout"]))
        rtext = f"+{reward:,} cr   +{c['reward_insight']} insight" + ("   +RELIC" if c.get("relic") else "")
        ui.text(surf, rtext, (r.x + 12, r.y + 64), 13, C.GOLD)
        timer = c.get("deadline") if active else c.get("expires")
        if timer is not None:
            ui.text(surf, ("DEADLINE " if active else "expires ") + fmt_time(timer), (r.right - 44, r.y + 8), 12,
                    C.RED if timer < 60 else C.GREY, anchor="topright")
        if r.collidepoint(self.app.ui.mouse) and self.app.ui._in_clip(self.app.ui.mouse):
            self.app.ui.tooltip([(sim.contract_title(c), C.WHITE), (sim.contract_brief(c), C.GREY)])

    # ==================================================================================
    # LOGISTICS
    # ==================================================================================
    def tab_logistics(self, surf):
        ui = self.app.ui
        s = self.state
        st = s.stats()
        # phase strip
        phases = [
            ("PHASE 1", "Freighter Cargo Ships", True),
            ("PHASE 2", "Kinetic Mass Drivers", st.has("lic:mass_driver")),
            ("PHASE 3", "Quantum Teleportation", st.has("lic:gate")),
        ]
        x = MAIN.x
        for i, (a, b, on) in enumerate(phases):
            r = pygame.Rect(x, MAIN.y, 320, 38)
            pygame.draw.rect(surf, scale_color(C.CRT, 0.18) if on else (14, 16, 18), r)
            pygame.draw.rect(surf, C.CRT if on else C.GREY_DIM, r, 1)
            ui.text(surf, a, (r.x + 10, r.y + 4), 12, C.GOLD if on else C.GREY, bold=True)
            ui.text(surf, b, (r.x + 10, r.y + 19), 13, C.WHITE if on else C.GREY)
            if i < 2:
                ui.text(surf, ">>", (r.right + 12, r.y + 10), 16, C.CRT_DIM)
            x += 360
        # depots
        dep = pygame.Rect(MAIN.x, MAIN.y + 60, 610, MAIN.h - 60)
        if sim.short_on_fuel(s):
            ui.panel(surf, dep, "PLANETARY DEPOTS // SHORT ON FUEL: DISPATCH ON CREDIT OR SELL ON-SITE",
                     title_color=C.AMBER)
        else:
            ui.panel(surf, dep, "PLANETARY DEPOTS")
        area = dep.inflate(-16, -30).move(0, 6)
        planets = s.unlocked_planets()
        heights = [138 if sim.is_fold(p.key) else 112 for p in planets]
        off = ui.scroll("depots", area, sum(heights))
        ui.push_clip(surf, area)
        idle = sim.first_idle_ship(s)
        top = area.y - off
        for i, p in enumerate(planets):
            pd = s.planets[p.key]
            r = pygame.Rect(area.x, top, area.w - 10, heights[i] - 8)
            top += heights[i]
            if r.bottom < area.y or r.y > area.bottom:
                continue
            pygame.draw.rect(surf, (12, 22, 20), r)
            pygame.draw.rect(surf, C.CRT_DIM, r, 1)
            pygame.draw.circle(surf, p.orbit_color, (r.x + 18, r.y + 18), 9)
            ui.text(surf, f"{p.name.upper()}  T{p.tier}", (r.x + 34, r.y + 8), 15, C.WHITE, bold=True)
            depot = pd["depot"]
            units = sim.depot_units(depot)
            ui.text(surf, f"{units} units  {sim.depot_weight(depot):.0f} t  ~{fmt_num(sim.depot_value(depot))} cr",
                    (r.x + 220, r.y + 10), 13, C.CRT if units else C.GREY)
            cx = r.x + 34
            for k, n in sorted(depot.items(), key=lambda kv: -kv[1])[:6]:
                self.ore_chip(surf, cx, r.y + 34, k)
                t = ui.text(surf, f"{n}", (cx + 14, r.y + 31), 12, C.WHITE)
                cx = t.right + 10
            if not pd["visited"]:
                ui.text(surf, "not yet surveyed - deploy the rig here first", (r.x + 34, r.y + 31), 12, C.GREY)
            outpost = [f"{sim.structure_count(pd, k)} {U.STRUCTURES[k]['name'].split()[-1].lower()}"
                       for k in ("refinery", "battery") if sim.structure_count(pd, k)]
            if outpost:
                ui.text(surf, "OUTPOST: " + ", ".join(outpost), (r.right - 10, r.y + 31), 11, C.TEAL,
                        anchor="topright")
            # freighter dispatch
            fuel = sim.fuel_cost(s, p.key)
            by = r.y + 56
            fold = sim.is_fold(p.key)
            drive_ok = not fold or s.fleet["engine"] >= U.FOLD_DRIVE
            trip = 2 * p.travel / sim.route_speed(s, p.key) * sim.route_mult(s, p.key)
            home = "the Concord Exchange" if sim.freight_dest(s, p.key) == "concord" else "Earth"
            tip = [f"Send the next idle freighter to {p.name}, hauling to {home}.",
                   f"Round trip ~{fmt_time(trip)}"]
            if not drive_ok:
                tip.append(("Needs Fold Drives (Workshop > Fleet)", C.RED))
            on_credit = units > 0 and s.credits < fuel
            if on_credit:
                block = sim.advance_block(s, p.key)
                short = fuel - int(s.credits)
                label, enabled = "DISPATCH ON CREDIT", idle is not None and drive_ok and block is None
                tip += [(f"Fuel costs {fuel} cr. Earth Command fronts the {short} cr you're missing "
                         f"(+{U.FUEL_ADVANCE_FEE:.0%} fee).", C.AMBER),
                        f"{U.DEBT_REPAY_SHARE:.0%} of every later payment goes to repaying it."]
                if block:
                    tip.append((f"Unavailable: {block}", C.RED))
            else:
                label, enabled = f"DISPATCH  -{fuel} cr", idle is not None and units > 0 and drive_ok
            if ui.button(surf, (r.x + 10, by, 170, 26), label, size=12, enabled=enabled,
                         color=C.AMBER if on_credit else C.CRT, tooltip=tip):
                self.result(sim.dispatch(s, idle, p.key, advance=on_credit))
                idle = sim.first_idle_ship(s)
            if units:
                sx = pygame.Rect(r.right - 118, r.y + 6, 108, 22)
                worth = sim.on_site_value(s, p.key)
                if self.confirm == ("onsite", p.key):
                    if ui.button(surf, sx, "CONFIRM SALE", size=11, color=C.RED, sound="coin"):
                        self.result(sim.sell_on_site(s, p.key))
                        self.confirm = None
                elif ui.button(surf, sx, "SELL ON-SITE", size=11, color=C.GOLD,
                               tooltip=[("Local salvage broker", C.GOLD),
                                        f"Sells this depot's cargo where it stands for ~{fmt_num(worth)} cr: "
                                        f"{U.ON_SITE_SALE_RATE:.0%} of the "
                                        f"{'Concord' if fold else 'Earth'} market price.",
                                        "No freighter or fuel needed. A last resort when you're out of credits."]):
                    self.confirm = ("onsite", p.key)
            if fold:
                ry = r.y + 108
                route = sim.freight_dest(s, p.key)
                ui.text(surf, "ROUTE", (r.x + 10, ry + 3), 11, C.CRT_DIM, bold=True)
                if ui.button(surf, (r.x + 56, ry, 170, 22), "CONCORD (1x)", size=11, selected=route == "concord",
                             color=C.TEAL, tooltip=[("Concord Exchange, Aurelion", C.TEAL),
                                                    "Short haul. The Vaskari pay their everyday local price.",
                                                    "Mass drivers and gates in the Second Sky always feed "
                                                    "the Concord."]):
                    pd["route"] = "concord"
                if ui.button(surf, (r.x + 232, ry, 200, 22),
                             f"EARTH ({EARTH_XENO_PRICE:.0f}x, {EARTH_ROUTE_MULT:g}x time)", size=11,
                             selected=route == "earth", color=C.GOLD,
                             tooltip=[("The long haul home", C.GOLD),
                                      f"Freighters take {EARTH_ROUTE_MULT:g}x as long and burn "
                                      f"{EARTH_ROUTE_MULT:g}x the fuel, but Earth pays "
                                      f"{EARTH_XENO_PRICE:.0f}x for goods from another universe."]):
                    pd["route"] = "earth"
                if not drive_ok:
                    ui.text(surf, "NEEDS FOLD DRIVES", (r.right - 10, ry + 4), 11, C.RED, anchor="topright",
                            bold=True)
            if s.fleet.get("autopilot"):
                if ui.button(surf, (r.x + 186, by, 90, 26), "AUTO ON" if pd.get("auto", True) else "AUTO OFF",
                             size=12, selected=pd.get("auto", True), tooltip="Autopilot schedules for this depot"):
                    pd["auto"] = not pd.get("auto", True)
            # mass driver
            dx = r.x + 284
            n_drv = sim.structure_count(pd, "driver")
            if n_drv:
                ui.text(surf, f"{n_drv}x MASS DRIVER", (dx, by - 2), 12, C.GOLD, bold=True)
                ui.text(surf, f"{U.DRIVER_RATE * n_drv:.1f} t/s  miss {sim.driver_miss_chance(s) * 100:.0f}%",
                        (dx, by + 13), 11, C.CRT)
            elif st.has("lic:mass_driver") and mass_driver_allowed(p.key):
                ui.text(surf, "MASS DRIVER", (dx, by - 2), 12, C.GOLD, bold=True)
                ui.text(surf, "build on-site: [B]", (dx, by + 13), 11, C.CRT_DIM)
                if ui.hover(pygame.Rect(dx, by - 2, 130, 30)):
                    ui.tooltip(["Deploy to this world and press [B] on the surface to place a Mass-Driver "
                                "Cannon."] + self.cost_tooltip(U.MASS_DRIVER_COST))
            # gate
            gx = r.x + 426
            gate = pd.get("gate")
            if gate:
                lvl = gate.get("level", 0)
                offline = gate.get("offline", 0) > 0
                ui.text(surf, "AETHER GATE" + (" OFFLINE" if offline else ""), (gx, r.y + 56), 12,
                        C.RED if offline else C.VIOLET, bold=True)
                if ui.button(surf, (gx, r.y + 74, 24, 22), "-", size=13, sound="gate_down", enabled=lvl > 0):
                    sim.set_gate_level(s, p.key, lvl - 1)
                ui.text(surf, f"L{lvl}", (gx + 38, r.y + 77), 13, C.WHITE, anchor="midtop")
                if ui.button(surf, (gx + 52, r.y + 74, 24, 22), "+", size=13, sound="gate_up",
                             enabled=lvl < len(U.GATE_LEVELS) - 1):
                    sim.set_gate_level(s, p.key, lvl + 1)
                stab = gate.get("stability", 100)
                ui.bar(surf, (gx + 84, r.y + 78, 64, 8), stab / 100, lerp_color(C.RED, C.VIOLET, stab / 100),
                       marker=0.6)
                decay = sim.gate_decay(s, stab)
                ui.text(surf, f"{U.GATE_LEVELS[lvl] * (1 + st['gate_throughput']):.0f}t/s -{decay * 100:.0f}%",
                        (gx + 84, r.y + 88), 10, C.AMBER if decay else C.GREY)
                if ui.hover(pygame.Rect(gx, r.y + 54, 150, 50)):
                    ui.tooltip([("Aether Gate", C.VIOLET),
                                f"Stability {stab:.0f}% (equilibrium {sim.gate_equilibrium(s, lvl, p.key):.0f}%)",
                                "Battery Stations on this world raise the equilibrium.",
                                "Below 60% stability, Quantum Decay destroys 10-50% of transfers.",
                                "Below 15%, a Resonance Shockwave may knock the gate offline and "
                                "damage the depot."])
            elif st.has("lic:gate"):
                ui.text(surf, "AETHER GATE", (gx, by - 2), 12, C.VIOLET, bold=True)
                ui.text(surf, "build ring on-site: [B]", (gx, by + 13), 11, C.CRT_DIM)
                if ui.hover(pygame.Rect(gx, by - 2, 150, 30)):
                    ui.tooltip(["Deploy to this world and press [B] on the surface to raise an Aether Gate Ring."]
                               + self.cost_tooltip(U.GATE_COST))
        ui.pop_clip(surf)
        # fleet
        fl = pygame.Rect(MAIN.x + 626, MAIN.y + 60, 416, 330)
        ui.panel(surf, fl, f"FREIGHTER FLEET  ({len(s.fleet['ships'])})")
        eng = U.ENGINES[s.fleet["engine"]]["name"]
        ui.text(surf, f"{eng} drives | bay {sim.ship_capacity(s):.0f} t | re-entry loss "
                      f"{(0 if st.has('ks:dropship') else st.reentry) * 100:.0f}%", (fl.x + 12, fl.y + 14), 12,
                C.CRT_DIM)
        area = pygame.Rect(fl.x + 8, fl.y + 34, fl.w - 16, fl.h - 42)
        if s.debt > 0:
            area = pygame.Rect(fl.x + 8, fl.y + 64, fl.w - 16, fl.h - 72)
            ui.text(surf, f"FUEL ADVANCES OWED: {fmt_num(s.debt)} cr", (fl.x + 12, fl.y + 38), 12, C.RED, bold=True)
            if ui.button(surf, (fl.right - 112, fl.y + 33, 100, 24), "REPAY NOW", size=11, color=C.GOLD,
                         enabled=s.credits >= 1, sound="coin",
                         tooltip=[f"Pay down the advance from your {fmt_num(s.credits)} cr on hand.",
                                  f"Until it's repaid, Earth Command keeps {U.DEBT_REPAY_SHARE:.0%} "
                                  "of every payment."]):
                paid = s.repay_debt()
                s.notify(f"Repaid {fmt_num(paid)} cr of fuel advances", C.GOLD, "coin")
        ships = s.fleet["ships"]
        off = ui.scroll("fleet", area, len(ships) * 46)
        ui.push_clip(surf, area)
        for i, ship in enumerate(ships):
            y = area.y + i * 46 - off
            ui.text(surf, ship["name"], (area.x + 4, y + 2), 14, C.WHITE, bold=True)
            if ship["state"] == "idle":
                ui.text(surf, "IDLE // Earth Orbital Hub", (area.x + 170, y + 3), 12, C.GREY)
            else:
                p = PLANET_BY_KEY[ship["planet"]]
                frac = 1 - ship["t"] / max(0.01, ship["total"])
                hub = "AURELION" if ship.get("dest") == "concord" else "EARTH"
                if ship["state"] == "outbound":
                    text = f"OUTBOUND -> {p.name}  {fmt_time(ship['t'])}"
                    col = C.AMBER
                else:
                    text = (f"{hub} <- {p.name} [{int(sum(ship['cargo'].values()))}u]  "
                            f"{fmt_time(ship['t'])}")
                    col = C.TEAL if hub == "AURELION" else C.CRT
                ui.text(surf, text, (area.x + 170, y + 3), 12, col)
                ui.bar(surf, (area.x + 4, y + 24, area.w - 20, 6), frac, col)
        ui.pop_clip(surf)
        # drones
        dr = pygame.Rect(MAIN.x + 626, MAIN.y + 406, 416, MAIN.h - 406)
        owned = s.drones["owned"]
        used = sum(s.drones["assigned"].values())
        ui.panel(surf, dr, f"MINING DRONES  {used}/{owned} assigned  (cap {sim.max_drones(s)})")
        if not st.has("lic:drones") and owned == 0:
            ui.wrapped(surf, "Unlock the Drone Bay License in the Swarms (blue) branch of the Constellation, then "
                             "buy drones in the Workshop. Drones mine passively into planetary depots.",
                       (dr.x + 14, dr.y + 20, dr.w - 28, 120), 13, C.GREY)
            return
        sites = [p for p in s.unlocked_planets() if s.planets[p.key]["visited"]]
        area = pygame.Rect(dr.x + 6, dr.y + 16, dr.w - 12, dr.h - 22)
        off = ui.scroll("drones", area, len(sites) * 26)
        ui.push_clip(surf, area)
        for i, p in enumerate(sites):
            y = area.y + 2 + i * 26 - off
            if y + 24 < area.y or y > area.bottom:
                continue
            n = s.drones["assigned"].get(p.key, 0)
            ui.text(surf, p.name, (dr.x + 14, y + 4), 13, C.WHITE)
            if ui.button(surf, (dr.x + 150, y, 26, 22), "-", size=13):
                sim.assign_drone(s, p.key, -1)
            ui.text(surf, str(n), (dr.x + 196, y + 3), 14, C.WHITE, anchor="midtop")
            if ui.button(surf, (dr.x + 214, y, 26, 22), "+", size=13, enabled=used < owned):
                sim.assign_drone(s, p.key, +1)
            ui.text(surf, f"{n * sim.drone_rate(s, p.key) * 60:.1f} u/min", (dr.x + 254, y + 4), 12, C.CRT_DIM)
        ui.pop_clip(surf)

    # ==================================================================================
    # VAULT
    # ==================================================================================
    def tab_vault(self, surf):
        ui = self.app.ui
        s = self.state
        st = s.stats()
        left = pygame.Rect(MAIN.x, MAIN.y + 14, 690, MAIN.h - 14)
        ui.panel(surf, left, "EARTH VAULT // MARKET")
        cols = [(left.x + 14, "MATERIAL"), (left.x + 210, "RAW"), (left.x + 262, "PRICE"),
                (left.x + 330, "INGOTS"), (left.x + 394, "PRICE")]
        for x, h in cols:
            ui.text(surf, h, (x, left.y + 14), 12, C.CRT_DIM, bold=True)
        area = pygame.Rect(left.x + 6, left.y + 34, left.w - 12, left.h - 84)
        keys = [o.key for o in ORES if s.vault.get(o.key, 0) or s.ingots.get(o.key, 0)]
        off = ui.scroll("vault", area, len(keys) * 40)
        ui.push_clip(surf, area)
        if not keys:
            ui.wrapped(surf, "The vault is empty. Mine ore, unload it at the pad, then dispatch freighters from "
                             "LOGISTICS to haul your depots home.", (area.x + 10, area.y + 10, area.w - 20, 100), 14,
                       C.GREY)
        for i, k in enumerate(keys):
            o = ORE_BY_KEY[k]
            y = area.y + i * 40 - off
            if i % 2 == 0:
                pygame.draw.rect(surf, (12, 20, 18), (area.x, y, area.w - 8, 38))
            self.ore_chip(surf, area.x + 8, y + 13, k, 12)
            ui.text(surf, o.name, (area.x + 26, y + 4), 13, C.WHITE)
            ui.text(surf, o.ingot or "-", (area.x + 26, y + 20), 11, C.CRT_DIM)
            raw, ing = s.vault.get(k, 0), s.ingots.get(k, 0)
            ui.text(surf, str(raw), (left.x + 210, y + 10), 14, C.WHITE if raw else C.GREY)
            ui.text(surf, f"{sim.price(s, k):.0f}", (left.x + 262, y + 10), 13, C.GOLD)
            ui.text(surf, str(ing), (left.x + 330, y + 10), 14, C.WHITE if ing else C.GREY)
            if o.ingot:
                ui.text(surf, f"{sim.price(s, k, True):.0f}", (left.x + 394, y + 10), 13, C.GOLD)
            bx = left.x + 450
            if o.ingot and ui.button(surf, (bx, y + 6, 54, 26), "REF10", size=11, enabled=raw > 0, color=C.TEAL,
                                     tooltip=f"Queue 10 {o.name} for refining"):
                sim.queue_refine(s, k, 10)
            if o.ingot and ui.button(surf, (bx + 58, y + 6, 54, 26), "REF ALL", size=11, enabled=raw > 0,
                                     color=C.TEAL):
                sim.queue_refine(s, k, raw)
            if ui.button(surf, (bx + 116, y + 6, 54, 26), "SELL R", size=11, enabled=raw > 0, color=C.GOLD,
                         sound="coin", tooltip=f"Sell all raw for ~{fmt_num(sim.price(s, k) * raw)} cr"):
                got = sim.sell(s, k, raw)
                s.notify(f"Sold {raw} {o.name} for {fmt_num(got)} cr", C.GOLD)
            if ui.button(surf, (bx + 174, y + 6, 54, 26), "SELL I", size=11, enabled=ing > 0, color=C.GOLD,
                         sound="coin", tooltip=f"Sell all ingots for ~{fmt_num(sim.price(s, k, True) * ing)} cr"):
                got = sim.sell(s, k, ing, True)
                s.notify(f"Sold {ing} {o.ingot} for {fmt_num(got)} cr", C.GOLD)
        ui.pop_clip(surf)
        ui.wrapped(surf, "Prices drift over time and sag when you flood the market. Refined ingots are worth "
                         f"{1.9 * (1 + st['ingot_value']):.2f}x raw and are needed for upgrades and megaprojects.",
                   (left.x + 14, left.bottom - 44, left.w - 28, 36), 11, C.CRT_DIM)
        # refinery
        rf = pygame.Rect(MAIN.x + 706, MAIN.y + 14, 336, 360)
        ui.panel(surf, rf, f"REFINERY  ({st.refine_lines} line{'s' if st.refine_lines > 1 else ''})")
        q = s.refinery["queue"]
        y = rf.y + 18
        if not q:
            ui.text(surf, "Smelters idle.", (rf.x + 14, y), 13, C.GREY)
        if st.has("ks:coldsmelt"):
            ui.text(surf, "COLD-SMELTING MATRIX ACTIVE", (rf.x + 14, rf.bottom - 24), 11, C.TEAL, bold=True)
        for i, e in enumerate(q[:9]):
            o = ORE_BY_KEY[e["ore"]]
            active = i < st.refine_lines
            ui.text(surf, f"{e['n']} x {o.ingot}", (rf.x + 14, y), 13, C.WHITE if active else C.GREY)
            if active:
                ui.bar(surf, (rf.x + 14, y + 18, 230, 6), e["p"], C.TEAL)
                ui.text(surf, f"{sim.refine_time(s, e['ore']):.1f}s/u", (rf.x + 252, y + 14), 11, C.CRT_DIM)
            else:
                ui.text(surf, "queued", (rf.x + 252, y + 2), 11, C.GREY)
            if ui.button(surf, (rf.right - 34, y, 22, 20), "x", size=12, color=C.RED):
                sim.cancel_refine(s, i)
            y += 34
        # keystone actions
        ks = pygame.Rect(MAIN.x + 706, MAIN.y + 390, 336, MAIN.h - 390)
        ui.panel(surf, ks, "TRANSMUTATION")
        y = ks.y + 18
        any_ks = False
        if st.has("ks:alchemy"):
            any_ks = True
            if ui.button(surf, (ks.x + 14, y, ks.w - 28, 34), "SUBATOMIC ALCHEMY", color=C.TEAL, size=13,
                         tooltip=["150 raw Ferrite + 150 raw Silicon -> 1 Chrono-Ferrite"]):
                self.result(sim.alchemy(s))
            y += 42
        if st.has("ks:singularity"):
            any_ks = True
            if ui.button(surf, (ks.x + 14, y, ks.w - 28, 34), "SINGULARITY FURNACE", color=C.VIOLET, size=13,
                         tooltip=["100 raw Tier 1-2 materials -> 1 random rare ingot"]):
                self.result(sim.singularity_furnace(s))
            y += 42
        if not any_ks:
            ui.wrapped(surf, "Teal-branch keystones (Subatomic Alchemy, Singularity Furnace) add transmutation "
                             "recipes here.", (ks.x + 14, y, ks.w - 28, 80), 12, C.GREY)
        total_raw = sum(sim.price(s, k) * n for k, n in s.vault.items())
        if s.vault and ui.button(surf, (ks.x + 14, ks.bottom - 46, ks.w - 28, 32),
                                 f"SELL ALL RAW  ~{fmt_num(total_raw)} cr", color=C.GOLD, size=13, sound="coin"):
            got = sum(sim.sell(s, k, n) for k, n in list(s.vault.items()))
            s.notify(f"Liquidated raw stock for {fmt_num(got)} cr", C.GOLD)

    # ==================================================================================
    # CONCORD
    # ==================================================================================
    def tab_concord(self, surf):
        ui = self.app.ui
        s = self.state
        st = s.stats()
        if not s.fold_open:
            p = pygame.Rect(MAIN.x, MAIN.y + 14, MAIN.w, MAIN.h - 14)
            ui.panel(surf, p, "CONCORD EXCHANGE // NO SIGNAL", title_color=C.GREY)
            have, total = sim.prime_progress(s)
            ui.text(surf, "THE FOLD IS SEALED", (p.centerx, p.y + 120), 30, C.VIOLET, anchor="center", bold=True)
            ui.wrapped(surf, "Deep-space survey keeps picking up a carrier wave from beneath the Magellan Wells: "
                             "a seam in the dark between galaxies. Earth Command believes it opens onto another "
                             "universe, and that it will only resolve for a contractor holding extraction rights "
                             "to every world in this one.", (p.x + 160, p.y + 160, p.w - 320, 120), 15, C.CRT_MID)
            ui.text(surf, f"PRIME WORLDS LICENSED  {have}/{total}", (p.centerx, p.y + 300), 16, C.WHITE,
                    anchor="center", bold=True)
            ui.bar(surf, (p.centerx - 260, p.y + 322, 520, 14), have / total, C.VIOLET)
            ui.wrapped(surf, "Buy jump licences for Andromeda Drift, Cygnus Tangle and Magellan Wells in the "
                             "STAR MAP, then license every planet in all four galaxies.",
                       (p.x + 220, p.y + 360, p.w - 440, 60), 13, C.CRT_DIM)
            return
        left = pygame.Rect(MAIN.x, MAIN.y + 14, 690, MAIN.h - 14)
        ui.panel(surf, left, "CONCORD EXCHANGE // AURELION", title_color=HOMEWORLD["color"])
        cols = [(left.x + 14, "MATERIAL"), (left.x + 210, "RAW"), (left.x + 262, "CONCORD"),
                (left.x + 346, "INGOTS"), (left.x + 410, "CONCORD"), (left.x + 494, "EARTH PAYS")]
        for x, h in cols:
            ui.text(surf, h, (x, left.y + 14), 12, C.CRT_DIM, bold=True)
        area = pygame.Rect(left.x + 6, left.y + 34, left.w - 12, left.h - 84)
        vault, ingots = s.concord["vault"], s.concord["ingots"]
        keys = [o.key for o in ORES if vault.get(o.key, 0) or ingots.get(o.key, 0)]
        off = ui.scroll("concord", area, len(keys) * 40)
        ui.push_clip(surf, area)
        if not keys:
            ui.wrapped(surf, "Nothing on the Exchange floor. Freight from Second Sky depots routed to the CONCORD "
                             "lands here; mass drivers and gates in the Second Sky always feed it.",
                       (area.x + 10, area.y + 10, area.w - 20, 100), 14, C.GREY)
        for i, k in enumerate(keys):
            o = ORE_BY_KEY[k]
            y = area.y + i * 40 - off
            if i % 2 == 0:
                pygame.draw.rect(surf, (12, 18, 24), (area.x, y, area.w - 8, 38))
            self.ore_chip(surf, area.x + 8, y + 13, k, 12)
            ui.text(surf, o.name, (area.x + 26, y + 4), 13, C.WHITE)
            ui.text(surf, o.ingot or "-", (area.x + 26, y + 20), 11, C.CRT_DIM)
            raw, ing = vault.get(k, 0), ingots.get(k, 0)
            ui.text(surf, str(raw), (left.x + 210, y + 10), 14, C.WHITE if raw else C.GREY)
            ui.text(surf, f"{sim.concord_price(s, k):.0f}", (left.x + 262, y + 10), 13, C.TEAL)
            ui.text(surf, str(ing), (left.x + 346, y + 10), 14, C.WHITE if ing else C.GREY)
            if o.ingot:
                ui.text(surf, f"{sim.concord_price(s, k, True):.0f}", (left.x + 410, y + 10), 13, C.TEAL)
            ui.text(surf, f"{sim.price(s, k):.0f}", (left.x + 494, y + 10), 13, C.GOLD)
            bx = left.x + 560
            if ui.button(surf, (bx, y + 6, 54, 26), "SELL R", size=11, enabled=raw > 0, color=C.TEAL, sound="coin",
                         tooltip=f"Sell all raw to the Vaskari for ~{fmt_num(sim.concord_price(s, k) * raw)} cr"):
                got = sim.sell_concord(s, k, raw)
                s.notify(f"Concord bought {raw} {o.name} for {fmt_num(got)} cr", C.TEAL)
            if ui.button(surf, (bx + 58, y + 6, 54, 26), "SELL I", size=11, enabled=ing > 0, color=C.TEAL,
                         sound="coin",
                         tooltip=f"Sell all ingots for ~{fmt_num(sim.concord_price(s, k, True) * ing)} cr"):
                got = sim.sell_concord(s, k, ing, True)
                s.notify(f"Concord bought {ing} {o.ingot} for {fmt_num(got)} cr", C.TEAL)
        ui.pop_clip(surf)
        ui.wrapped(surf, "Concord prices are the local, everyday rate. Earth pays "
                         f"{EARTH_XENO_PRICE * (1 + st['xeno_price']):.1f}x for Second Sky goods, but freight routed "
                         f"to Earth takes {EARTH_ROUTE_MULT:g}x as long.",
                   (left.x + 14, left.bottom - 44, left.w - 28, 36), 11, C.CRT_DIM)
        # right: Aurelion + route summary
        info = pygame.Rect(MAIN.x + 706, MAIN.y + 14, 336, 330)
        ui.panel(surf, info, "AURELION", title_color=HOMEWORLD["color"])
        c = (info.x + 60, info.y + 70)
        pygame.draw.circle(surf, (30, 90, 160), c, 34)
        pygame.draw.circle(surf, (90, 200, 255), (c[0] - 8, c[1] - 7), 15)
        pygame.draw.circle(surf, (120, 230, 190), (c[0] + 10, c[1] + 9), 8)
        ring = 46 + 3 * math.sin(self.t * 1.5)
        pygame.draw.ellipse(surf, HOMEWORLD["color"], (c[0] - ring, c[1] - ring * 0.3, ring * 2, ring * 0.6), 1)
        ui.wrapped(surf, HOMEWORLD["desc"], (info.x + 112, info.y + 30, info.w - 126, 120), 12, C.CRT_MID)
        y = info.y + 150
        fold = [p for p in s.unlocked_planets() if sim.is_fold(p.key)]
        to_c = sum(1 for p in fold if sim.freight_dest(s, p.key) == "concord")
        ui.text(surf, f"SECOND SKY DEPOTS  {len(fold)}", (info.x + 14, y), 13, C.WHITE, bold=True)
        y += 20
        ui.text(surf, f"routed to Concord: {to_c}    routed to Earth: {len(fold) - to_c}", (info.x + 14, y), 12,
                C.CRT)
        y += 20
        drive = U.ENGINES[s.fleet["engine"]]["name"]
        ok = s.fleet["engine"] >= U.FOLD_DRIVE
        ui.text(surf, f"Fleet drives: {drive}" + ("" if ok else "  (Fold Drive needed)"), (info.x + 14, y), 12,
                C.CRT if ok else C.RED)
        y += 20
        ui.text(surf, f"Goods sold on Aurelion: {s.totals.get('concord_sold', 0):,}", (info.x + 14, y), 12,
                C.CRT_DIM)
        y += 26
        total = (sum(sim.concord_price(s, k) * n for k, n in vault.items())
                 + sum(sim.concord_price(s, k, True) * n for k, n in ingots.items()))
        if ui.button(surf, (info.x + 14, info.bottom - 46, info.w - 28, 32), f"SELL EVERYTHING  ~{fmt_num(total)} cr",
                     enabled=bool(vault or ingots), color=C.TEAL, size=13, sound="coin"):
            got = sum(sim.sell_concord(s, k, n) for k, n in list(vault.items()))
            got += sum(sim.sell_concord(s, k, n, True) for k, n in list(ingots.items()))
            s.notify(f"Concord Exchange cleared for {fmt_num(got)} cr", C.TEAL)
        # concord voices: lore thread progress
        lv = pygame.Rect(MAIN.x + 706, MAIN.y + 360, 336, MAIN.h - 360)
        ui.panel(surf, lv, "VOICES OF THE CONCORD")
        got_n, n_logs = sim.thread_progress(s, "concord")
        ui.wrapped(surf, "The Vaskari trade in stories as readily as ore. Complete CONCORD contracts and the "
                         "Speaker shares what the Concord remembers of humanity.",
                   (lv.x + 14, lv.y + 20, lv.w - 28, 80), 12, C.CRT_MID)
        ui.text(surf, f"transmissions received {got_n}/{n_logs}", (lv.x + 14, lv.y + 100), 13,
                C.VIOLET if got_n else C.GREY, bold=True)
        ui.bar(surf, (lv.x + 14, lv.y + 122, lv.w - 28, 8), got_n / max(1, n_logs), C.VIOLET)

    # ==================================================================================
    # WORKSHOP
    # ==================================================================================
    def tab_workshop(self, surf):
        ui = self.app.ui
        s = self.state
        st = s.stats()
        # rig upgrades
        col = pygame.Rect(MAIN.x, MAIN.y + 14, 380, MAIN.h - 14)
        ui.panel(surf, col, "RIG UPGRADES")
        y = col.y + 16
        for key in U.RIG_ORDER:
            up = U.RIG_UPGRADES[key]
            lvl = s.upgrades[key]
            ui.text(surf, up["name"].upper(), (col.x + 14, y), 14, C.CRT, bold=True)
            ui.pips(surf, (col.x + 220, y + 3), lvl + 1, len(up["levels"]), C.CRT)
            ui.text(surf, f"{up['levels'][lvl]}  ({up['values'][lvl]:g} {up['unit']})", (col.x + 14, y + 19), 12,
                    C.WHITE)
            cost = sim.next_rig_cost(s, key)
            if cost:
                nxt = f"next: {up['levels'][lvl + 1]} ({up['values'][lvl + 1]:g})"
                ui.text(surf, nxt, (col.x + 14, y + 35), 11, C.CRT_DIM)
                self.draw_cost(surf, (col.x + 14, y + 51), cost, 11)
                if ui.button(surf, (col.right - 84, y + 22, 70, 30), "BUY", enabled=s.can_afford(cost), size=13,
                             tooltip=self.cost_tooltip(cost)):
                    self.result(sim.buy_rig_upgrade(s, key))
            else:
                ui.text(surf, "MAXIMUM", (col.x + 14, y + 35), 12, C.GOLD)
            y += 96
        # gear
        col = pygame.Rect(MAIN.x + 394, MAIN.y + 14, 330, MAIN.h - 14)
        ui.panel(surf, col, "GEAR & DRILL HEADS")
        area = col.inflate(-12, -30).move(0, 6)
        off = ui.scroll("gear", area, len(U.GEAR_ORDER) * 66)
        ui.push_clip(surf, area)
        for i, key in enumerate(U.GEAR_ORDER):
            g = U.GEAR[key]
            y = area.y + i * 66 - off
            owned = key in s.gear
            lic = g["license"] is None or st.has(g["license"])
            ui.text(surf, g["name"], (area.x + 6, y), 13, C.CRT if lic else C.GREY, bold=True)
            ui.wrapped(surf, g["desc"], (area.x + 6, y + 17, area.w - 100, 40), 11, C.GREY, max_lines=2)
            if owned:
                ui.text(surf, "INSTALLED", (area.right - 10, y + 22), 12, C.GOLD, anchor="topright", bold=True)
            elif not lic:
                ui.text(surf, "LICENCE", (area.right - 10, y + 16), 11, C.RED, anchor="topright", bold=True)
                ui.text(surf, "REQUIRED", (area.right - 10, y + 30), 11, C.RED, anchor="topright", bold=True)
                if ui.hover((area.x, y, area.w, 60)):
                    ui.tooltip([(g["name"], C.WHITE), (FLAG_TEXT.get(g["license"], ""), C.CYAN),
                                "Allocate the matching Major node in the Constellation."])
            else:
                if ui.button(surf, (area.right - 84, y + 14, 74, 28), "BUY", enabled=s.can_afford(g["cost"]),
                             size=13, tooltip=[g["desc"]] + self.cost_tooltip(g["cost"])):
                    self.result(sim.buy_gear(s, key))
            pygame.draw.line(surf, C.CRT_DARK, (area.x, y + 60), (area.right - 10, y + 60))
        ui.pop_clip(surf)
        # fleet & drones
        col = pygame.Rect(MAIN.x + 738, MAIN.y + 14, 304, MAIN.h - 14)
        ui.panel(surf, col, "FLEET & DRONES")
        y = col.y + 16
        rows = []
        e = s.fleet["engine"]
        nxt = U.ENGINES[e + 1] if e + 1 < len(U.ENGINES) else None
        rows.append(("Engine Drives", U.ENGINES[e]["name"] + f" ({U.ENGINES[e]['speed']}x)",
                     nxt and nxt["cost"], nxt and (nxt["license"] is None or st.has(nxt["license"])),
                     lambda: sim.buy_engine(s), nxt and f"-> {nxt['name']}"))
        b = s.fleet["bay"]
        nb = U.BAYS[b + 1] if b + 1 < len(U.BAYS) else None
        rows.append(("Cargo Bays", f"{U.BAYS[b]['cap']} t", nb and nb["cost"], True, lambda: sim.buy_bay(s),
                     nb and f"-> {nb['cap']} t"))
        sh = s.fleet["shield"]
        ns = U.SHIELDS[sh + 1] if sh + 1 < len(U.SHIELDS) else None
        rows.append(("Heat Shields", f"{U.SHIELDS[sh]['name']} ({U.SHIELDS[sh]['loss'] * 100:.0f}%)",
                     ns and ns["cost"], True, lambda: sim.buy_shield(s), ns and f"-> {ns['name']}"))
        for key in ("autopilot", "turrets"):
            g = U.FLEET_GEAR[key]
            owned = s.fleet.get(key)
            rows.append((g["name"], "INSTALLED" if owned else g["desc"][:34] + "...", None if owned else g["cost"],
                         st.has(g["license"]), (lambda k=key: sim.buy_fleet_gear(s, k)), None))
        n_ships = len(s.fleet["ships"])
        rows.append(("Freighter", f"{n_ships}/{U.MAX_SHIPS} owned",
                     (sim.ship_price(s), {}) if n_ships < U.MAX_SHIPS else None, True, lambda: sim.buy_ship(s),
                     "+1 hauler"))
        rows.append(("Mining Drone", f"{s.drones['owned']}/{sim.max_drones(s)} owned",
                     (sim.drone_price(s), {"silicon": 2}) if s.drones["owned"] < sim.max_drones(s)
                     else None, st.has("lic:drones"), lambda: sim.buy_drone(s), "+1 drone"))
        for name, cur, cost, lic, fn, nxt_label in rows:
            ui.text(surf, name.upper(), (col.x + 14, y), 13, C.CRT, bold=True)
            ui.text(surf, cur, (col.x + 14, y + 17), 11, C.WHITE)
            if cost:
                if nxt_label:
                    ui.text(surf, nxt_label, (col.x + 14, y + 32), 11, C.CRT_DIM)
                self.draw_cost(surf, (col.x + 14, y + 46), cost, 11)
                if not lic:
                    ui.text(surf, "LICENCE", (col.right - 14, y + 14), 11, C.RED, anchor="topright", bold=True)
                elif ui.button(surf, (col.right - 74, y + 10, 60, 28), "BUY", size=12, enabled=s.can_afford(cost),
                               tooltip=self.cost_tooltip(cost)):
                    self.result(fn())
            y += 74 if cost else 42

    # ==================================================================================
    # STAR MAP
    # ==================================================================================
    def select_galaxy(self, gkey):
        self.map_galaxy = gkey
        ps = planets_in(gkey)
        if ps and PLANET_BY_KEY[self.selected_planet].galaxy != gkey:
            self.selected_planet = ps[0].key
        self.app.audio.play("click")

    def tab_star_map(self, surf):
        ui = self.app.ui
        s = self.state
        gal = GALAXY_BY_KEY[self.map_galaxy]
        uni = gal["universe"]
        charted = sim.galaxy_unlocked(s, gal["key"])
        mp = pygame.Rect(MAIN.x, MAIN.y + 14, 640, MAIN.h - 14)
        ui.panel(surf, mp, f"{UNIVERSES[uni]['name']} // {gal['name'].upper()}", title_color=UNIVERSES[uni]["color"])
        # galaxy tabs
        x, y = mp.x + 10, mp.y + 14
        gw = (mp.right - 10 - x) // 4 - 4
        for g in galaxies_in(uni):
            open_ = sim.galaxy_unlocked(s, g["key"])
            label = g["name"].upper() if open_ else g["name"].upper() + " *"
            if ui.button(surf, (x, y, gw, 26), label, size=10, selected=g["key"] == gal["key"],
                         color=g["star"] if open_ else C.GREY,
                         tooltip=[(g["name"], g["star"]), g["desc"]] + ([] if open_ else ["* jump licence required"])):
                self.select_galaxy(g["key"])
            x += gw + 4
        area = pygame.Rect(mp.x + 4, mp.y + 48, mp.w - 8, mp.h - 52)
        ui.push_clip(surf, area)
        planets = planets_in(gal["key"])
        orbit = pygame.Rect(area.x, area.y, area.w, area.h - 36)
        sun = (orbit.x + 60, orbit.centery)
        if gal["key"] == "sol":
            pygame.draw.circle(surf, (60, 120, 220), sun, 16)
            pygame.draw.circle(surf, (110, 200, 140), (sun[0] - 4, sun[1] - 3), 6)
            ui.text(surf, "EARTH", (sun[0], sun[1] + 22), 12, C.CYAN, anchor="midtop", bold=True)
        elif gal["key"] == "aurelian":
            pygame.draw.circle(surf, (30, 90, 160), sun, 20)
            pygame.draw.circle(surf, (90, 200, 255), (sun[0] - 5, sun[1] - 4), 9)
            pygame.draw.circle(surf, (120, 230, 190), (sun[0] + 6, sun[1] + 5), 5)
            ui.text(surf, "AURELION", (sun[0], sun[1] + 26), 12, HOMEWORLD["color"], anchor="midtop", bold=True)
            hub = pygame.Rect(sun[0] - 24, sun[1] - 24, 48, 48)
            if ui.hover(hub):
                ui.tooltip([("Aurelion // Vaskari Concord", HOMEWORLD["color"]), HOMEWORLD["desc"]])
        else:
            glow = 0.8 + 0.2 * math.sin(self.t * 2)
            pygame.draw.circle(surf, scale_color(gal["star"], 0.4), sun, 22)
            pygame.draw.circle(surf, scale_color(gal["star"], glow), sun, 14)
        for i, p in enumerate(planets):
            _, (cx, cy), rx, ry = star_map_layout(i, self.t, orbit, len(planets))
            pygame.draw.ellipse(surf, (20, 40, 34), (sun[0] - rx, sun[1] - ry, rx * 2, ry * 2), 1)
            pd = s.planets[p.key]
            size = 8 + (i + 1) * 3
            col = p.orbit_color if pd["unlocked"] else scale_color(p.orbit_color, 0.35)
            hit = pygame.Rect(cx - size - 6, cy - size - 6, size * 2 + 12, size * 2 + 12)
            if p.key == self.selected_planet:
                pygame.draw.circle(surf, C.WHITE, (int(cx), int(cy)), size + 6, 1)
            pygame.draw.circle(surf, col, (int(cx), int(cy)), size)
            pygame.draw.circle(surf, scale_color(col, 1.3), (int(cx - size / 3), int(cy - size / 3)), max(2, size // 3))
            label = p.name + ("" if pd["unlocked"] else " [LOCKED]")
            ui.text(surf, label, (cx, cy + size + 4), 12, C.WHITE if pd["unlocked"] else C.GREY, anchor="midtop")
            if ui.hover(hit):
                ui.tooltip([(p.name, p.orbit_color), p.desc])
            if ui.clicked(hit):
                self.selected_planet = p.key
                self.app.audio.play("click")
        if not charted:
            ui.text(surf, "JUMP LICENCE REQUIRED", (area.centerx + 60, area.y + 30), 18, C.RED, anchor="center",
                    bold=True)
        ui.pop_clip(surf)
        # universe toggle / Fold progress
        x, y = area.x + 8, area.bottom - 32
        if s.fold_open:
            for ukey, label in (("prime", "PRIME"), ("fold", "SECOND SKY")):
                w = 80 if ukey == "prime" else 112
                if ui.button(surf, (x, y, w, 26), label, size=11, selected=uni == ukey,
                             color=UNIVERSES[ukey]["color"], tooltip=[(UNIVERSES[ukey]["name"],
                                                                       UNIVERSES[ukey]["color"])]):
                    self.select_galaxy(galaxies_in(ukey)[0]["key"])
                x += w + 6
            if uni == "fold":
                ui.text(surf, "Second Sky: harder rock, leaner veins, fiercer storms", (x + 8, y + 7), 11,
                        C.CRT_DIM)
        else:
            have, total = sim.prime_progress(s)
            ui.text(surf, f"Prime worlds licensed {have}/{total}: license all {total} to open the Fold",
                    (x + 2, y + 7), 12, C.CRT_DIM)
        # detail panel
        p = PLANET_BY_KEY[self.selected_planet]
        pd = s.planets[p.key]
        d = pygame.Rect(MAIN.x + 656, MAIN.y + 14, 386, MAIN.h - 14)
        ui.panel(surf, d, p.name.upper(), title_color=p.orbit_color)
        y = d.y + 16
        ui.text(surf, f"{gal['name'].upper()}  //  {'CHARTED' if charted else 'UNCHARTED'}", (d.x + 14, y), 12,
                gal["star"] if charted else C.GREY, bold=True)
        y += 20
        ui.text(surf, f"TIER {p.tier}   GRAVITY {p.gravity:.2f}g   AMBIENT {p.ambient}C", (d.x + 14, y), 13, C.WHITE)
        y += 20
        trip = f"{fmt_time(p.travel)} to {'Aurelion' if uni == 'fold' else 'Earth'}"
        ui.text(surf, f"DEPTH {p.depth * C.METERS_PER_TILE} m   FREIGHT {trip}", (d.x + 14, y), 12, C.WHITE)
        y += 22
        y += ui.wrapped(surf, p.desc, (d.x + 14, y, d.w - 28, 60), 13, C.CRT_MID) + 6
        ui.text(surf, "HAZARDS", (d.x + 14, y), 12, C.RED, bold=True)
        y += 17
        for h in p.hazard_text:
            ui.text(surf, "- " + h, (d.x + 20, y), 12, C.AMBER)
            y += 16
        y += 6
        ui.text(surf, "ORE SURVEY", (d.x + 14, y), 12, C.CRT, bold=True)
        y += 17
        for entry in p.ores:
            o = ORE_BY_KEY[entry[0]]
            self.ore_chip(surf, d.x + 20, y + 2, o.key)
            ui.text(surf, f"{o.name}  (T{o.tier}, {int(entry[1] * 100)}-{int(entry[2] * 100)}%)", (d.x + 36, y),
                    12, C.WHITE)
            y += 16
        y = d.bottom - 140
        if not charted:
            block = sim.galaxy_block(s, gal["key"])
            cost = sim.jump_cost(s, gal["key"])
            ui.wrapped(surf, f"Jump licence: {cost:,} cr." + (f" Blocked: {block}." if block else ""),
                       (d.x + 14, y - 34, d.w - 28, 34), 12, C.RED if block else C.GOLD)
            if ui.button(surf, (d.x + 14, y, d.w - 28, 46), f"BUY JUMP LICENCE: {gal['name'].upper()}",
                         enabled=block is None, color=C.VIOLET, size=13):
                self.result(sim.unlock_galaxy(s, gal["key"]))
        elif pd["unlocked"]:
            if ui.button(surf, (d.x + 14, y, d.w - 28, 46), f"DEPLOY RIG TO {p.name.upper()}", color=C.GOLD, size=15):
                self.deploy(p.key)
            if self.confirm == ("reroll", p.key):
                if ui.button(surf, (d.x + 14, y + 56, d.w - 28, 32), "CONFIRM: ABANDON CURRENT DIG SITE",
                             color=C.RED, size=12):
                    self.app.reroll_terrain(p.key)
                    self.confirm = None
                    s.notify(f"New dig site surveyed on {p.name}", C.CRT)
            elif ui.button(surf, (d.x + 14, y + 56, d.w - 28, 32), "SURVEY NEW DIG SITE", size=12,
                           tooltip="Generate a fresh sector (the current excavation is abandoned)"):
                self.confirm = ("reroll", p.key)
        else:
            ok_rec = s.recovery >= p.recovery_req
            ui.text(surf, f"LICENCE: {p.license:,} cr" + (f"  |  needs {p.recovery_req:.0f}% Earth recovery"
                                                          if p.recovery_req else ""),
                    (d.x + 14, y - 22), 12, C.GOLD if ok_rec else C.RED)
            if ui.button(surf, (d.x + 14, y, d.w - 28, 46), "PURCHASE EXTRACTION LICENCE",
                         enabled=ok_rec and s.credits >= p.license, color=C.GOLD, size=14):
                self.result(sim.unlock_planet(s, p.key))

    # ==================================================================================
    # EARTH
    # ==================================================================================
    def tab_earth(self, surf):
        ui = self.app.ui
        s = self.state
        top = pygame.Rect(MAIN.x, MAIN.y + 14, 680, 74)
        ui.panel(surf, top, "EARTH INDUSTRIAL RECOVERY")
        ui.bar(surf, (top.x + 14, top.y + 22, top.w - 28, 18), s.recovery / 100, C.GREEN)
        ui.text(surf, f"{s.recovery:.0f}%  -  megacities rebuilt with your ingots", (top.x + 14, top.y + 46), 13,
                C.WHITE)
        area = pygame.Rect(MAIN.x, MAIN.y + 102, 680, MAIN.h - 102)
        scale = sim.project_scale(s)
        y = area.y
        for mp in U.MEGAPROJECTS:
            done = mp["key"] in s.completed_projects
            r = pygame.Rect(area.x, y, area.w, 96)
            pygame.draw.rect(surf, (14, 26, 18) if done else (12, 20, 18), r)
            pygame.draw.rect(surf, C.GREEN if done else C.CRT_DIM, r, 1)
            ui.text(surf, mp["name"].upper() + ("  // COMPLETE" if done else ""), (r.x + 12, r.y + 8), 15,
                    C.GREEN if done else C.WHITE, bold=True)
            ui.text(surf, f"+20% recovery  +{int(mp['credits'] * scale):,} cr", (r.right - 12, r.y + 10), 12, C.GOLD,
                    anchor="topright")
            ui.text(surf, mp["desc"], (r.x + 12, r.y + 28), 12, C.GREY)
            sup = s.megaprojects.get(mp["key"], {})
            x = r.x + 12
            can = False
            for k, need in mp["needs"].items():
                need = int(need * scale)
                have = sup.get(k, 0)
                self.ore_chip(surf, x, r.y + 54, k)
                ui.text(surf, ORE_BY_KEY[k].ingot, (x + 14, r.y + 50), 11, C.WHITE)
                ui.bar(surf, (x + 14, r.y + 66, 120, 6), have / need, C.GREEN)
                ui.text(surf, f"{have}/{need}  (vault {s.ingots.get(k, 0)})", (x + 14, r.y + 75), 10, C.CRT_DIM)
                if have < need and s.ingots.get(k, 0) > 0:
                    can = True
                x += 170
            if not done and ui.button(surf, (r.right - 104, r.y + 52, 92, 30), "SUPPLY", enabled=can, size=13,
                                      color=C.GREEN):
                sim.supply_project(s, mp["key"])
            y += 102
        # rebirth
        rb = pygame.Rect(MAIN.x + 696, MAIN.y + 14, 346, 330)
        ui.panel(surf, rb, "EARTH REBIRTH // PRESTIGE", title_color=C.VIOLET)
        text = ("When Earth reaches 100% recovery it expands into a multi-ring Dyson Swarm. Trigger a Planetary "
                "Reset: you lose credits, inventory, depots, fleet and rig upgrades, but KEEP every Constellation "
                "node, relic and Insight, and gain Dark Matter Cores for the Meta-Constellation. Hazards grow "
                "fiercer and veins richer each cycle.")
        yy = rb.y + 18 + ui.wrapped(surf, text, (rb.x + 14, rb.y + 18, rb.w - 28, 200), 12, C.GREY)
        cores = sim.rebirth_cores(s)
        ui.text(surf, f"Projected cores: +{cores}", (rb.x + 14, yy + 8), 15, (200, 150, 255), bold=True)
        ready = s.recovery >= 100
        if self.confirm == ("rebirth",):
            if ui.button(surf, (rb.x + 14, rb.bottom - 54, rb.w - 28, 40), "CONFIRM PLANETARY RESET", color=C.RED,
                         size=14):
                fresh = sim.rebirth(s)
                if fresh:
                    self.app.state = fresh
                    self.app.terrain_cache.clear()
                    self.app.save_game()
                    self.app.switch(TerminalScene(self.app, "EARTH"))
        elif ui.button(surf, (rb.x + 14, rb.bottom - 54, rb.w - 28, 40),
                       "TRIGGER EARTH REBIRTH" if ready else f"REQUIRES 100% RECOVERY", enabled=ready,
                       color=C.VIOLET, size=14):
            self.confirm = ("rebirth",)
        meta = pygame.Rect(MAIN.x + 696, MAIN.y + 358, 346, 110)
        ui.panel(surf, meta, "META-CONSTELLATION", title_color=C.VIOLET)
        ui.text(surf, f"Dark Matter Cores: {s.cores}", (meta.x + 14, meta.y + 18), 14, (200, 150, 255))
        if ui.button(surf, (meta.x + 14, meta.y + 50, meta.w - 28, 40), "OPEN META-CONSTELLATION", color=C.VIOLET,
                     size=14):
            self.open_constellation(meta=True)
        stats = pygame.Rect(MAIN.x + 696, MAIN.y + 482, 346, MAIN.h - 482)
        ui.panel(surf, stats, "CONTRACTOR RECORD")
        t = s.totals
        lines = [f"Credits earned  {fmt_num(t.get('credits_earned', 0))}",
                 f"Tiles drilled   {int(t.get('tiles', 0)):,}   Ore mined {int(t.get('ore', 0)):,}",
                 f"Contracts       {int(t.get('contracts', 0))}   Units shipped {int(t.get('shipped', 0)):,}",
                 f"Rigs lost       {int(t.get('deaths', 0))}   Rebirths {int(t.get('rebirths', 0))}",
                 f"Shift time      {fmt_time(s.play_time)}"]
        for i, line in enumerate(lines):
            ui.text(surf, line, (stats.x + 14, stats.y + 16 + i * 19), 12, C.CRT_MID)

    # ==================================================================================
    # ARCHIVE (narrative logs)
    # ==================================================================================
    def select_log(self, log_id):
        self.stop_playback()
        self.archive_sel = log_id
        self.reveal = 0.0
        sim.mark_read(self.state, log_id)
        self.app.audio.play("static", 0.4)

    def update_archive(self, dt):
        log = LOG_BY_ID.get(self.archive_sel)
        if log is None:
            return
        audio = self.app.audio
        body = log["body"]
        if log["kind"] == "text":
            before = int(self.reveal)
            self.reveal = min(len(body), self.reveal + dt * 110)
            self.type_tick -= dt
            if int(self.reveal) > before and self.type_tick <= 0 and int(self.reveal) < len(body):
                audio.play("type", 0.5)
                self.type_tick = 0.05
            return
        if self.decrypting:
            self.decrypting -= dt
            audio.loop("decrypt", True, 0.35)
            if self.decrypting <= 0:
                self.decrypting = None
                audio.loop("decrypt", False)
                sim.mark_decrypted(self.state, log["id"])
                audio.play("static", 0.6)
            return
        if self.voice is not None:
            if self.voice.failed:
                self.reveal = min(len(body), self.reveal + dt * 60)
            elif self.voice.ready and not self.voice_started:
                self.voice_started = audio.play_voice(self.voice)
                if not self.voice_started:
                    self.voice.failed = True
            elif self.voice_started:
                self.reveal = max(self.reveal, len(body) * self.voice.progress())
                if not audio.voice_busy() and self.voice.progress() >= 1.0:
                    self.reveal = len(body)

    def tab_archive(self, surf):
        ui = self.app.ui
        s = self.state
        found = s.lore["found"]
        left = pygame.Rect(MAIN.x, MAIN.y + 14, 380, MAIN.h - 14)
        ui.panel(surf, left, f"RECOVERED LOGS  {len(found)}/{len(LOG_BY_ID)}")
        area = pygame.Rect(left.x + 8, left.y + 16, left.w - 16, left.h - 24)
        rows = []
        for thread in THREAD_ORDER:
            rows.append(("head", thread))
            for log in logs_for(thread):
                rows.append(("log", log))
        row_h = 24
        off = ui.scroll("archive", area, len(rows) * row_h + 20)
        ui.push_clip(surf, area)
        y = area.y - off
        for kind, item in rows:
            if kind == "head":
                th = THREADS[item]
                have, total = sim.thread_progress(s, item)
                y += 6
                ui.text(surf, th["name"], (area.x + 4, y), 13, th["color"], bold=True)
                ui.text(surf, f"{have}/{total}", (area.right - 12, y), 12, th["color"], anchor="topright")
                y += row_h - 4
                continue
            log = item
            r = pygame.Rect(area.x, y, area.w - 8, row_h - 2)
            if log["id"] in found:
                sel = log["id"] == self.archive_sel
                if sel or ui.hover(r):
                    pygame.draw.rect(surf, (20, 36, 32), r)
                if sel:
                    pygame.draw.rect(surf, THREADS[log["thread"]]["color"], r, 1)
                new = log["id"] not in s.lore["read"]
                tag = "AUDIO" if log["kind"] == "audio" else "TEXT"
                ui.text(surf, ("* " if new else "  ") + log["title"], (r.x + 6, r.y + 4), 13,
                        C.WHITE if new else C.CRT)
                ui.text(surf, tag, (r.right - 6, r.y + 5), 10, C.CYAN if tag == "AUDIO" else C.CRT_DIM,
                        anchor="topright")
                if ui.clicked(r):
                    self.select_log(log["id"])
            else:
                ui.text(surf, "  -- not recovered --", (r.x + 6, r.y + 4), 12, C.GREY_DIM)
                ui.text(surf, PLANET_NAMES.get(log["planet"], ""), (r.right - 6, r.y + 5), 10, C.GREY,
                        anchor="topright")
            y += row_h
        ui.pop_clip(surf)

        right = pygame.Rect(MAIN.x + 396, MAIN.y + 14, 646, MAIN.h - 14)
        log = LOG_BY_ID.get(self.archive_sel)
        if log is None:
            ui.panel(surf, right, "ARCHIVE TERMINAL")
            intro = ("Data recovered from the megastructure ruins is stored here.\n\n"
                     "- Amber screens inside ruins are ARCHIVE CACHES: drill them to recover a log.\n"
                     "- Ordinary ruin plating occasionally yields a decodable data fragment.\n"
                     "- Calibrating sub-surface relays for SIGNAL-79 unlocks its transmissions.\n"
                     "- Concord contracts in the Second Sky carry Vaskari transmissions.\n\n"
                     "Encrypted audio records must be decrypted before playback. Completing a thread "
                     "recovers a relic.")
            y = right.y + 20 + ui.wrapped(surf, intro, (right.x + 20, right.y + 20, right.w - 40, 260), 13,
                                          C.CRT_MID) + 10
            step = min(70, (right.bottom - 10 - y) // max(1, len(THREAD_ORDER)))
            for thread in THREAD_ORDER:
                th = THREADS[thread]
                have, total = sim.thread_progress(s, thread)
                relic = U.RELICS[th["reward"]][0]
                got = th["reward"] in s.relics
                ui.text(surf, f"{th['name']}  {have}/{total}", (right.x + 20, y), 14, th["color"], bold=True)
                ui.bar(surf, (right.x + 420, y + 6, 186, 8), have / total, th["color"])
                ui.text(surf, th["blurb"], (right.x + 20, y + 18), 12, C.GREY)
                ui.text(surf, ("RELIC RECOVERED: " if got else "Thread reward: ") + relic, (right.x + 20, y + 33),
                        12, C.VIOLET if got else C.CRT_DIM)
                y += step
            return
        th = THREADS[log["thread"]]
        ui.panel(surf, right, th["name"], title_color=th["color"])
        ui.text(surf, log["title"].upper(), (right.x + 20, right.y + 20), 22, C.WHITE, bold=True)
        ui.text(surf, f"{log['speaker']}  //  {log['stamp']}", (right.x + 20, right.y + 52), 13, th["color"])
        kind_label = "ENCRYPTED AUDIO RECORD" if log["kind"] == "audio" else "TEXT LOG"
        ui.text(surf, kind_label, (right.right - 20, right.y + 24), 12,
                C.CYAN if log["kind"] == "audio" else C.CRT_DIM, anchor="topright", bold=True)
        body_rect = pygame.Rect(right.x + 20, right.y + 86, right.w - 40, right.h - 170)
        body = log["body"]
        audio = self.app.audio
        btn = pygame.Rect(right.x + 20, right.bottom - 64, 220, 40)
        if log["kind"] == "text":
            shown = body[:int(self.reveal)]
            cursor = "_" if int(self.t * 3) % 2 == 0 and self.reveal < len(body) else ""
            ui.wrapped(surf, shown + cursor, body_rect, 15, C.WHITE, line_h=21)
            if self.reveal < len(body) and ui.button(surf, btn, "SKIP", size=13):
                self.reveal = len(body)
            return
        decrypted = log["id"] in s.lore["decrypted"]
        if not decrypted:
            rng = random.Random(int(self.t * 12) if self.decrypting else 7)
            frac = 0.0 if not self.decrypting else 1 - self.decrypting / DECRYPT_TIME
            scrambled = "".join(ch if (ch in " \n" or rng.random() < frac * 0.8) else rng.choice(GLYPHS)
                                for ch in body)
            ui.wrapped(surf, scrambled, body_rect, 15, C.CRT_DIM, line_h=21)
            if self.decrypting:
                ui.bar(surf, (btn.x, btn.y + 14, 360, 12), frac, C.CYAN)
                ui.text(surf, f"DECRYPTING... {int(frac * 100)}%", (btn.x + 372, btn.y + 11), 14, C.CYAN, bold=True)
            elif ui.button(surf, btn, "DECRYPT RECORDING", color=C.CYAN, size=14, sound="click"):
                self.decrypting = DECRYPT_TIME
            return
        playing = self.voice is not None
        shown = body[:int(self.reveal)] if playing else ""
        if not playing:
            ui.wrapped(surf, "Decrypted. Transcript is generated during playback.", body_rect, 14, C.GREY)
        else:
            ui.wrapped(surf, shown, body_rect, 15, C.WHITE, line_h=21)
        # waveform visualiser
        wave = pygame.Rect(btn.right + 20, btn.y, right.right - btn.right - 40, 40)
        pygame.draw.rect(surf, (8, 16, 18), wave)
        busy = audio.voice_busy()
        n = 48
        for i in range(n):
            amp = 0.08
            if busy:
                amp = 0.2 + 0.8 * abs(math.sin(self.t * 9 + i * 0.7) * math.sin(self.t * 3.1 + i * 0.23))
            hgt = int(wave.h * 0.9 * amp)
            x = wave.x + 4 + i * (wave.w - 8) / n
            pygame.draw.line(surf, th["color"] if busy else C.CRT_DARK, (x, wave.centery - hgt // 2),
                             (x, wave.centery + hgt // 2), 2)
        if playing and not self.voice_started and not self.voice.failed:
            ui.text(surf, "BUFFERING SIGNAL...", (btn.x, btn.y + 11), 14, C.CYAN, bold=True)
        elif playing and (busy or self.voice.failed and self.reveal < len(body)):
            if ui.button(surf, btn, "STOP", color=C.RED, size=14):
                self.stop_playback()
                self.reveal = len(body)
                self.voice = VoiceHandle()
                self.voice.failed = True   # stopped: keep the full transcript, offer REPLAY
        elif ui.button(surf, btn, "PLAY RECORDING" if not playing else "REPLAY", color=C.CYAN, size=14):
            self.stop_playback()
            self.reveal = 0.0
            self.voice = audio.speak(body, log["speaker"])
            self.voice_started = False

    # ==================================================================================
    # CODEX
    # ==================================================================================
    def tab_codex(self, surf):
        ui = self.app.ui
        art = self.app.get_tile_art("luna")
        lst = pygame.Rect(MAIN.x, MAIN.y + 14, 300, MAIN.h - 14)
        ui.panel(surf, lst, f"ORE CATALOGUE  ({len(ORES)})")
        area = pygame.Rect(lst.x + 8, lst.y + 12, lst.w - 16, lst.h - 20)
        off = ui.scroll("codex", area, len(ORES) * 44)
        ui.push_clip(surf, area)
        for i, o in enumerate(ORES):
            r = pygame.Rect(area.x + 2, area.y + 2 + i * 44 - off, area.w - 14, 40)
            if r.bottom < area.y or r.y > area.bottom:
                continue
            sel = i == self.codex_sel
            if sel or ui.hover(r):
                pygame.draw.rect(surf, (18, 36, 30), r)
            if sel:
                pygame.draw.rect(surf, C.CRT_MID, r, 1)
            surf.blit(art.ores[i][0], (r.x + 4, r.y + 4))
            ui.text(surf, o.name, (r.x + 44, r.y + 4), 14, C.WHITE)
            tag = "  // salvage" if o.salvage else ("  // SECOND SKY" if o.universe == "fold" else "")
            ui.text(surf, f"Tier {o.tier}" + tag, (r.x + 44, r.y + 21), 11, C.TIER_COLORS.get(o.tier, C.WHITE))
            if ui.clicked(r):
                self.codex_sel = i
                self.app.audio.play("click")
        ui.pop_clip(surf)
        o = ORES[self.codex_sel]
        d = pygame.Rect(MAIN.x + 316, MAIN.y + 14, 726, MAIN.h - 14)
        ui.panel(surf, d, o.name.upper(), title_color=o.accent)
        big = pygame.transform.scale(art.ores[self.codex_sel][0], (128, 128))
        surf.blit(big, (d.x + 20, d.y + 24))
        pygame.draw.rect(surf, o.accent, (d.x + 20, d.y + 24, 128, 128), 1)
        x = d.x + 170
        y = d.y + 24
        ui.text(surf, f"TIER {o.tier}", (x, y), 16, C.TIER_COLORS.get(o.tier, C.WHITE), bold=True)
        y += 24
        weight = f"{o.weight:+g} t per unit" if o.weight < 0 else f"{o.weight:g} t per unit"
        ui.text(surf, f"Base value {o.value:,} cr   //   {weight}", (x, y), 13, C.GOLD)
        y += 20
        if o.ingot:
            ui.text(surf, f"Refines into: {o.ingot}", (x, y), 13, C.TEAL)
        y += 20
        if o.universe == "fold":
            ui.text(surf, f"Second Sky material: Earth pays {EARTH_XENO_PRICE:.0f}x the Concord rate", (x, y), 13,
                    C.VIOLET)
            y += 20
        found = [p.name for p in PLANETS if any(e[0] == o.key for e in p.ores)]
        if o.salvage:
            found = ["Megastructure ruins (all worlds)"]
        ui.wrapped(surf, "Found on: " + ", ".join(found), (x, y, d.right - x - 20, 40), 13, C.WHITE)
        y = d.y + 186
        for head, body, col in (("VISUAL / PHYSICAL STATE", o.visual, C.CRT),
                                ("MINING MECHANISM / HAZARD", o.hazard, C.AMBER),
                                ("PRIMARY EARTH APPLICATION & UPGRADE USE", o.application, C.CYAN)):
            ui.text(surf, head, (d.x + 20, y), 13, col, bold=True)
            y += 20
            y += ui.wrapped(surf, body, (d.x + 20, y, d.w - 40, 120), 14, C.WHITE) + 16
        # controls reminder
        ui.text(surf, "Terminal hotkeys: 1-9 tabs  |  C constellation  |  ESC return to rig", (d.x + 20, d.bottom - 28),
                12, C.CRT_DIM)
