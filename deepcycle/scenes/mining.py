"""Hands-on extraction: drive the rig, drill strata, survive hazards, return to the pad."""

import math
import random

import pygame

from .. import config as C
from .. import sim
from ..data import upgrades as U
from ..data.ores import ORE_BY_KEY, ORE_INDEX, ORES
from ..data.planets import PLANET_BY_KEY, universe_of
from ..ui import fmt_num, lerp_color, scale_color
from ..world import structures as STR
from ..world.drones import DroneSwarm
from ..world.effects import Beams, Floaters, Particles
from ..world.rig import Rig
from ..world.terrain import (AIR, ARCHIVE, BASE_HARDNESS, BEDROCK, DEEP, FOUNDATION, GAS, LAVA, ORE0, PAD, PAD_HALF,
                             PROTECTED, RELAY, ROCK, RUIN, SKY_ROWS, SOFT, SOIL, UNDRILLABLE, is_ore, ore_of)
from .base import KEYS_DOWN, KEYS_LEFT, KEYS_RIGHT, KEYS_UP, Scene

T = C.TILE
GRAVITY = 760.0
THRUST = 1500.0
MAX_FALL = 760.0
MAX_RISE = 430.0
SAFE_IMPACT = 430.0
CHRONO_PERIOD = 4.0
CHRONO_PRESENT = 2.5
SHATTER_RADIUS = 10
SHATTER_COOLDOWN = 8.0

TILE_COLORS = {SOIL: None, ROCK: None, DEEP: None, BEDROCK: (30, 28, 34), LAVA: (230, 90, 20), GAS: (120, 170, 80),
               RUIN: (50, 200, 180), RELAY: (90, 230, 255), PAD: (230, 190, 50), ARCHIVE: (255, 176, 60),
               FOUNDATION: (150, 152, 156)}

SHORT_ORE = {"iron": "Ferrite", "silicon": "Silicon", "ice": "Water", "titanium": "Ti-V", "pyro": "Pyro",
             "graviton": "Graviton", "cryo": "Cryo", "biomerc": "Bio-Merc", "chrono": "Chrono",
             "darkmatter": "Dark Mtr", "neutronium": "Neutronium"}
STORM_KINDS = ("dust_storm", "time_storm", "acid_rain", "ion_storm")
STORM_INFO = {
    "dust_storm": (18.0, "DUST STORM - visibility and solar charge collapsing", C.AMBER),
    "time_storm": (12.0, "TIME-DILATION STORM", C.VIOLET),
    "acid_rain": (16.0, "ACID RAIN - get underground or fit an Acid Canopy", (140, 230, 90)),
    "ion_storm": (14.0, "ION STORM - energy bleeding, scanner blind", (120, 200, 255)),
}
FUSE_TIME = 3.0
BUILD_KEYS = {pygame.K_1: "refinery", pygame.K_2: "driver", pygame.K_3: "battery", pygame.K_4: "gate"}


def chrono_present(t, x, y):
    off = (((x * 73856093) ^ (y * 19349663)) % 400) / 100.0
    return ((t + off) % CHRONO_PERIOD) < CHRONO_PRESENT


class MiningScene(Scene):
    def __init__(self, app, planet_key):
        super().__init__(app)
        self.state = app.state
        self.audio = app.audio
        self.pk = planet_key
        self.planet = PLANET_BY_KEY[planet_key]
        self.terrain = app.get_terrain(planet_key)
        self.art = app.get_tile_art(planet_key)
        self.pd = self.state.planets[planet_key]
        self.pd["visited"] = True
        self.state.last_planet = planet_key
        self.state.field_planet = planet_key
        from ..assets import MOODS
        self.music_mood = planet_key if planet_key in MOODS else self.planet.galaxy
        self.rng = random.Random()
        self.t = 0.0
        self.time_scale = 1.0
        self.particles = Particles()
        self.floaters = Floaters()
        self.beams = Beams()
        self.shake = 0.0
        self.hurt_flash = 0.0
        self.paused = False
        self.show_contracts = False
        self.show_help = not self.state.tutorial_seen
        self.storm_t = self.rng.uniform(25, 45)
        self.storm_active = 0.0
        self.storm_kind = None
        self.meteor_t = 4.0
        self.meteors = []
        self.lava_t = 0.0
        self.merc_t = 0.0
        self.scan_t = 0.0
        self.scan_ring = 0.0
        self.scan_marks = []
        self.shatter_cd = 0.0
        self.absorb_t = 0.0
        self.calib = 0.0
        self.dead_t = 0.0
        self.was_on_pad = True
        self.on_pad = True
        self.service_cost_acc = 0.0
        self.service_note_t = 0.0
        self.phase_warned = None
        self.recall_confirm = False
        self.minimap = None
        self._light_cache = {}
        self.fold = universe_of(planet_key) == "fold"
        self.fuses = {}          # volatile ore -> seconds until detonation
        self.regrow = []         # [timer, x, y, tile] bloom re-seeding events
        self.mimic_seen = set()  # tile indices of mimic ore the rig has seen through
        self.build_mode = False
        self.build_kind = "refinery"
        self.demolish_armed = None
        self.battery_link = False
        self.drill_variant = None
        self.fire_t = {}
        self._driver_fired = self.pd.get("driver_fired", 0)
        self._gate_moved = (self.pd.get("gate") or {}).get("moved", 0)
        self.sync_relays()
        STR.seat_all(self.terrain, self.structures)   # anything registered since the terrain was made
        self.spawn_rig(full=True)
        self.swarm = DroneSwarm(self, self.state.drones["assigned"].get(planet_key, 0))
        st = self.st
        self.first_strike = st.has("u:first_strike")
        self.free_service = False
        self.auto_scan_t = 10.0
        reveal = {RUIN, ARCHIVE} if st.has("u:ruin_map") else set()
        if st.has("u:relay_beacon"):
            reveal.add(RELAY)
        if reveal:
            tr = self.terrain
            for i, t in enumerate(tr.tiles):
                if t in reveal and not tr.revealed[i]:
                    tr.revealed[i] = 1
                    tr.dirty.add(i)
        self.cam_x = self.rig.x - C.SCREEN_W / 2
        self.cam_y = self.rig.y - C.SCREEN_H * 0.45
        self._build_sky()
        self._build_minimap()
        self.state.notify(f"Rig deployed: {self.planet.name}", C.CRT)

    # ==================================================================================
    # setup helpers
    # ==================================================================================
    @property
    def st(self):
        return self.state.stats()

    def ambient(self):
        a = self.planet.ambient
        if self.st.has("gear:thermal") and a > 20:
            a = 20
        return a

    def cargo_weight(self):
        """Cargo weight as the thrusters feel it (Phase Ballast halves Neutronium-X)."""
        w = self.rig.cargo_weight
        if self.st.has("u:neutron_ballast"):
            w -= 25.0 * self.rig.cargo.get("neutronium", 0)
        return w

    def depot_point(self):
        return (self.terrain.pad_x + PAD_HALF) * T - 8, SKY_ROWS * T - 70

    @property
    def structures(self):
        return self.pd.setdefault("structures", [])

    def spawn_rig(self, full=False):
        x = self.terrain.pad_x * T + T / 2
        y = SKY_ROWS * T - Rig.H / 2 - 0.5
        self.rig = Rig(x, y, self.st, self.ambient())

    def sync_relays(self):
        """Place relays for active calibration contracts on this planet; drop stale ones."""
        active = {c["id"]: c for c in self.state.contracts["active"] if c["kind"] == "calibrate"}
        for cid in list(self.terrain.relays):
            if cid not in active:
                x, y = self.terrain.relays.pop(cid)
                self.terrain.set(x, y, ROCK)
        for cid, c in active.items():
            if c["planet"] == self.pk and cid not in self.terrain.relays:
                self.terrain.place_relay(cid, c["depth_frac"], c["x_frac"])

    def _build_sky(self):
        h = SKY_ROWS * T + 260
        self.sky = pygame.Surface((C.SCREEN_W, h)).convert()
        top, bot = self.planet.sky_top, self.planet.sky_bottom
        for y in range(h):
            k = min(1.0, y / (SKY_ROWS * T))
            pygame.draw.line(self.sky, lerp_color(top, bot, k), (0, y), (C.SCREEN_W, y))
        r = random.Random(self.pk)
        for _ in range(140):
            x, y = r.randrange(C.SCREEN_W), r.randrange(int(SKY_ROWS * T * 0.8))
            c = int(r.uniform(90, 230) * (1 - y / (SKY_ROWS * T)))
            self.sky.fill((c, c, min(255, c + 20)), (x, y, 1 + (r.random() < 0.1), 1))

    def _build_minimap(self):
        tr = self.terrain
        self.minimap = pygame.Surface((tr.w * 2, tr.h * 2)).convert()
        self.minimap.fill((0, 0, 0))
        for i in range(tr.w * tr.h):
            self._paint_minimap(i)
        tr.dirty.clear()

    def _paint_minimap(self, i):
        tr = self.terrain
        x, y = i % tr.w, i // tr.w
        if not tr.revealed[i]:
            color = (0, 0, 0)
        else:
            t = tr.tiles[i]
            if t == AIR:
                color = (12, 14, 26) if y <= tr.surface[x] else (24, 24, 30)
            elif is_ore(t) and ore_of(t).mechanic == "mimic" and i not in self.mimic_seen:
                color = scale_color(self.planet.rock, 0.55)
            elif is_ore(t):
                color = ore_of(t).color if ore_of(t).key != "titanium" else (120, 130, 150)
            elif t == SOIL:
                color = scale_color(self.planet.soil, 0.55)
            elif t == ROCK:
                color = scale_color(self.planet.rock, 0.55)
            elif t == DEEP:
                color = scale_color(self.planet.deep, 0.6)
            else:
                color = TILE_COLORS.get(t) or (60, 60, 60)
        self.minimap.fill(color, (x * 2, y * 2, 2, 2))

    # ==================================================================================
    # events
    # ==================================================================================
    def handle(self, events):
        app = self.app
        for e in events:
            if e.type != pygame.KEYDOWN:
                continue
            if self.show_help:
                if e.key in (pygame.K_h, pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                    self.show_help = False
                    self.state.tutorial_seen = True
                continue
            if self.paused:
                if e.key == pygame.K_ESCAPE:
                    self.paused = False
                    self.recall_confirm = False
                continue
            if self.build_mode:
                if e.key in (pygame.K_ESCAPE, pygame.K_b):
                    self.build_mode = False
                    continue
                if e.key in BUILD_KEYS:
                    self.build_kind = BUILD_KEYS[e.key]
                    self.app.audio.play("click")
                    continue
                if e.key in (pygame.K_x, pygame.K_DELETE):
                    self.try_demolish()
                    continue
            if e.key == pygame.K_b and not self.rig.dead:
                self.build_mode = True
                self.demolish_armed = None
                self.app.audio.play("click")
                continue
            if e.key == pygame.K_ESCAPE:
                self.paused = True
                app.audio.stop_loops()
            elif e.key == pygame.K_h:
                self.show_help = True
            elif e.key == pygame.K_TAB:
                self.show_contracts = not self.show_contracts
            elif self.rig.dead:
                continue
            elif e.key == pygame.K_q:
                self.pulse_cool()
            elif e.key == pygame.K_e:
                self.toggle_anchor()
            elif e.key == pygame.K_f:
                self.scan()
            elif e.key == pygame.K_j:
                self.jettison()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.on_pad:
                self.uplink()

    def uplink(self):
        from .terminal import TerminalScene
        self.app.audio.stop_loops()
        self.app.audio.play("launch", 0.7)
        self.app.save_game()
        self.app.switch(TerminalScene(self.app))

    # ==================================================================================
    # player abilities
    # ==================================================================================
    def pulse_cool(self):
        rig = self.rig
        if rig.cool_cd > 0 or rig.energy < 3:
            return
        st = self.st
        rig.cool_cd = 0.9 * max(0.2, 1 - st["cool_cd"])
        rig.energy -= 3
        rig.heat -= 32 * st.cooling * (1 + st["cool_power"])
        if st.has("u:heat_sink_insight"):
            self.state.gain_insight(0.02)
        self.app.audio.play("cool", 0.6)
        for _ in range(3):
            self.particles.burst(rig.x, rig.y - 4, (160, 230, 255), 6, 140, 0.5, 3, -60)

    def toggle_anchor(self):
        rig = self.rig
        if not rig.on_ground and not rig.anchored:
            self.floaters.add(rig.x, rig.y - 24, "MUST BE GROUNDED", C.AMBER)
            return
        rig.anchored = not rig.anchored
        rig.vx = 0
        self.app.audio.play("anchor", 0.6)
        self.floaters.add(rig.x, rig.y - 24, "ANCHORED" if rig.anchored else "ANCHOR RELEASED", C.CYAN)

    def anchored(self):
        rig = self.rig
        return rig.anchored or (self.st.has("gear:anchor") and rig.drilling and rig.on_ground)

    def scan(self, free=False):
        if not self.st.has("gear:scanner"):
            self.floaters.add(self.rig.x, self.rig.y - 24, "NO SCANNER (WORKSHOP)", C.GREY)
            return
        if self.scan_t > 0 or (self.rig.energy < 6 and not free):
            return
        if self.ion_storm():
            self.floaters.add(self.rig.x, self.rig.y - 24, "ION STORM - SCANNER BLIND", (120, 200, 255))
            return
        if not free:
            self.rig.energy -= 6
        self.scan_t = 6.0
        self.scan_ring = 0.0
        self.app.audio.play("ping", 0.7)
        cx, cy = self.rig.tile()
        r = int(14 * (1 + self.st["light_radius"] + self.st["scan_radius"]))
        tr = self.terrain
        self.scan_marks = []
        for y in range(max(0, cy - r), min(tr.h, cy + r + 1)):
            for x in range(max(0, cx - r), min(tr.w, cx + r + 1)):
                t = tr.tiles[y * tr.w + x]
                if (is_ore(t) or t in (RUIN, RELAY, GAS, LAVA)) and (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.scan_marks.append((x, y))
                    if is_ore(t) and ore_of(t).mechanic == "mimic":
                        self.mimic_seen.add(y * tr.w + x)
                        tr.dirty.add(y * tr.w + x)
                    i = y * tr.w + x
                    if not tr.revealed[i]:
                        tr.revealed[i] = 1
                        tr.dirty.add(i)

    def jettison(self):
        rig = self.rig
        if not rig.cargo:
            return
        key = max(rig.cargo, key=lambda k: ORE_BY_KEY[k].weight * rig.cargo[k])
        n = rig.cargo.pop(key)
        self.floaters.add(rig.x, rig.y - 26, f"JETTISONED {n} {ORE_BY_KEY[key].name}", C.AMBER)
        self.particles.burst(rig.x, rig.y, ORE_BY_KEY[key].color, 14, 120, 0.8, 3)
        self.app.audio.play("anchor", 0.5)

    def recall(self):
        st = self.st
        free = st.has("free_recall")
        cost = 0 if free else int(120 * self.planet.tier * max(0.0, 1 - st["recall_discount"]))
        rig = self.rig
        lost = 0
        if not free:
            for k in list(rig.cargo):
                gone = int(math.ceil(rig.cargo[k] * 0.3))
                rig.cargo[k] -= gone
                lost += gone
                if rig.cargo[k] <= 0:
                    del rig.cargo[k]
        self.state.credits = max(0.0, self.state.credits - cost)
        cargo, heat, hull = rig.cargo, rig.heat, rig.hull
        self.spawn_rig()
        self.rig.cargo, self.rig.hull = cargo, hull
        self.rig.energy = max(self.rig.energy * 0.25, 10)
        self.app.audio.play("phase")
        msg = "Emergency recall" + (f": -{cost} cr, {lost} units lost in transit" if not free else " (Phase-Shift: free)")
        self.state.notify(msg, C.AMBER)
        self.was_on_pad = False
        self.paused = False

    # ==================================================================================
    # damage & death
    # ==================================================================================
    def damage(self, amount, env=False, quiet=False):
        rig = self.rig
        if rig.dead or amount <= 0:
            return
        st = self.st
        if env:
            if st.has("ks:hazardabsorb"):
                if self.absorb_t <= 0:
                    self.floaters.add(rig.x, rig.y - 30, "HAZARD ABSORBED", C.GREEN)
                self.absorb_t = 5.0
                return
            amount *= (1 - min(0.9, st.hazard_resist + st[f"hazard@{self.pk}"])) * st.hazard_scale
            if self.fold:
                amount *= 1.6 * max(0.2, 1 + st["fold_hazard"])
        rig.hull -= amount
        if amount >= 2.5:
            self.hurt_flash = 0.25
            if not quiet:
                self.app.audio.play("hurt", 0.5)
        if rig.hull <= 0:
            self.destroy()

    def destroy(self):
        rig = self.rig
        rig.dead = True
        rig.hull = 0
        rig.cargo = {}
        self.dead_t = 2.6
        self.shake = 18
        self.app.audio.stop_loops()
        self.app.audio.play("explode")
        for c in ((255, 200, 80), (255, 90, 40), (90, 90, 90)):
            self.particles.burst(rig.x, rig.y, c, 40, 320, 1.4, 5, 300)
        self.state.notify("RIG DESTROYED - cargo lost. Salvage tug dispatched.", C.RED, "alert")
        self.state.totals["deaths"] += 1

    def respawn(self):
        fee = int(min(self.state.credits, 150 * self.planet.tier + 0.05 * min(self.state.credits, 20000)))
        self.state.credits -= fee
        self.spawn_rig(full=True)
        self.was_on_pad = True
        self.state.notify(f"Replacement rig delivered to pad (-{fee} cr tow & rebuild)", C.AMBER)

    def explode_at(self, px, py, radius_tiles, dmg, env=True, destroy_ore=True):
        tr = self.terrain
        cx, cy = int(px // T), int(py // T)
        r = int(math.ceil(radius_tiles))
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 > radius_tiles ** 2:
                    continue
                t = tr.get(x, y)
                if t in PROTECTED or y < 1:
                    continue
                if is_ore(t) and not destroy_ore:
                    continue
                tr.set(x, y, AIR)
                self.expose(x, y)
                self.particles.burst(x * T + 16, y * T + 16, (200, 120, 60), 4, 200, 0.6, 3)
        self.particles.burst(px, py, (255, 200, 90), 30, 300, 0.8, 4, 100, glow=True)
        self.particles.burst(px, py, (110, 100, 100), 20, 160, 1.4, 5, -40)
        d = math.hypot(self.rig.x - px, self.rig.y - py)
        if d < (radius_tiles + 1.2) * T:
            self.damage(dmg * (1 - d / ((radius_tiles + 1.2) * T) * 0.5), env=env)
        self.shake = max(self.shake, 10)
        self.app.audio.play("explode", 0.8)

    # ==================================================================================
    # drilling
    # ==================================================================================
    def hardness(self, tile):
        if is_ore(tile):
            o = ore_of(tile)
            h = o.hardness
            if o.mechanic == "hard" and not self.st.has("gear:percussion"):
                h *= 5.0
            if o.mechanic == "crown_hard" and not self.st.has("gear:lattice_bit"):
                h *= 8.0
            return h
        h = BASE_HARDNESS.get(tile, 0.6) * (1 + 0.12 * (self.planet.tier - 1))
        return h * (1.3 if self.fold else 1.0)

    def drill_power(self, tile, direction):
        st = self.st
        rig = self.rig
        p = st.drill_power
        if st.has("ks:overdrill"):
            p *= 3.0
        if self.absorb_t > 0:
            p *= 2.0
        if st.has("thermal_synergy") and rig.heat > st.max_heat * 0.5:
            p *= 1.25
        if st.has("ks:kineticcargo") and direction[1] == 0:
            p *= 1 + 2 * max(0.0, min(1.0, self.cargo_weight() / max(1.0, st.weight_limit)))
        preheat = st.has("gear:preheater")
        if rig.heat < -20 and not preheat:
            p *= 0.65
        if is_ore(tile) and ore_of(tile).mechanic == "cryo" and not preheat:
            p *= 0.2
        extra = st[f"drill@{self.pk}"] + (st["ore_drill"] if is_ore(tile) else st["soft_drill"])
        if self.fold:
            extra += st["fold_drill"]
        depth_m = max(0.0, (rig.y / T - SKY_ROWS) * C.METERS_PER_TILE)
        extra += min(1.0, st["deep_drill"] * depth_m / 100.0)
        if st.has("u:storm_rider") and self.storm_active > 0:
            extra += 0.30
        if st.has("u:drone_escort"):
            extra += 0.05 * self.swarm.counts()["bay"]
        return p * (1 + extra)

    def on_drill_start(self, tx, ty, tile):
        if is_ore(tile) and ore_of(tile).mechanic == "sentient" and not self.st.has("gear:containment"):
            if self.st.has("u:merc_bait") and self.anchored():
                self.floaters.add(tx * T + 16, ty * T - 6, "BAITED - IT HOLDS STILL", (220, 225, 235))
                return
            self.merc_flee(tx, ty)

    def merc_flee(self, tx, ty):
        tr = self.terrain
        rtx, rty = self.rig.tile()
        opts = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = tx + dx, ty + dy
            if (nx, ny) == (rtx, rty):
                continue
            if tr.get(nx, ny) in SOFT and ny > tr.surface[max(0, min(tr.w - 1, nx))]:
                opts.append((nx, ny))
        if not opts:
            self.floaters.add(tx * T + 16, ty * T - 6, "CORNERED!", C.WHITE)
            return False
        nx, ny = self.rng.choice(opts)
        merc = tr.get(tx, ty)
        tr.set(tx, ty, tr.get(nx, ny))
        tr.set(nx, ny, merc)
        self.floaters.add(tx * T + 16, ty * T - 6, "IT FLED", (220, 225, 235))
        self.particles.burst(nx * T + 16, ny * T + 16, (220, 225, 235), 8, 80, 0.5, 2, 0)
        self.rig.drill_target = None
        return True

    def break_tile(self, tx, ty):
        tr = self.terrain
        tile = tr.get(tx, ty)
        tr.set(tx, ty, AIR)
        st = self.st
        cx, cy = tx * T + 16, ty * T + 16
        color = ore_of(tile).color if is_ore(tile) else {SOIL: self.planet.soil, ROCK: self.planet.rock,
                                                          DEEP: self.planet.deep}.get(tile, (120, 120, 120))
        self.particles.burst(cx, cy, color, 14, 180, 0.7, 4)
        self.app.audio.play("break", 0.45)
        self.state.totals["tiles"] += 1
        if st.has("drill_to_hold"):
            self.rig.energy = min(st.max_energy, self.rig.energy + 0.4)
        if is_ore(tile):
            o = ore_of(tile)
            n = 1 + (1 if self.rng.random() < st["rare_yield"] + st[f"yield@{o.key}"] else 0)
            if self.first_strike:
                self.first_strike = False
                n += 3
                self.floaters.add(cx, cy - 34, "FIRST STRIKE +3", C.GOLD, 1.6, 15)
            self.collect(o.key, n, cx, cy)
            if o.mechanic == "cryo" and st.has("u:cryo_quench"):
                self.rig.heat = self.ambient()
                self.floaters.add(self.rig.x, self.rig.y - 30, "QUENCHED", C.CYAN)
            if o.key == "ice" and st.has("u:ice_battery"):
                self.rig.energy = min(st.max_energy, self.rig.energy + 3)
            if o.mechanic == "graviton":
                self.graviton_event(tx, ty)
            elif o.mechanic == "prismatic":
                pool = [e[0] for e in self.planet.ores if e[0] != o.key]
                if pool:
                    k = self.rng.choice(pool)
                    self.collect(k, 1 + (self.rng.random() < 0.4), cx, cy - 14)
                    self.floaters.add(cx, cy - 34, "PRISM SPLIT", o.accent, 1.2, 13)
            elif o.mechanic == "regrow" and self.rng.random() < 0.65:
                self.regrow.append([12.0, tx, ty, tile])
                self.floaters.add(cx, cy - 30, "IT WILL GROW BACK", o.color, 1.4, 12)
            elif o.mechanic == "harmonic":
                self.harmonic_cascade(tile, tx, ty)
            self.fuses.pop((tx, ty), None)
            if st.has("ks:shatterpoint") and self.shatter_cd <= 0:
                self.shatterpoint(tile, tx, ty)
        self.expose(tx, ty)
        if tile == ARCHIVE:
            log = sim.recover_log(self.state, self.pk)
            self.particles.burst(cx, cy, (255, 180, 70), 24, 160, 1.0, 3, 60, glow=True)
            if log:
                self.floaters.add(cx, cy - 18, f"LOG RECOVERED: {log['title'].upper()}", (255, 190, 90), 2.4, 15)
            else:
                self.collect("datacore", 1, cx, cy)
                self.floaters.add(cx, cy - 30, "ARCHIVE ALREADY READ", C.GREY, 1.6)
        elif tile == RUIN:
            luck = 1 + st["ruin_luck"]
            if self.rng.random() < 0.03 * luck and sim.recover_log(self.state, self.pk):
                self.floaters.add(cx, cy - 18, "DATA FRAGMENT DECODED", (255, 190, 90), 2.0, 14)
            elif self.rng.random() < 0.22 * luck:
                self.collect("datacore", 1, cx, cy)
            else:
                self.collect("scrap", 1 + (self.rng.random() < 0.3), cx, cy)
        elif tile == GAS:
            if st.has("demolition"):
                self.particles.burst(cx, cy, (140, 200, 90), 20, 150, 1.0, 4, -50)
                self.floaters.add(cx, cy - 10, "GAS VENTED", C.GREEN)
            else:
                self.explode_at(cx, cy, 2.2, 28)
        else:
            self.state.gain_insight(0.004 * (1 + st["mine_insight"]))

    def collect(self, key, n, x, y):
        st = self.st
        o = ORE_BY_KEY[key]
        rig = self.rig
        dest = "cargo"
        if st.has("ks:tetherless") and key != "datacore":
            self.state.vault[key] = self.state.vault.get(key, 0) + n
            dest = "earth"
        elif st.has("drill_to_gate") and self.pd.get("gate") and key != "datacore":
            self.pd["depot"][key] = self.pd["depot"].get(key, 0) + n
            dest = "gate"
        else:
            space = st.cargo_slots - rig.cargo_units
            if space < n and st.has("u:auto_jettison") and key != "datacore":
                dumped = 0
                for _ in range(n - max(0, space)):
                    cheap = min((k for k in rig.cargo if ORE_BY_KEY[k].value < o.value),
                                key=lambda k: ORE_BY_KEY[k].value, default=None)
                    if cheap is None:
                        break
                    rig.cargo[cheap] -= 1
                    if rig.cargo[cheap] <= 0:
                        del rig.cargo[cheap]
                    space += 1
                    dumped += 1
                if dumped:
                    self.floaters.add(rig.x, rig.y - 46, f"VALUE SORTER: DUMPED {dumped}", C.AMBER, 1.0, 12)
            take = max(0, min(n, space))
            if take < n:
                self.floaters.add(rig.x, rig.y - 34, "CARGO FULL", C.RED)
                self.app.audio.play("error", 0.5)
            if take <= 0:
                return
            rig.cargo[key] = rig.cargo.get(key, 0) + take
            n = take
        self.state.totals["ore"] += n
        self.state.gain_insight(o.insight * n * (1 + st["mine_insight"]))
        sim.record_harvest(self.state, self.pk, key, n)
        suffix = {"cargo": "", "earth": " >> EARTH", "gate": " >> GATE"}[dest]
        self.floaters.add(x, y - 8, f"+{n} {o.name}{suffix}", o.accent if o.tier > 1 else C.WHITE, 1.2, 14)
        if dest != "cargo":
            self.beams.add(x, y, rig.x, -200 + self.cam_y, o.accent, 0.4)
        self.app.audio.play("ore", 0.35)

    def graviton_event(self, tx, ty):
        rig = self.rig
        if self.anchored():
            self.floaters.add(rig.x, rig.y - 30, "ANCHORED - PULL RESISTED", C.CYAN)
            self.particles.burst(tx * T + 16, ty * T + 16, (120, 160, 255), 20, 90, 1.0, 3, 0, glow=True)
            if self.st.has("u:gravity_surf"):
                self.collect("graviton", 2, tx * T + 16, ty * T)
            return
        tr = self.terrain
        rr = rig.rect().inflate(4, 4)
        moved = 0
        keep_clear = STR.footprint_cells(self.structures)
        for y in range(ty - 3, ty + 4):
            for x in range(tx - 3, tx + 4):
                if (x - tx) ** 2 + (y - ty) ** 2 > 9 or tr.get(x, y) != AIR or y <= tr.surface[max(0, min(tr.w - 1, x))]:
                    continue
                if (x, y) in keep_clear:
                    continue
                if rr.colliderect(pygame.Rect(x * T, y * T, T, T)):
                    continue
                if self.rng.random() < 0.45:
                    tr.set(x, y, SOIL)
                    moved += 1
                    self.beams.add(x * T + 16, y * T + 16, tx * T + 16, ty * T + 16, (120, 150, 255), 0.5)
        dx, dy = tx * T + 16 - rig.x, ty * T + 16 - rig.y
        d = max(1.0, math.hypot(dx, dy))
        rig.vx += dx / d * 260
        rig.vy += dy / d * 200
        self.shake = max(self.shake, 9)
        self.app.audio.play("anchor", 0.8)
        self.floaters.add(rig.x, rig.y - 30, "GRAVITIC COLLAPSE! [E] TO ANCHOR", C.RED)
        self.damage(10 + moved * 2.5, env=True)

    def shatterpoint(self, tile, tx, ty):
        tr = self.terrain
        hits = []
        for y in range(max(0, ty - SHATTER_RADIUS), min(tr.h, ty + SHATTER_RADIUS + 1)):
            for x in range(max(0, tx - SHATTER_RADIUS), min(tr.w, tx + SHATTER_RADIUS + 1)):
                if tr.tiles[y * tr.w + x] == tile and (x - tx) ** 2 + (y - ty) ** 2 <= SHATTER_RADIUS ** 2:
                    hits.append((x, y))
        if not hits:
            return
        self.shatter_cd = SHATTER_COOLDOWN
        o = ore_of(tile)
        for x, y in hits:
            tr.set(x, y, AIR)
            self.beams.add(tx * T + 16, ty * T + 16, x * T + 16, y * T + 16, o.accent, 0.6)
            self.particles.burst(x * T + 16, y * T + 16, o.color, 10, 200, 0.6, 3, 300, glow=o.glow)
        self.collect(o.key, len(hits), tx * T + 16, ty * T - 20)
        self.shake = max(self.shake, 8)
        self.app.audio.play("keystone", 0.5)
        self.floaters.add(tx * T + 16, ty * T - 40, f"SHATTERPOINT x{len(hits)}", C.RED, 1.8, 18)

    # ==================================================================================
    # update
    # ==================================================================================
    def update(self, dt):
        app = self.app
        if self.paused or self.show_help:
            return
        self.t += dt
        self.update_hazards(dt)
        rdt = dt * self.time_scale
        if self.rig.dead:
            self.dead_t -= dt
            if self.dead_t <= 0:
                self.respawn()
        else:
            self.update_rig(rdt)
        self.particles.update(dt)
        self.floaters.update(dt)
        self.beams.update(dt)
        self.update_meteors(dt)
        self.update_ore_events(dt)
        self.shake = max(0.0, self.shake - dt * 30)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.shatter_cd = max(0.0, self.shatter_cd - dt)
        self.absorb_t = max(0.0, self.absorb_t - dt)
        self.scan_t = max(0.0, self.scan_t - dt)
        self.scan_ring += dt * 500
        self.service_note_t = max(0.0, self.service_note_t - dt)
        # lava flow & bio-mercurite creep
        self.lava_t += dt
        if self.lava_t >= 0.3:
            self.lava_t = 0.0
            self.flow_lava()
        self.merc_t += dt
        if self.merc_t >= 1.6:
            self.merc_t = 0.0
            self.creep_mercurite()
        # camera
        tx = self.rig.x - C.SCREEN_W / 2
        ty = self.rig.y - C.SCREEN_H * 0.45
        k = min(1.0, dt * 6)
        self.cam_x += (tx - self.cam_x) * k
        self.cam_y += (ty - self.cam_y) * k
        tr = self.terrain
        self.cam_x = max(0.0, min(tr.w * T - C.SCREEN_W, self.cam_x))
        self.cam_y = max(0.0, min(tr.h * T - C.SCREEN_H, self.cam_y))
        # minimap refresh
        if tr.dirty:
            for i in tr.dirty:
                self._paint_minimap(i)
            tr.dirty.clear()
        # audio loops
        rig = self.rig
        self.swarm.update(dt)
        self.update_outpost(dt)
        self.update_audio()
        sim.check_conditions(self.state, self.pk, rig.heat / self.st.max_heat, rig.hull / self.st.max_hull)

    def update_rig(self, dt):
        app = self.app
        st = self.st
        rig = self.rig
        tr = self.terrain
        rig.anim += dt
        rig.cool_cd = max(0.0, rig.cool_cd - dt)
        left = app.held(*KEYS_LEFT)
        right = app.held(*KEYS_RIGHT)
        up = app.held(*KEYS_UP)
        down = app.held(*KEYS_DOWN)
        anchored = self.anchored()
        powered = rig.energy > 0
        weight = self.cargo_weight()
        wfrac = max(0.0, weight / max(1.0, st.weight_limit))
        over = weight > st.weight_limit
        grav = GRAVITY * self.planet.gravity * self.gravity_flux()
        lev = rig.cargo.get("levitite", 0)
        if lev:
            grav *= max(0.25, 1 - 0.06 * lev)

        # -- horizontal ---------------------------------------------------------------
        maxv = 210.0
        if st.has("ks:kineticcargo"):
            maxv *= 1 + min(1.0, wfrac)
        if not powered:
            maxv *= 0.4
        ax = 0
        if not rig.anchored:
            if left:
                ax -= 1
            if right:
                ax += 1
        if ax:
            rig.facing = ax
        if anchored:
            rig.vx = 0.0
        elif not ax and not rig.on_ground:
            # corner correction: with no steering input, glide toward the centre of the
            # current column so the rig slips into 1-tile shafts going up or down
            col_center = int(rig.x // T) * T + T / 2
            rig.vx *= math.exp(-6 * dt)
            rig.nudge_x(tr, col_center, 170, dt)
        elif ax:
            rig.vx += ax * (1600 if rig.on_ground else 900) * dt
            rig.vx = max(-maxv, min(maxv, rig.vx))
        else:
            rig.vx *= math.exp(-(12 if rig.on_ground else 1.5) * dt)
            if abs(rig.vx) < 2:
                rig.vx = 0.0

        # -- vertical -----------------------------------------------------------------
        rig.thrusting = up and powered and not anchored and not over
        if up and over and int(self.t * 2) % 2 == 0:
            self.floaters.add(rig.x, rig.y - 30, "OVERWEIGHT - THRUSTERS LOCKED [J]", C.RED, 0.6)
        if rig.thrusting:
            rig.vy -= THRUST * st.thrust / (1 + 0.6 * min(1.0, wfrac)) * dt
            if self.rng.random() < 0.6:
                for nx in (-8, 8):
                    self.particles.spark(rig.x + nx, rig.y + 14, (255, 150, 60), self.rng.uniform(-30, 30),
                                         self.rng.uniform(80, 160), 0.3, 2, 0)
        if not anchored:
            rig.vy += grav * dt
        else:
            rig.vy = max(0.0, rig.vy)
        # neutronium gravity wells
        cx, cy = rig.tile()
        best = None
        for y in range(cy - 4, cy + 5):
            for x in range(cx - 4, cx + 5):
                t = tr.get(x, y)
                if is_ore(t) and ore_of(t).mechanic == "dense":
                    d = math.hypot(x * T + 16 - rig.x, y * T + 16 - rig.y)
                    if best is None or d < best[0]:
                        best = (d, x * T + 16, y * T + 16)
        if best and not anchored:
            d, px, py = best
            pull = 240 * max(0.0, 1 - d / (5 * T))
            rig.vx += (px - rig.x) / max(1, d) * pull * dt
            rig.vy += (py - rig.y) / max(1, d) * pull * dt
        rig.vy = max(-MAX_RISE, min(MAX_FALL, rig.vy))
        impact = rig.move(tr, dt)
        if impact > SAFE_IMPACT:
            dmg = (impact - SAFE_IMPACT) * 0.09 * max(0.0, 1 - st["fall_resist"])
            if st.has("u:soft_landing") and impact < SAFE_IMPACT * 2:
                dmg = 0.0
            self.damage(dmg)
            self.shake = max(self.shake, dmg * 0.6)
            self.particles.burst(rig.x, rig.bottom, (150, 140, 130), 10, 140, 0.5, 3)

        # -- drilling -----------------------------------------------------------------
        want = None
        if powered and not rig.dead:
            if down and rig.on_ground:
                want = (0, 1)
            elif left and rig.on_ground and rig.touch_left:
                want = (-1, 0)
            elif right and rig.on_ground and rig.touch_right:
                want = (1, 0)
        drilling_ore = None
        if want:
            if want == (0, 1):
                tx, ty = int(rig.x // T), int((rig.bottom + 1) // T)
            elif want[0] > 0:
                tx, ty = int((rig.right + 1) // T), int(rig.y // T)
            else:
                tx, ty = int((rig.left - 1) // T), int(rig.y // T)
            tile = tr.get(tx, ty)
            if tile in UNDRILLABLE:
                rig.drilling = False
                rig.drill_target = None
                if tile in (BEDROCK, PAD, RELAY) and self.rng.random() < 0.08:
                    self.particles.burst(tx * T + 16, ty * T + 16, (255, 230, 150), 3, 120, 0.3, 2, 0, glow=True)
                    msg = "LANDING PAD - DRIVE OFF IT TO DIG" if tile == PAD else "UNDRILLABLE"
                    self.floaters.add(rig.x, rig.y - 28, msg, C.AMBER if tile == PAD else C.GREY, 1.2)
            else:
                rig.drilling = True
                rig.drill_dir = want
                h = self.hardness(tile)
                self.drill_variant = 0 if h < 0.45 else 1 if h < 0.8 else 2 if h < 1.3 else 3 if h < 2.5 else 4
                if rig.drill_target != (tx, ty):
                    rig.drill_target = (tx, ty)
                    rig.drill_progress = 0.0
                    self.on_drill_start(tx, ty, tile)
                    tile = tr.get(tx, ty)
                if want == (0, 1):
                    rig.nudge_x(tr, tx * T + T / 2, 150, dt)
                if rig.drill_target is not None:
                    present = True
                    if is_ore(tile):
                        drilling_ore = ore_of(tile)
                        if drilling_ore.mechanic == "temporal" and not st.has("gear:phase_anchor"):
                            present = chrono_present(self.t, tx, ty)
                    mech = drilling_ore.mechanic if drilling_ore else ""
                    if mech == "repulsor" and not anchored:
                        present = False
                        rig.vx -= want[0] * 900 * dt
                        rig.vy -= want[1] * 700 * dt
                        if self.rng.random() < 0.05:
                            self.floaters.add(rig.x, rig.y - 30, "REPULSED - ANCHOR [E] TO BITE", (255, 120, 150), 0.8)
                        if self.rng.random() < 0.4:
                            self.particles.spark(tx * T + 16, ty * T + 16, (255, 120, 150),
                                                 -want[0] * 200, -want[1] * 200, 0.3, 2)
                        rig.drill_progress = 0.0
                    if mech == "corrosive" and not st.has("gear:acid_bit"):
                        self.damage(6.0 * dt, quiet=True)
                        if self.rng.random() < 0.4:
                            self.particles.burst(tx * T + 16, ty * T + 16, (140, 255, 90), 2, 60, 0.6, 2, -30)
                        if self.rng.random() < 0.02:
                            self.floaters.add(rig.x, rig.y - 30, "ACID ETCHING THE HULL", (140, 255, 90), 0.8)
                    if mech == "solar":
                        rig.energy = min(st.max_energy, rig.energy + 10.0 * dt)
                    if present:
                        rig.drill_progress += dt * self.drill_power(tile, want) / self.hardness(tile)
                        self.phase_warned = None
                        if self.rng.random() < 0.5:
                            ex = tx * T + 16 - want[0] * 14
                            ey = ty * T + 16 - want[1] * 14
                            col = drilling_ore.color if drilling_ore else self.planet.rock
                            self.particles.burst(ex, ey, col, 1, 120, 0.4, 3, 400)
                    else:
                        if rig.drill_progress > 0 or self.phase_warned != (tx, ty):
                            self.floaters.add(tx * T + 16, ty * T - 6, "PHASE SHIFT", C.GOLD, 0.9)
                            if self.phase_warned != (tx, ty):
                                self.app.audio.play("phase", 0.4)
                            self.phase_warned = (tx, ty)
                        if not st.has("u:chrono_echo"):
                            rig.drill_progress = 0.0
                    if drilling_ore and ((drilling_ore.mechanic == "hard" and not st.has("gear:percussion"))
                                         or (drilling_ore.mechanic == "crown_hard"
                                             and not st.has("gear:lattice_bit"))):
                        rig.ricochet_t += dt
                        if rig.ricochet_t > 0.55:
                            rig.ricochet_t = 0
                            rig.vx -= want[0] * 140
                            self.damage(1.5, quiet=True)
                            self.app.audio.play("clank", 0.5)
                            self.particles.burst(tx * T + 16 - want[0] * 16, ty * T + 16 - want[1] * 16,
                                                 (255, 240, 180), 8, 220, 0.3, 2, 0, glow=True)
                            need = "LATTICE BIT" if drilling_ore.mechanic == "crown_hard" else "PERCUSSION HEAD"
                            self.floaters.add(rig.x, rig.y - 30, f"RICOCHET - NEED {need}", C.AMBER, 0.8)
                    if rig.drill_progress >= 1.0:
                        self.break_tile(tx, ty)
                        rig.drill_target = None
                        rig.drill_progress = 0.0
        else:
            rig.drilling = False
            rig.drill_target = None
            rig.drill_progress = 0.0
            rig.ricochet_t = 0.0

        # -- energy -------------------------------------------------------------------
        drain = 0.10
        if rig.thrusting:
            drain += 2.2 * max(0.2, 1 + st["thrust_energy"])
        if rig.drilling:
            drain += 1.2 * max(0.25, 1 + st["drill_energy"]) * (4.0 if st.has("ks:tetherless") else 1.0)
            if drilling_ore and drilling_ore.mechanic == "void":
                drain += -3.0 if st.has("u:void_siphon") else 5.0
        if abs(rig.vx) > 5:
            drain += 0.15
        if self.storm_active > 0 and self.storm_kind == "dust_storm" and cy - SKY_ROWS < 12:
            drain += 0.6
        regen = st["energy_regen"]
        near_lava = any((x, y) in tr.lava_cells for x in range(cx - 2, cx + 3) for y in range(cy - 2, cy + 3))
        if st.has("ks:geothermal") and (near_lava or self.planet.ambient >= 50):
            regen += 6.0
        if self.absorb_t > 0:
            regen += 5.0
        rig.energy = max(0.0, min(st.max_energy, rig.energy - (drain - regen) * dt))

        # -- heat & environment ---------------------------------------------------------
        src = 0.0
        if rig.drilling:
            src += 7.0
            if drilling_ore:
                h = drilling_ore.heat
                if h > 0:
                    h *= max(0.0, 1 + st[f"heat@{drilling_ore.key}"])
                src += h
        if rig.thrusting:
            src += 3.0
        in_lava = any(tr.get(x, y) == LAVA for x in range(int(rig.left // T), int((rig.right - 0.01) // T) + 1)
                      for y in range(int(rig.top // T), int((rig.bottom - 0.01) // T) + 1))
        if in_lava:
            k = 0.25 if st.has("gear:thermal") else 1.0
            if st.has("u:lava_surfer"):
                k *= 0.1
            src += 30 * k
            self.damage(20 * k * dt, env=True, quiet=True)
            if self.rng.random() < 0.3:
                self.particles.burst(rig.x, rig.bottom, (255, 140, 40), 2, 100, 0.5, 3, -100, glow=True)
        cool = 0.22 * st.cooling
        rig.heat += (src - cool * (rig.heat - self.ambient())) * dt
        if rig.heat > st.max_heat:
            if st.has("ks:overdrill"):
                rig.heat = st.max_heat
                self.damage(4.0 * dt, quiet=True)
            else:
                self.thermal_detonation()
        depth_frac = tr.depth_frac(cy)
        hz = self.planet.hazards
        if "pressure" in hz and depth_frac > 0.5 and not st.has("gear:pressure"):
            self.damage(2.2 * dt, env=True, quiet=True)
        if "radiation" in hz and not st.has("gear:radiation"):
            self.damage(1.4 * dt, env=True, quiet=True)

        # -- relay calibration ------------------------------------------------------------
        near = self.near_relay()
        if near and app.held(pygame.K_c):
            self.calib += dt / (1.25 if st.has("u:relay_beacon") else 2.5)
            if self.rng.random() < 0.5:
                x, y = self.terrain.relays[near]
                self.beams.add(rig.x, rig.y, x * T + 16, y * T + 6, C.CYAN, 0.2)
            if self.calib >= 1.0:
                x, y = self.terrain.relays.pop(near)
                self.terrain.calibrated.add((x, y))
                self.calib = 0.0
                sim.complete_calibration(self.state, near)
                self.app.audio.play("ping")
        else:
            self.calib = 0.0

        # -- pad & services -----------------------------------------------------------------
        rtx = int(rig.x // T)
        self.on_pad = (rig.on_ground and abs(rig.bottom - SKY_ROWS * T) < 2
                       and abs(rtx - tr.pad_x) <= PAD_HALF and not rig.dead)
        if self.on_pad and not self.was_on_pad:
            self.unload()
        if self.on_pad:
            self.service(dt)
        else:
            self.free_service = False
        self.was_on_pad = self.on_pad
        tr.reveal(cx, cy, 4 + int(2 * st["light_radius"]))
        if st.has("u:deep_signal") and st.has("gear:scanner") and depth_frac > 0.5:
            self.auto_scan_t -= dt
            if self.auto_scan_t <= 0:
                self.auto_scan_t = 10.0
                self.scan(free=True)

    # ==================================================================================
    # surface outposts, audio director, build mode
    # ==================================================================================
    def update_outpost(self, dt):
        rig = self.rig
        st = self.st
        link = False
        if not rig.dead:
            for s in self.structures:
                if s["kind"] != "battery" or s.get("y") is None:
                    continue
                bx, by = STR.center_px(s)
                if math.hypot(rig.x - bx, rig.y - by) < U.BATTERY_RANGE * T * (1 + st["battery_range"]):
                    link = True
                    rig.energy = min(st.max_energy, rig.energy + U.BATTERY_CHARGE * (1 + st["battery_charge"]) * dt)
                    if self.rng.random() < 0.3:
                        self.beams.add(bx + self.rng.uniform(-10, 10), by - 22, rig.x, rig.y, (150, 255, 200), 0.12)
        if link and not self.battery_link:
            self.floaters.add(rig.x, rig.y - 30, "BATTERY LINK - RECHARGING", (150, 255, 200))
            self.app.audio.play("battery", 0.5)
        self.battery_link = link
        # mass-driver launches mirror the simulation's pod counter
        fired = self.pd.get("driver_fired", 0)
        drivers = [i for i, s in enumerate(self.structures) if s["kind"] == "driver" and s.get("y") is not None]
        if fired > self._driver_fired and drivers:
            i = self.rng.choice(drivers)
            if self.fire_t.get(i, 0) <= 0:
                self.fire_t[i] = 1.0
                s = self.structures[i]
                tip_x, tip_y = s["x"] * T + 2 * T + 18, s["y"] * T + 2
                self.particles.burst(tip_x, tip_y, (255, 240, 200), 8, 300, 0.6, 2, -150, angle=-1.1, spread=0.5,
                                     glow=True)
                if self.on_screen(tip_x, tip_y):
                    self.app.audio.play("launch", 0.15)
        self._driver_fired = fired
        for i in list(self.fire_t):
            self.fire_t[i] -= dt * 1.5
            if self.fire_t[i] <= 0:
                del self.fire_t[i]
        # refinery smoke while there is ore to smelt
        raw = any(not sim.is_ingot_key(k) and ORE_BY_KEY[k].ingot for k in self.pd["depot"])
        for s in self.structures:
            if s["kind"] == "refinery" and s.get("y") is not None and raw and self.rng.random() < dt * 6:
                self.particles.burst(s["x"] * T + 16, s["y"] * T - 14, (110, 110, 116), 1, 30, 2.0, 5, -40,
                                     angle=-1.57, spread=0.6)
        # gate intake: ore streams into the ring
        gate = self.pd.get("gate")
        if gate:
            moved = gate.get("moved", 0)
            gs = next((s for s in self.structures if s["kind"] == "gate" and s.get("y") is not None), None)
            if moved > self._gate_moved and gs:
                gx, gy = STR.center_px(gs)
                dx, dy = self.depot_point()
                self.beams.add(dx, dy, gx, gy - 6, (180, 120, 255), 0.25)
            self._gate_moved = moved

    def on_screen(self, x, y, margin=80):
        return -margin < x - self.cam_x < C.SCREEN_W + margin and -margin < y - self.cam_y < C.SCREEN_H + margin

    def update_audio(self):
        a = self.app.audio
        rig = self.rig
        alive = not rig.dead and not self.paused
        a.drill(self.drill_variant if (rig.drilling and alive) else None)
        a.loop("thrust", rig.thrusting and alive, 0.3)
        heat = rig.heat / self.st.max_heat if alive else 0.0
        a.loop("klaxon_fast", heat > 0.93, 0.45)
        a.loop("klaxon", 0.82 < heat <= 0.93, 0.4)
        gate = self.pd.get("gate")
        band, vol = None, 0.0
        gs = next((s for s in self.structures if s["kind"] == "gate" and s.get("y") is not None), None)
        if gate and gs and alive and gate.get("level", 0) > 0:
            gx, gy = STR.center_px(gs)
            vol = max(0.0, 1 - math.hypot(rig.x - gx, rig.y - gy) / (16 * T)) * 0.5
            band = 2 if gate.get("offline", 0) > 0 else gate.get("band", 0)
        for b in range(3):
            a.loop(f"gate_hum{b}", band == b and vol > 0.02, vol)
        if a.music:
            a.music.set_depth(self.terrain.depth_frac(int(rig.y // T)))
            a.music.set_tension(max(0.0, (heat - 0.6) / 0.4))

    def hovered_structure(self):
        mx, my = self.app.ui.mouse
        return STR.structure_at(self.structures, int((mx + self.cam_x) // T), int((my + self.cam_y) // T))

    def try_demolish(self):
        s = self.hovered_structure()
        if s is None:
            self.floaters.add(self.rig.x, self.rig.y - 30, "HOVER A STRUCTURE TO DEMOLISH", C.GREY)
            return
        if self.demolish_armed is not s:
            self.demolish_armed = s
            self.floaters.add(self.rig.x, self.rig.y - 30, "PRESS X AGAIN TO CONFIRM DEMOLITION", C.AMBER)
            return
        ok, msg = sim.demolish_structure(self.state, self.pk, s)
        self.demolish_armed = None
        if ok:
            cx, cy = STR.center_px(s)
            self.particles.burst(cx, cy, (120, 120, 130), 40, 260, 1.2, 5, 400)
            self.shake = max(self.shake, 8)
            self.app.audio.play("demolish", 0.7)
            self.state.notify(msg, C.AMBER)

    def draw_structures(self, surf, cam_x, cam_y):
        gate = self.pd.get("gate")
        has_raw = any(not sim.is_ingot_key(k) and ORE_BY_KEY[k].ingot for k in self.pd["depot"])
        for i, s in enumerate(self.structures):
            if s.get("y") is None:
                continue
            px, py = s["x"] * T - cam_x, s["y"] * T - cam_y
            w, h = STR.size(s["kind"])
            if px > C.SCREEN_W + 60 or px + w * T < -60 or py > C.SCREEN_H + 60 or py + h * T < -160:
                continue
            info = {"active": bool(self.pd["depot"]) if s["kind"] == "driver" else has_raw,
                    "fire": self.fire_t.get(i, 0.0), "gate": gate, "charging": self.battery_link}
            STR.draw(surf, s, px, py, self.t, info)
            if s is self.demolish_armed:
                pygame.draw.rect(surf, C.RED, (px - 2, py - 2, w * T + 4, h * T + 4), 2)

    def draw_build(self, surf):
        ui = self.app.ui
        tr = self.terrain
        kind = self.build_kind
        spec = U.STRUCTURES[kind]
        w, h = STR.size(kind)
        pal = pygame.Rect(C.SCREEN_W // 2 - 470, C.SCREEN_H - 122, 940, 86)
        over_palette = pal.collidepoint(ui.mouse)
        # placement ghost
        if not over_palette and not self.rig.dead:
            x0 = int((ui.mouse[0] + self.cam_x) // T) - w // 2
            ok, reason, g = STR.check_site(tr, self.structures, kind, x0, self.rig.rect())
            block = sim.placement_block(self.state, self.pk, kind)
            if ok and block:
                ok, reason = False, block
            if g is None:
                cols = range(max(1, x0), min(tr.w - 1, x0 + w))
                g = min((STR.top_solid(tr, c) for c in cols), default=SKY_ROWS)
            px, py = x0 * T - self.cam_x, (g - h) * T - self.cam_y
            color = (90, 255, 140) if ok else (255, 90, 80)
            STR.draw(surf, {"kind": kind}, px, py, self.t,
                     {"active": True, "gate": {"level": 1, "stability": 100.0}}, ghost=color)
            pygame.draw.line(surf, color, (px, py + h * T + 2), (px + w * T, py + h * T + 2), 3)
            ui.text(surf, spec["name"].upper() if ok else reason.upper(), (px + w * T / 2, py - 30), 13, color,
                    anchor="center", bold=True)
            if ui.click and not pal.collidepoint(ui.click):
                ui.click = None
                if ok:
                    placed, msg = sim.place_structure(self.state, self.pk, kind, x0)
                    if placed:
                        STR.place(tr, self.structures[-1], g)
                        cx, cy = STR.center_px(self.structures[-1])
                        self.particles.burst(cx, cy + h * T / 2, (200, 190, 170), 40, 220, 1.0, 4, 300)
                        self.shake = max(self.shake, 5)
                        self.app.audio.play("build", 0.7)
                        self.state.notify(msg, C.GOLD)
                else:
                    self.app.audio.play("error")
        if ui.rclick:
            ui.rclick = None
            self.build_mode = False
        hs = self.hovered_structure()
        if hs is not None:
            hx, hy = hs["x"] * T - self.cam_x, hs["y"] * T - self.cam_y
            hw, hh = STR.size(hs["kind"])
            pygame.draw.rect(surf, C.AMBER, (hx - 3, hy - 3, hw * T + 6, hh * T + 6), 1)
            refund = int(sim.structure_cost(self.state, hs["kind"])[0] * 0.5)
            ui.text(surf, f"[X] DEMOLISH (+{refund:,} cr)", (hx + hw * T / 2, hy + hh * T + 10), 12, C.AMBER,
                    anchor="center", bold=True)
        # palette
        self._hud_panel(surf, pal, 225)
        ui.text(surf, "BUILD MODE  //  click: place   1-4: select   X: demolish   B / ESC / right-click: exit",
                (pal.centerx, pal.y - 20), 13, C.GOLD, anchor="center", bold=True)
        for i, k in enumerate(U.STRUCT_ORDER):
            sp = U.STRUCTURES[k]
            r = pygame.Rect(pal.x + 8 + i * 233, pal.y + 8, 225, 70)
            sel = k == kind
            block = sim.placement_block(self.state, self.pk, k)
            pygame.draw.rect(surf, (30, 40, 24) if sel else (10, 18, 18), r)
            pygame.draw.rect(surf, C.GOLD if sel else C.CRT_DIM, r, 2 if sel else 1)
            ui.text(surf, f"{i + 1} {sp['name'].upper()}", (r.x + 8, r.y + 6), 13, C.WHITE if sel else C.CRT,
                    bold=True)
            ui.text(surf, f"{sim.structure_count(self.pd, k)}/{sp['max']}", (r.right - 8, r.y + 6), 12, C.GREY,
                    anchor="topright")
            credits, mats = sim.structure_cost(self.state, k)
            ui.text(surf, f"{fmt_num(credits)} cr", (r.x + 8, r.y + 25), 12,
                    C.GOLD if self.state.credits >= credits else C.RED)
            mat_text = ", ".join(f"{n} {SHORT_ORE.get(m, m)}" for m, n in mats.items()) + " ingots"
            enough = all(self.state.ingots.get(m, 0) >= n for m, n in mats.items())
            ui.text(surf, mat_text, (r.x + 8, r.y + 40), 11, C.CRT if enough else C.RED)
            ui.text(surf, block.upper() if block else "READY", (r.x + 8, r.y + 54), 10,
                    C.RED if block else C.GREEN)
            if ui.hover(r):
                ui.tooltip([(sp["name"], C.GOLD), sp["desc"], f"Footprint {sp['w']}x{sp['h']} tiles, surface only."])
            if ui.clicked(r):
                self.build_kind = k
                self.app.audio.play("click")

    def thermal_detonation(self):
        rig = self.rig
        self.state.notify("THERMAL DETONATION! Pulse-cool [Q] when heat climbs.", C.RED, "alert")
        self.explode_at(rig.x, rig.y, 1.8, 0, env=False, destroy_ore=True)
        rig.heat = self.ambient() + 15
        if self.st.has("u:thermal_cascade"):
            self.floaters.add(rig.x, rig.y - 30, "CASCADE DAMPED", C.CYAN)
        else:
            self.damage(self.st.max_hull * 0.35)
        self.shake = 16

    def unload(self):
        rig = self.rig
        if not rig.cargo:
            return
        st = self.st
        self.free_service = st.has("u:overcharge") and rig.cargo_units >= st.cargo_slots
        if st.has("u:pad_refund"):
            fee = int(0.02 * sum(ORE_BY_KEY[k].value * n for k, n in rig.cargo.items()))
            if fee:
                self.state.add_credits(fee)
                self.floaters.add(rig.x, rig.y - 46, f"SPOTTER'S FEE +{fee} cr", C.GOLD, 1.6, 13)
        units = 0
        cores = 0
        depot = self.pd["depot"]
        for k, n in rig.cargo.items():
            if k == "datacore":
                cores += n
                continue
            depot[k] = depot.get(k, 0) + n
            units += n
        rig.cargo = {}
        self.app.audio.play("unload")
        if units:
            self.state.notify(f"Unloaded {units} units into the {self.planet.name} depot", C.CRT)
            self.floaters.add(rig.x, rig.y - 30, f"UNLOADED {units}", C.CRT, 1.6, 16)
        if cores:
            self.state.gain_insight(cores, "data cores decoded")
            if st.has("u:lucky_core"):
                self.state.add_credits(150 * cores)

    def service(self, dt):
        rig = self.rig
        st = self.st
        tier_k = (1 + 0.4 * (self.planet.tier - 1)) * max(0.0, 1 - st["pad_discount"])
        if self.free_service:
            tier_k = 0.0
        cost = 0.0
        if rig.hull < st.max_hull:
            amt = min(st.max_hull - rig.hull, 80 * dt)
            c = amt * 0.6 * tier_k
            if self.state.credits >= c:
                rig.hull += amt
                cost += c
            elif rig.hull < st.max_hull * 0.4:
                rig.hull += amt  # subsidised emergency patch: a broke contractor can still dig
        if rig.energy < st.max_energy:
            amt = min(st.max_energy - rig.energy, 80 * dt)
            c = amt * 0.25 * tier_k
            if self.state.credits >= c:
                rig.energy += amt
                cost += c
            elif rig.energy < st.max_energy * 0.4:
                rig.energy += amt  # subsidised emergency charge
        if cost:
            self.state.credits -= cost
            self.service_cost_acc += cost
            self.service_note_t = 1.5
        rig.heat += (self.ambient() - rig.heat) * min(1.0, dt * 2)

    def near_relay(self):
        rig = self.rig
        for cid, (x, y) in self.terrain.relays.items():
            if math.hypot(x * T + 16 - rig.x, y * T + 16 - rig.y) < 1.8 * T:
                return cid
        return None

    # ==================================================================================
    # galaxy ore mechanics
    # ==================================================================================
    def gravity_flux(self):
        if "gravity_flux" not in self.planet.hazards or self.st.has("gear:anchor"):
            return 1.0
        return 1.0 + 0.45 * math.sin(self.t * 0.35)

    def ion_storm(self):
        return (self.storm_active > 0 and self.storm_kind == "ion_storm"
                and not self.st.has("gear:ion_shield"))

    def expose(self, x, y):
        """A tile next to (x, y) just opened up: volatile ore touched by air starts its fuse."""
        tr = self.terrain
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            t = tr.get(nx, ny)
            if is_ore(t) and ore_of(t).mechanic == "volatile" and (nx, ny) not in self.fuses:
                self.fuses[(nx, ny)] = FUSE_TIME
                self.floaters.add(nx * T + 16, ny * T - 4, "FUSE LIT!", C.RED, 1.2, 14)
                self.app.audio.play("alert", 0.35)

    def harmonic_cascade(self, tile, tx, ty):
        tr = self.terrain
        seen, stack, hits = {(tx, ty)}, [(tx, ty)], []
        while stack and len(hits) < 14:
            x, y = stack.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and tr.get(*n) == tile:
                    seen.add(n)
                    hits.append(n)
                    stack.append(n)
        if not hits:
            return
        o = ore_of(tile)
        for x, y in hits:
            tr.set(x, y, AIR)
            self.beams.add(tx * T + 16, ty * T + 16, x * T + 16, y * T + 16, o.accent, 0.5)
            self.particles.burst(x * T + 16, y * T + 16, o.color, 8, 160, 0.6, 3, 200, glow=True)
        self.collect(o.key, len(hits), tx * T + 16, ty * T - 24)
        self.floaters.add(tx * T + 16, ty * T - 44, f"HARMONIC CASCADE x{len(hits)}", o.accent, 1.8, 16)
        self.app.audio.play("lore", 0.4)

    def update_ore_events(self, dt):
        tr = self.terrain
        for pos in list(self.fuses):
            self.fuses[pos] -= dt
            if self.fuses[pos] <= 0:
                del self.fuses[pos]
                t = tr.get(*pos)
                if is_ore(t) and ore_of(t).mechanic == "volatile":
                    tr.set(pos[0], pos[1], AIR)
                    self.explode_at(pos[0] * T + 16, pos[1] * T + 16, 1.7, 30)
        for ev in list(self.regrow):
            ev[0] -= dt
            if ev[0] > 0:
                continue
            self.regrow.remove(ev)
            _, x, y, tile = ev
            rr = self.rig.rect().inflate(6, 6)
            spots = [(x + dx, y + dy) for dx in range(-2, 3) for dy in range(-2, 3)
                     if tr.get(x + dx, y + dy) in SOFT and y + dy > tr.surface[max(0, min(tr.w - 1, x + dx))]
                     and not rr.colliderect(pygame.Rect((x + dx) * T, (y + dy) * T, T, T))]
            if spots:
                nx, ny = self.rng.choice(spots)
                tr.set(nx, ny, tile)
                self.particles.burst(nx * T + 16, ny * T + 16, ore_of(tile).color, 10, 80, 0.8, 3, -20, glow=True)
        cx, cy = self.rig.tile()
        for y in range(cy - 2, cy + 3):          # the headlamp sees through mimics up close
            for x in range(cx - 2, cx + 3):
                t = tr.get(x, y)
                if is_ore(t) and ore_of(t).mechanic == "mimic":
                    i = y * tr.w + x
                    if i not in self.mimic_seen:
                        self.mimic_seen.add(i)
                        tr.dirty.add(i)
                        self.floaters.add(x * T + 16, y * T - 4, "NOT ROCK...", (200, 180, 255), 1.2, 12)

    # ==================================================================================
    # hazards
    # ==================================================================================
    def update_hazards(self, dt):
        hz = self.planet.hazards
        storms = [k for k in STORM_KINDS if k in hz]
        if storms:
            if self.storm_active > 0:
                self.storm_active -= dt
                if self.storm_active <= 0:
                    self.time_scale = 1.0
                    self.state.notify("Storm subsiding.", C.GREY)
            else:
                self.storm_t -= dt
                if self.storm_t <= 0:
                    self.storm_t = self.rng.uniform(40, 75)
                    kind = self.rng.choice(storms)
                    self.storm_kind = kind
                    length, msg, color = STORM_INFO[kind]
                    self.storm_active = length
                    if kind == "time_storm":
                        if self.st.has("gear:anchor"):
                            self.time_scale = 1.0
                            msg += " - anchor hydraulics holding you in phase"
                        else:
                            self.time_scale = self.rng.choice((0.55, 1.6))
                            msg += f" - local time x{self.time_scale}"
                    elif kind == "ion_storm" and self.st.has("gear:ion_shield"):
                        msg = "ION STORM - Ion Shielding holding"
                    elif kind == "acid_rain" and self.st.has("gear:acid_canopy"):
                        msg = "ACID RAIN - Acid Canopy holding"
                    self.state.notify(msg, color, "alert")
        if self.storm_active > 0 and self.storm_kind == "acid_rain" and not self.st.has("gear:acid_canopy") \
                and self.rig.y / T - SKY_ROWS < 10 and not self.rig.dead:
            self.damage(4.0 * dt, env=True, quiet=True)
        if self.ion_storm() and not self.rig.dead:
            self.rig.energy = max(0.0, self.rig.energy - 3.0 * dt)
        if "meteors" in hz:
            depth = self.rig.y / T - SKY_ROWS
            if depth < 10:
                self.meteor_t -= dt
                if self.meteor_t <= 0:
                    self.meteor_t = self.rng.uniform(2.0, 4.5)
                    x = self.rig.x + self.rng.uniform(-420, 420)
                    self.meteors.append([x, self.cam_y - 40, self.rng.uniform(-140, 140), 560.0])

    def update_meteors(self, dt):
        tr = self.terrain
        alive = []
        for m in self.meteors:
            m[0] += m[2] * dt
            m[1] += m[3] * dt
            if self.rng.random() < 0.8:
                self.particles.spark(m[0], m[1], (255, 200, 120), -m[2] * 0.1, -60, 0.4, 2)
            tx, ty = int(m[0] // T), int(m[1] // T)
            hit_rig = self.rig.rect().collidepoint(m[0], m[1]) and not self.rig.dead
            if tr.solid(tx, ty) or hit_rig or m[1] > tr.h * T:
                self.explode_at(m[0], m[1], 1.4, 16, env=True, destroy_ore=False)
                if self.st.has("u:meteor_harvest") and math.hypot(m[0] - self.rig.x, m[1] - self.rig.y) < 4 * T:
                    self.collect(self.rng.choice(("iron", "silicon", "titanium")), 1, m[0], m[1])
                continue
            alive.append(m)
        self.meteors = alive

    def flow_lava(self):
        tr = self.terrain
        if not tr.lava_cells:
            return
        cx, cy = self.rig.tile()
        cells = sorted((c for c in tr.lava_cells if abs(c[0] - cx) < 28 and abs(c[1] - cy) < 20),
                       key=lambda c: -c[1])
        moved = 0
        for x, y in cells:
            if tr.get(x, y) != LAVA:
                continue
            if tr.get(x, y + 1) == AIR:
                tr.set(x, y, AIR)
                tr.set(x, y + 1, LAVA)
                moved += 1
            elif self.rng.random() < 0.35:
                d = self.rng.choice((-1, 1))
                if tr.get(x + d, y) == AIR and tr.get(x + d, y + 1) != AIR:
                    tr.set(x, y, AIR)
                    tr.set(x + d, y, LAVA)
                    moved += 1
            if moved > 40:
                break

    def creep_mercurite(self):
        tr = self.terrain
        rig = self.rig
        if rig.dead:
            return
        cx, cy = rig.tile()
        moves = 0
        for y in range(max(0, cy - 7), min(tr.h, cy + 8)):
            for x in range(max(0, cx - 7), min(tr.w, cx + 8)):
                t = tr.tiles[y * tr.w + x]
                if not (is_ore(t) and ore_of(t).mechanic == "sentient"):
                    continue
                if rig.drill_target == (x, y) or abs(x - cx) + abs(y - cy) <= 1:
                    continue
                dx = (cx > x) - (cx < x)
                dy = (cy > y) - (cy < y)
                for nx, ny in ((x + dx, y), (x, y + dy)):
                    if (nx, ny) != (x, y) and tr.get(nx, ny) in SOFT and ny > tr.surface[nx]:
                        tr.set(x, y, tr.get(nx, ny))
                        tr.set(nx, ny, t)
                        moves += 1
                        break
                if moves >= 4:
                    return

    # ==================================================================================
    # drawing
    # ==================================================================================
    def draw(self, surf):
        sx = self.rng.uniform(-self.shake, self.shake) if self.app.settings.get("screen_shake", True) else 0
        sy = self.rng.uniform(-self.shake, self.shake) if self.app.settings.get("screen_shake", True) else 0
        cam_x, cam_y = self.cam_x + sx, self.cam_y + sy
        self.draw_world(surf, cam_x, cam_y)
        self.draw_lighting(surf, cam_x, cam_y)
        self.draw_overlays(surf)
        self.draw_hud(surf)
        if self.build_mode and not self.paused and not self.show_help:
            self.draw_build(surf)
        if self.show_contracts:
            self.draw_contracts(surf)
        if self.show_help:
            self.draw_help(surf)
        if self.paused:
            self.draw_pause(surf)

    def draw_world(self, surf, cam_x, cam_y):
        tr = self.terrain
        art = self.art
        surf.fill((0, 0, 0))
        sky_h = self.sky.get_height()
        if cam_y < sky_h:
            surf.blit(self.sky, (0, -int(cam_y)))
            # distant body (parallax)
            bx = C.SCREEN_W * 0.78 - cam_x * 0.05
            by = 110 - cam_y * 0.4
            if by > -120:
                col = self.planet.backdrop
                pygame.draw.circle(surf, scale_color(col, 0.35), (int(bx), int(by)), 62)
                pygame.draw.circle(surf, col, (int(bx) - 6, int(by) - 6), 56)
                pygame.draw.circle(surf, scale_color(col, 1.2), (int(bx) - 22, int(by) - 22), 16)
        x0 = max(0, int(cam_x // T))
        y0 = max(0, int(cam_y // T))
        x1 = min(tr.w, int((cam_x + C.SCREEN_W) // T) + 1)
        y1 = min(tr.h, int((cam_y + C.SCREEN_H) // T) + 1)
        tiles = tr.tiles
        W = tr.w
        blit = surf.blit
        surface = tr.surface
        ores = art.ores
        variants = art.variants
        edges = art.edges
        t_now = self.t
        lava_frame = art.lava[int(t_now * 6) % len(art.lava)]
        glow_list = []
        phase_anchor = self.st.has("gear:phase_anchor")
        target = self.rig.drill_target
        for ty in range(y0, y1):
            py = ty * T - cam_y
            row = ty * W
            df = (ty - SKY_ROWS) / max(1, tr.h - SKY_ROWS)
            back = art.back_soil if ty < SKY_ROWS + 7 else (art.back_rock if df < 0.5 else art.back_deep)
            for tx in range(x0, x1):
                t = tiles[row + tx]
                px = tx * T - cam_x
                v = (tx * 7 + ty * 13) & 3
                if t == AIR:
                    if ty > surface[tx]:
                        blit(back[v], (px, py))
                    continue
                if t == LAVA:
                    if ty > surface[tx]:
                        blit(back[v], (px, py))
                    blit(lava_frame, (px, py))
                    glow_list.append((px + 16, py + 16, (255, 120, 40), 40))
                    continue
                if t >= ORE0:
                    oi = t - ORE0
                    o = ORES[oi]
                    if o.mechanic == "temporal" and not (phase_anchor and target == (tx, ty)) \
                            and not chrono_present(t_now, tx, ty):
                        blit(art.ore_ghost[oi], (px, py))
                        if (int(t_now * 20) + tx) % 3 == 0:
                            pygame.draw.rect(surf, (230, 210, 140), (px + 2, py + 2, T - 4, T - 4), 1)
                    elif o.mechanic == "sentient":
                        blit(ores[oi][v & 1], (px, py + math.sin(t_now * 5 + tx) * 1.5))
                    elif o.mechanic == "mimic" and (row + tx) not in self.mimic_seen:
                        disguise = variants[DEEP] if df >= 0.5 else variants[ROCK]
                        blit(disguise[v % len(disguise)], (px, py))   # indistinguishable from rock
                    else:
                        blit(ores[oi][v & 1], (px, py))
                    if o.glow and not (o.mechanic == "mimic" and (row + tx) not in self.mimic_seen):
                        glow_list.append((px + 16, py + 16, o.accent, 30))
                    fuse = self.fuses.get((tx, ty))
                    if fuse is not None and int(t_now * (12 if fuse < 1 else 5)) % 2 == 0:
                        pygame.draw.rect(surf, C.RED, (px + 1, py + 1, T - 2, T - 2), 2)
                        glow_list.append((px + 16, py + 16, (255, 80, 40), 26))
                else:
                    vs = variants.get(t)
                    blit(vs[v % len(vs)], (px, py))
                    if t == RELAY:
                        calibrated = (tx, ty) in tr.calibrated
                        on = calibrated or int(t_now * 2.5) % 2 == 0
                        col = (90, 255, 140) if calibrated else (90, 230, 255)
                        if on:
                            pygame.draw.circle(surf, col, (int(px + 16), int(py + 6)), 3)
                        glow_list.append((px + 16, py + 8, col, 60))
                    elif t == RUIN and (tx + ty + int(t_now * 1.5)) % 7 == 0:
                        glow_list.append((px + 16, py + 16, (60, 255, 220), 20))
                # edge shading
                mask = 0
                if ty > 0 and tiles[row - W + tx] in (AIR, LAVA):
                    mask |= 1
                if tx < W - 1 and tiles[row + tx + 1] in (AIR, LAVA):
                    mask |= 2
                if ty < tr.h - 1 and tiles[row + W + tx] in (AIR, LAVA):
                    mask |= 4
                if tx > 0 and tiles[row + tx - 1] in (AIR, LAVA):
                    mask |= 8
                if mask:
                    blit(edges[mask], (px, py))
        self._glow_list = glow_list
        # drill crack overlay
        rig = self.rig
        if rig.drill_target and rig.drill_progress > 0:
            tx, ty = rig.drill_target
            px, py = tx * T - cam_x, ty * T - cam_y
            k = rig.drill_progress
            for i in range(int(k * 6)):
                a = i * 1.1
                pygame.draw.line(surf, (20, 16, 14), (px + 16, py + 16),
                                 (px + 16 + math.cos(a) * 14 * k, py + 16 + math.sin(a) * 14 * k), 2)
        # glows (additive)
        for gx, gy, col, r in glow_list:
            pulse = 0.75 + 0.25 * math.sin(t_now * 3 + gx * 0.05)
            g = art.glow(col, int(r * pulse) // 2 * 2 + 2)
            surf.blit(g, (gx - g.get_width() // 2, gy - g.get_height() // 2), special_flags=pygame.BLEND_ADD)
        self.draw_structures(surf, cam_x, cam_y)
        self.draw_base(surf, cam_x, cam_y)
        # scan markers
        if self.scan_t > 0:
            k = min(1.0, self.scan_t / 1.5)
            for x, y in self.scan_marks:
                t = tr.get(x, y)
                col = ore_of(t).accent if is_ore(t) else (120, 255, 200)
                pygame.draw.rect(surf, scale_color(col, k), (x * T - cam_x + 1, y * T - cam_y + 1, T - 2, T - 2), 2)
            if self.scan_ring < 900:
                pygame.draw.circle(surf, (90, 255, 200), (int(rig.x - cam_x), int(rig.y - cam_y)),
                                   int(self.scan_ring), 2)
        if not rig.dead:
            rig.draw(surf, cam_x, cam_y, self.t)
            if rig.drill_target and rig.drill_progress > 0:
                bx, by = rig.x - cam_x - 14, rig.top - cam_y - 9
                pygame.draw.rect(surf, (20, 20, 20), (bx, by, 28, 4))
                pygame.draw.rect(surf, C.CRT, (bx, by, int(28 * min(1, rig.drill_progress)), 4))
        self.swarm.draw(surf, cam_x, cam_y, self.t, self.app.get_glow)
        for m in self.meteors:
            pygame.draw.circle(surf, (255, 220, 160), (int(m[0] - cam_x), int(m[1] - cam_y)), 4)
        self.beams.draw(surf, cam_x, cam_y)
        self.particles.draw(surf, cam_x, cam_y)
        self.floaters.draw(surf, self.app.ui, cam_x, cam_y)

    def draw_base(self, surf, cam_x, cam_y):
        tr = self.terrain
        gx = (tr.pad_x + PAD_HALF) * T - cam_x - 8
        gy = SKY_ROWS * T - cam_y
        if gy < -200 or gy > C.SCREEN_H + 200:
            return
        # control tower
        pygame.draw.rect(surf, (54, 60, 70), (gx - 30, gy - 92, 44, 92))
        pygame.draw.rect(surf, (80, 88, 100), (gx - 30, gy - 92, 44, 92), 2)
        pygame.draw.rect(surf, (30, 34, 40), (gx - 36, gy - 104, 56, 16))
        for i in range(3):
            pygame.draw.rect(surf, (120, 220, 255) if (int(self.t) + i) % 4 else (60, 110, 130),
                             (gx - 32 + i * 18, gy - 100, 12, 8))
        pygame.draw.line(surf, (150, 150, 160), (gx - 8, gy - 104), (gx - 8, gy - 140), 2)
        if int(self.t * 2) % 2 == 0:
            pygame.draw.circle(surf, (255, 60, 50), (int(gx - 8), int(gy - 142)), 3)
        self.app.ui.text(surf, "C-79", (gx - 8, gy - 60), 14, (240, 190, 60), anchor="center", bold=True)
        self.app.ui.text(surf, "DEPOT", (gx - 8, gy - 44), 11, (150, 160, 170), anchor="center")
        # pad lights
        for side in (-PAD_HALF, PAD_HALF):
            lx = (tr.pad_x + side) * T + 16 - cam_x
            on = int(self.t * 3 + side) % 2 == 0
            pygame.draw.circle(surf, (255, 220, 80) if on else (90, 70, 30), (int(lx), int(gy - 2)), 3)

    def _light_mask(self, radius, strength=255):
        key = (radius, strength)
        m = self._light_cache.get(key)
        if m is None:
            m = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            for r in range(radius, 0, -3):
                k = 1 - (r / radius) ** 2
                a = int(strength * k)
                pygame.draw.circle(m, (0, 0, 0, a), (radius, radius), r)
            self._light_cache[key] = m
        return m

    def draw_lighting(self, surf, cam_x, cam_y):
        rig = self.rig
        depth = rig.y / T - SKY_ROWS
        alpha = int(max(0, min(238, (depth - 4) * 10)))
        if "darkness" in self.planet.hazards:
            alpha = max(alpha, 185)
        dust = self.storm_active > 0 and self.storm_kind == "dust_storm"
        if dust:
            alpha = max(alpha, 140)
        if alpha <= 0:
            return
        dark = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
        dark.fill((0, 0, 0, alpha))
        radius = int(150 * (1 + self.st["light_radius"]) * (0.6 if dust else 1.0))
        mask = self._light_mask(radius)
        dark.blit(mask, (rig.x - cam_x - radius, rig.y - cam_y - radius), special_flags=pygame.BLEND_RGBA_SUB)
        small = self._light_mask(44, 190)
        for gx, gy, col, r in getattr(self, "_glow_list", [])[:160]:
            dark.blit(small, (gx - 44, gy - 44), special_flags=pygame.BLEND_RGBA_SUB)
        surf.blit(dark, (0, 0))

    def draw_overlays(self, surf):
        if self.storm_active > 0 and self.storm_kind in ("acid_rain", "ion_storm"):
            acid = self.storm_kind == "acid_rain"
            ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
            ov.fill((90, 160, 40, 40) if acid else (40, 90, 160, 36))
            surf.blit(ov, (0, 0))
            for i in range(50 if acid else 14):
                if acid:
                    x = (i * 157 + int(self.t * 40)) % C.SCREEN_W
                    y = (i * 89 + int(self.t * 700)) % C.SCREEN_H
                    pygame.draw.line(surf, (170, 255, 110), (x, y), (x - 4, y + 16), 1)
                else:
                    x = (i * 211 + int(self.t * 300)) % C.SCREEN_W
                    y = (i * 131) % C.SCREEN_H
                    if int(self.t * 9 + i) % 3 == 0:
                        pygame.draw.lines(surf, (170, 220, 255), False,
                                          [(x, y), (x + 8, y + 12), (x - 4, y + 22), (x + 6, y + 36)], 1)
        if self.storm_active > 0:
            if self.storm_kind == "dust_storm":
                ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
                ov.fill((150, 90, 50, 70))
                surf.blit(ov, (0, 0))
                for i in range(40):
                    y = (i * 97 + int(self.t * 60)) % C.SCREEN_H
                    x = (i * 211 - int(self.t * 900)) % (C.SCREEN_W + 200) - 100
                    pygame.draw.line(surf, (200, 150, 100), (x, y), (x + 60, y + 4), 1)
            elif self.storm_kind == "time_storm":
                ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
                k = 0.5 + 0.5 * math.sin(self.t * 3)
                col = (180, 90, 255) if self.time_scale < 1 else (255, 210, 90)
                ov.fill((*col, int(30 + 20 * k)))
                surf.blit(ov, (0, 0))
                for i in range(6):
                    y = int((i * 140 + self.t * 220) % C.SCREEN_H)
                    pygame.draw.line(surf, col, (0, y), (C.SCREEN_W, y + 30), 1)
        if self.hurt_flash > 0:
            ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
            ov.fill((255, 40, 30, int(120 * self.hurt_flash)))
            surf.blit(ov, (0, 0))
        if self.rig.dead:
            ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, int(200 * (1 - self.dead_t / 2.6))))
            surf.blit(ov, (0, 0))
            self.app.ui.text(surf, "RIG LOST", (C.SCREEN_W / 2, C.SCREEN_H / 2 - 20), 40, C.RED, anchor="center",
                             bold=True)
            self.app.ui.text(surf, "salvage tug inbound...", (C.SCREEN_W / 2, C.SCREEN_H / 2 + 20), 16, C.GREY,
                             anchor="center")

    # -- HUD ------------------------------------------------------------------------------
    def _hud_panel(self, surf, rect, alpha=170):
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        s.fill((4, 10, 12, alpha))
        surf.blit(s, rect)
        pygame.draw.rect(surf, C.CRT_DIM, rect, 1)

    def draw_hud(self, surf):
        ui = self.app.ui
        st = self.st
        rig = self.rig
        # vitals
        panel = pygame.Rect(12, 12, 318, 150)
        self._hud_panel(surf, panel)
        rows = [
            ("HULL", rig.hull / st.max_hull, (90, 220, 110) if rig.hull / st.max_hull > 0.35 else C.RED,
             f"{int(rig.hull)}/{int(st.max_hull)}", None),
            ("ENERGY", rig.energy / st.max_energy, (240, 210, 70) if rig.energy / st.max_energy > 0.2 else C.RED,
             f"{int(rig.energy)}/{int(st.max_energy)}", None),
            ("HEAT", (rig.heat + 60) / (st.max_heat + 60),
             lerp_color((90, 170, 255), (255, 70, 40), max(0.0, rig.heat / st.max_heat)),
             f"{int(rig.heat)}C/{int(st.max_heat)}", (0.8 * st.max_heat + 60) / (st.max_heat + 60)),
            ("CARGO", rig.cargo_units / max(1, st.cargo_slots), C.CYAN, f"{rig.cargo_units}/{st.cargo_slots}", None),
            ("WEIGHT", max(0.0, self.cargo_weight()) / max(1.0, st.weight_limit),
             C.RED if self.cargo_weight() > st.weight_limit else (180, 140, 255),
             f"{self.cargo_weight():.0f}/{st.weight_limit:.0f}t", None),
        ]
        for i, (label, frac, col, val, marker) in enumerate(rows):
            y = panel.y + 12 + i * 27
            ui.text(surf, label, (panel.x + 10, y), 13, C.CRT_MID, bold=True)
            ui.bar(surf, (panel.x + 80, y + 2, 140, 11), frac, col, marker=marker)
            ui.text(surf, val, (panel.x + 228, y), 13, C.WHITE)
        # cargo manifest
        if rig.cargo:
            y = panel.bottom + 6
            items = sorted(rig.cargo.items(), key=lambda kv: -ORE_BY_KEY[kv[0]].value)[:7]
            h = 10 + len(items) * 18
            self._hud_panel(surf, pygame.Rect(12, y, 318, h), 140)
            for i, (k, n) in enumerate(items):
                o = ORE_BY_KEY[k]
                pygame.draw.rect(surf, o.color, (22, y + 8 + i * 18, 10, 10))
                pygame.draw.rect(surf, o.accent, (22, y + 8 + i * 18, 10, 10), 1)
                ui.text(surf, f"{n:>3} x {o.name}", (40, y + 5 + i * 18), 13, C.WHITE)
        # top centre: location & depth
        depth_m = max(0, int((rig.bottom / T - SKY_ROWS) * C.METERS_PER_TILE))
        ui.text(surf, f"{self.planet.name.upper()}  //  DEPTH {depth_m} m", (C.SCREEN_W / 2, 14), 18, C.CRT,
                anchor="midtop", bold=True)
        banners = []
        if self.storm_active > 0:
            if self.storm_kind == "dust_storm":
                banners.append(("DUST STORM", C.AMBER))
            else:
                banners.append((f"TIME DILATION x{self.time_scale}", C.VIOLET))
        df = self.terrain.depth_frac(int(rig.y // T))
        if "pressure" in self.planet.hazards and df > 0.5 and not st.has("gear:pressure"):
            banners.append(("CRUSHING PRESSURE", C.RED))
        if "radiation" in self.planet.hazards and not st.has("gear:radiation"):
            banners.append(("RADIATION", C.RED))
        if self.storm_active > 0 and self.storm_kind == "acid_rain" and not st.has("gear:acid_canopy"):
            banners.append(("ACID RAIN", (140, 230, 90)))
        if self.ion_storm():
            banners.append(("ION STORM - SCANNER BLIND", (120, 200, 255)))
        flux = self.gravity_flux()
        if abs(flux - 1.0) > 0.05:
            banners.append((f"GRAVITY FLUX x{flux:.2f}", (150, 200, 255)))
        if self.fuses:
            banners.append(("VOLATILE ORE FUSED - DRILL IT OR CLEAR OUT", C.RED))
        if rig.heat > st.max_heat * 0.8:
            banners.append(("HEAT CRITICAL - [Q] PULSE COOL", C.RED))
        if self.cargo_weight() > st.weight_limit:
            banners.append(("OVERWEIGHT - [J] JETTISON", C.RED))
        if rig.energy <= 0:
            banners.append(("ENERGY DEPLETED - [ESC] EMERGENCY RECALL", C.RED))
        if self.absorb_t > 0:
            banners.append(("HAZARD ABSORPTION ACTIVE", C.GREEN))
        if self.anchored():
            banners.append(("ANCHORED", C.CYAN))
        for i, (text, col) in enumerate(banners[:4]):
            blink = col == C.RED and int(self.t * 3) % 2 == 0
            ui.text(surf, text, (C.SCREEN_W / 2, 40 + i * 20), 15, scale_color(col, 0.6) if blink else col,
                    anchor="midtop", bold=True)
        # top right: wallet + minimap
        ui.text(surf, f"{fmt_num(self.state.credits)} cr", (C.SCREEN_W - 16, 12), 18, C.GOLD, anchor="topright",
                bold=True)
        ui.text(surf, f"INSIGHT {self.state.insight}  (+{int(self.state.insight_progress * 100)}%)",
                (C.SCREEN_W - 16, 34), 13, C.CYAN, anchor="topright")
        self.draw_minimap(surf, pygame.Rect(C.SCREEN_W - 160, 54, 148, 196))
        self.draw_tracker(surf, pygame.Rect(C.SCREEN_W - 300, 258, 288, 150))
        if self.swarm.count:
            c = self.swarm.counts()
            ui.text(surf, f"DRONES  {c['field']} in the field  //  {c['bay']} docked  //  {self.swarm.deposited} "
                          f"units hauled", (14, C.SCREEN_H - 50), 12, (120, 190, 255))
        # bottom: abilities
        y = C.SCREEN_H - 30
        x = 12
        abilities = [
            ("Q", "COOL", rig.cool_cd <= 0, f"{rig.cool_cd:.1f}" if rig.cool_cd > 0 else ""),
            ("E", "ANCHOR", True, "ON" if rig.anchored else ""),
            ("F", "SCAN", st.has("gear:scanner") and self.scan_t <= 0, "" if st.has("gear:scanner") else "N/A"),
            ("J", "JETTISON", bool(rig.cargo), ""),
            ("B", "BUILD", not rig.dead, ""),
            ("TAB", "CONTRACTS", True, ""),
            ("H", "HELP", True, ""),
        ]
        if st.has("ks:shatterpoint"):
            abilities.insert(3, ("*", "SHATTER", self.shatter_cd <= 0, f"{self.shatter_cd:.0f}" if self.shatter_cd else ""))
        for key, label, ready, extra in abilities:
            w = 26 + ui.text_width(label, 12) + (ui.text_width(extra, 12) + 6 if extra else 0) + 10
            r = pygame.Rect(x, y, w, 20)
            self._hud_panel(surf, r, 150)
            ui.text(surf, key, (r.x + 6, r.y + 3), 12, C.GOLD if ready else C.GREY, bold=True)
            ui.text(surf, label, (r.x + 10 + ui.text_width(key, 12, True), r.y + 3), 12, C.CRT if ready else C.GREY)
            if extra:
                ui.text(surf, extra, (r.right - 6, r.y + 3), 12, C.WHITE, anchor="topright")
            x += w + 6
        # bottom centre: context prompts
        prompt = None
        if self.on_pad:
            prompt = ("[ENTER] UPLINK TO EARTH COMMAND TERMINAL", C.GOLD)
        elif self.near_relay():
            prompt = (f"HOLD [C] TO CALIBRATE RELAY  {int(self.calib * 100)}%", C.CYAN)
        if prompt:
            k = 0.7 + 0.3 * math.sin(self.t * 5)
            ui.text(surf, prompt[0], (C.SCREEN_W / 2, C.SCREEN_H - 64), 18, scale_color(prompt[1], k),
                    anchor="center", bold=True)
        if self.service_note_t > 0 and self.service_cost_acc >= 1:
            ui.text(surf, f"PAD SERVICE: repair & recharge -{int(self.service_cost_acc)} cr",
                    (C.SCREEN_W / 2, C.SCREEN_H - 40), 13, C.AMBER, anchor="center")
        elif self.service_note_t <= 0:
            self.service_cost_acc = 0.0

    def draw_minimap(self, surf, rect):
        tr = self.terrain
        self._hud_panel(surf, rect, 200)
        inner = rect.inflate(-4, -4)
        rx, ry = self.rig.x / T * 2, self.rig.y / T * 2
        src_h = inner.h
        sy = int(max(0, min(tr.h * 2 - src_h, ry - src_h / 2)))
        sw = min(inner.w, tr.w * 2)
        surf.blit(self.minimap, (inner.x + (inner.w - sw) // 2, inner.y), pygame.Rect(0, sy, sw, src_h))
        ox = inner.x + (inner.w - sw) // 2
        if int(self.t * 4) % 2 == 0:
            pygame.draw.rect(surf, C.WHITE, (ox + int(rx) - 2, inner.y + int(ry) - sy - 2, 4, 4))
        for cid, (x, y) in tr.relays.items():
            yy = y * 2 - sy
            if 0 <= yy < src_h:
                pygame.draw.circle(surf, C.CYAN, (ox + x * 2, inner.y + yy), 3, 1)
        py = SKY_ROWS * 2 - sy
        if 0 <= py < src_h:
            surf.fill(C.GOLD, (ox + tr.pad_x * 2 - 6, inner.y + py, 14, 2))
        self.app.ui.text(surf, "SECTOR MAP", (rect.x + 4, rect.bottom + 2), 11, C.CRT_DIM)

    def draw_tracker(self, surf, rect):
        ui = self.app.ui
        active = self.state.contracts["active"]
        if not active:
            return
        self._hud_panel(surf, pygame.Rect(rect.x, rect.y, rect.w, 14 + 30 * len(active)), 150)
        for i, c in enumerate(active):
            y = rect.y + 6 + i * 30
            title = sim.contract_title(c)
            here = c.get("planet") in (None, self.pk)
            col = C.CRT if here else C.CRT_DIM
            ui.text(surf, ui.wrap(title, rect.w - 16, 12)[0], (rect.x + 8, y), 12, col)
            if c["kind"] in ("harvest", "salvage"):
                ui.bar(surf, (rect.x + 8, y + 16, rect.w - 16, 5), c["progress"] / c["qty"], C.CRT_MID)
            elif c["kind"] in ("delivery", "refined"):
                ui.text(surf, "ship to Earth vault, deliver at terminal", (rect.x + 8, y + 14), 11, C.GREY)
            elif c["kind"] == "calibrate":
                ui.text(surf, "relay marked on sector map" if c["planet"] == self.pk else
                        f"relay is on {PLANET_BY_KEY[c['planet']].name}", (rect.x + 8, y + 14), 11, C.GREY)

    def draw_contracts(self, surf):
        ui = self.app.ui
        rect = pygame.Rect(240, 120, 800, 420)
        self._hud_panel(surf, rect, 230)
        ui.text(surf, "ACTIVE CONTRACTS  [TAB]", (rect.x + 16, rect.y + 12), 18, C.CRT, bold=True)
        y = rect.y + 46
        if not self.state.contracts["active"]:
            ui.text(surf, "No active contracts. Accept work at the Earth Command terminal.", (rect.x + 16, y), 15,
                    C.GREY)
        for c in self.state.contracts["active"]:
            fac, fcol = sim.FACTIONS.get(c.get("faction"), ("?", C.WHITE))
            ui.text(surf, fac, (rect.x + 16, y), 13, fcol, bold=True)
            ui.text(surf, sim.contract_title(c), (rect.x + 16, y + 18), 15, C.WHITE)
            ui.wrapped(surf, sim.contract_brief(c), (rect.x + 16, y + 38, rect.w - 32, 40), 13, C.GREY)
            if c["kind"] in ("harvest", "salvage"):
                ui.bar(surf, (rect.x + 16, y + 74, 300, 8), c["progress"] / c["qty"], C.CRT_MID)
                ui.text(surf, f"{c['progress']}/{c['qty']}", (rect.x + 326, y + 70), 13, C.WHITE)
            y += 92

    def draw_help(self, surf):
        ui = self.app.ui
        rect = pygame.Rect(190, 70, 900, 580)
        self._hud_panel(surf, rect, 238)
        ui.text(surf, "CONTRACTOR 79 // FIELD MANUAL", (rect.x + 20, rect.y + 16), 22, C.CRT, bold=True)
        lines = [
            ("A / D  or  LEFT / RIGHT", "drive; push into a wall while grounded to drill sideways"),
            ("S  or  DOWN", "drill straight down"),
            ("W / UP / SPACE", "thrusters (costs energy, adds heat)"),
            ("Q", "pulsed laser cooling burst - vent heat before it detonates"),
            ("E", "deploy anchor (resists graviton collapses)"),
            ("F", "sonar scan (needs Deep Scanner from the Workshop)"),
            ("J", "jettison the heaviest cargo stack"),
            ("C (hold)", "calibrate a sub-surface relay"),
            ("B", "build mode: place surface outposts (refinery, mass driver, battery, gate)"),
            ("TAB", "active contracts      H  this manual      ESC  pause / emergency recall"),
            ("ENTER on the pad", "uplink to the Earth Command terminal"),
        ]
        y = rect.y + 60
        for key, desc in lines:
            ui.text(surf, key, (rect.x + 24, y), 15, C.GOLD, bold=True)
            ui.text(surf, desc, (rect.x + 270, y), 15, C.WHITE)
            y += 26
        y += 10
        tips = ("THE LOOP: dig ore -> return to the gold landing pad to unload into the planetary depot -> "
                "uplink and dispatch freighters (LOGISTICS) to haul the depot to Earth -> refine, sell or "
                "DELIVER it against contracts -> spend Insight on the CONSTELLATION. Landing on the pad also "
                "repairs and recharges the rig for credits. Watch the HEAT gauge: Pyro-Silicate and thrusters "
                "heat the rig; exceed the limit and it detonates. Drones assigned to this world ride in your rig "
                "and launch automatically to laser-mine veins exposed by your tunnels. Amber screens in "
                "ruins are archive caches: crack them to recover logs.")
        ui.wrapped(surf, tips, (rect.x + 24, y, rect.w - 48, 140), 14, C.CRT_MID)
        k = 0.6 + 0.4 * math.sin(self.t * 4 + 1)
        ui.text(surf, "press H / ENTER to begin your shift", (rect.centerx, rect.bottom - 26), 15,
                scale_color(C.CRT, k), anchor="center")

    def draw_pause(self, surf):
        ui = self.app.ui
        ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        surf.blit(ov, (0, 0))
        rect = pygame.Rect(C.SCREEN_W / 2 - 220, 130, 440, 450)
        ui.panel(surf, rect, "PAUSED")
        bx, by, bw = rect.x + 40, rect.y + 40, rect.w - 80
        if ui.button(surf, (bx, by, bw, 40), "RESUME"):
            self.paused = False
        st = self.st
        free = st.has("free_recall")
        cost = 0 if free else int(120 * self.planet.tier * max(0.0, 1 - st["recall_discount"]))
        label = "EMERGENCY RECALL" + ("" if free else f"  (-{cost} cr, -30% cargo)")
        if not self.recall_confirm:
            if ui.button(surf, (bx, by + 54, bw, 40), label, color=C.AMBER, size=13, enabled=not self.rig.dead):
                self.recall_confirm = True
        else:
            if ui.button(surf, (bx, by + 54, bw, 40), "CONFIRM RECALL", color=C.RED):
                self.recall_confirm = False
                self.recall()
        if ui.button(surf, (bx, by + 108, bw, 40), "TOGGLE FULLSCREEN  [F11]"):
            self.app.toggle_fullscreen()
        vol = self.app.settings["master_volume"]
        ui.text(surf, f"VOLUME {int(vol * 100)}%", (bx, by + 172), 15, C.CRT)
        if ui.button(surf, (bx + 200, by + 164, 60, 34), "-"):
            self.app.set_volume(vol - 0.1)
        if ui.button(surf, (bx + 270, by + 164, 60, 34), "+"):
            self.app.set_volume(vol + 0.1)
        mv = self.app.settings.get("music_volume", 0.5)
        ui.text(surf, f"MUSIC {int(mv * 100)}%", (bx, by + 220), 15, C.CRT)
        if ui.button(surf, (bx + 200, by + 212, 60, 34), "-"):
            self.app.set_volume(mv - 0.1, "music_volume")
        if ui.button(surf, (bx + 270, by + 212, 60, 34), "+"):
            self.app.set_volume(mv + 0.1, "music_volume")
        if ui.button(surf, (bx, by + 268, bw, 40), "SAVE & QUIT TO TITLE", color=C.RED):
            from .title import TitleScene
            self.app.audio.stop_loops()
            self.unload_on_exit()
            self.app.save_game()
            self.app.switch(TitleScene(self.app))
        ui.text(surf, "Cargo still in the rig is unloaded if you quit from the pad.", (rect.centerx, rect.bottom - 30),
                12, C.GREY, anchor="center")

    def unload_on_exit(self):
        if self.on_pad:
            self.unload()

    def exit(self):
        self.app.audio.stop_loops()
        if self.state.field_planet == self.pk:
            self.state.field_planet = None
