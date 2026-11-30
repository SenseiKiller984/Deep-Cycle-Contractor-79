"""Physical mining drones for the world you're standing on.

Drones ride in the rig's bay. When an exposed, revealed ore vein is reachable through open
air (tunnels you dug, caves, the sky), a drone launches from the rig, flies there along a
BFS path, laser-mines the vein, keeps mining nearby veins until its hopper is full, flies up
to the surface depot to deposit, then returns to the rig and docks.

The swarm only needs a small "host" object (the mining scene, or a stub in tests) exposing:
terrain, rig, state, pk, particles, floaters, beams, audio and depot_point().
"""

import math
from collections import deque

import pygame

from ..config import TILE
from ..data.ores import ORE_BY_KEY
from .terrain import AIR, SKY_ROWS, is_ore, ore_of

T = TILE
MAX_AGENTS = 10
HOPPER = 3
SEARCH_RADIUS = 16
CHAIN_RADIUS = 7
MAX_BFS = 5000


def _passable(tr, x, y):
    return 0 <= x < tr.w and 0 <= y < tr.h and tr.tiles[y * tr.w + x] == AIR


def bfs(tr, start, goal, max_nodes=MAX_BFS, max_dist=None):
    """Shortest air path from start. ``goal(cell) -> bool``. Returns list of cells or None."""
    if not _passable(tr, *start):
        return None
    prev = {start: None}
    dist = {start: 0}
    q = deque([start])
    while q:
        cur = q.popleft()
        if goal(cur):
            path = []
            while cur is not None:
                path.append(cur)
                cur = prev[cur]
            return path[::-1]
        if len(prev) > max_nodes:
            return None
        if max_dist is not None and dist[cur] >= max_dist:
            continue
        cx, cy = cur
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy - 1), (cx, cy + 1)):
            n = (nx, ny)
            if n not in prev and _passable(tr, nx, ny):
                prev[n] = cur
                dist[n] = dist[cur] + 1
                q.append(n)
    return None


class FieldDrone:
    def __init__(self, idx):
        self.idx = idx
        self.x = 0.0
        self.y = 0.0
        self.state = "bay"
        self.path = []
        self.target = None      # ore tile being mined
        self.stand = None       # air tile the drone hovers in while mining
        self.cargo = {}
        self.progress = 0.0
        self.wait = 0.3 + idx * 0.17
        self.bob = idx * 1.3
        self.facing = 1

    @property
    def tile(self):
        return int(self.x // T), int(self.y // T)

    @property
    def load(self):
        return int(sum(self.cargo.values()))


class DroneSwarm:
    def __init__(self, host, count):
        self.host = host
        self.count = count
        n = min(MAX_AGENTS, count)
        self.agents = [FieldDrone(i) for i in range(n)]
        self.mult = count / n if n else 1.0
        self.reserved = set()
        self.deposited = 0
        for d in self.agents:
            d.x, d.y = host.rig.x, host.rig.y

    # -- helpers -----------------------------------------------------------------------
    def _valid_ore(self, tx, ty):
        h = self.host
        tr = h.terrain
        if not (0 <= tx < tr.w and 0 <= ty < tr.h):
            return False
        t = tr.tiles[ty * tr.w + tx]
        if not is_ore(t) or not tr.revealed[ty * tr.w + tx]:
            return False
        if (tx, ty) in self.reserved or h.rig.drill_target == (tx, ty):
            return False
        o = ore_of(t)
        st = h.state.stats()
        if o.mechanic == "dense":
            return False   # 50 t per unit: far beyond a drone's lift
        if o.mechanic == "sentient" and not st.has("gear:containment"):
            return False
        if o.mechanic == "temporal" and not st.has("gear:phase_anchor"):
            return False
        if o.mechanic == "crown_hard" and not st.has("gear:lattice_bit"):
            return False
        if o.mechanic == "repulsor":
            return False   # it shoves drones out of the tunnel
        return True

    def find_target(self, start, radius):
        """Nearest exposed ore reachable through air from ``start``."""
        tr = self.host.terrain
        found = {}

        def goal(cell):
            cx, cy = cell
            for ox, oy in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if self._valid_ore(ox, oy):
                    found["ore"] = (ox, oy)
                    return True
            return False

        path = bfs(tr, start, goal, max_dist=radius)
        if path is None:
            return None
        return found["ore"], path

    def _path_to_cells(self, path):
        return [(c[0] * T + T / 2, c[1] * T + T / 2) for c in path]

    def _launch(self, d, ore, path):
        d.target = ore
        d.stand = path[-1]
        d.path = self._path_to_cells(path)
        d.state = "out"
        d.progress = 0.0
        self.reserved.add(ore)

    def _release(self, d):
        if d.target is not None:
            self.reserved.discard(d.target)
        d.target = None
        d.stand = None

    def _speed(self):
        st = self.host.state.stats()
        return 150.0 * (1 + st["drone_speed"])

    def _power(self, ore):
        st = self.host.state.stats()
        p = 0.55 * (1 + st["drone_yield"] + st["drone_speed"] + st["drone_power"]) * self.mult
        if st.has("ks:hivemind"):
            p *= 1 + st["drill_speed"]
        if ore.mechanic == "cryo" and not st.has("gear:preheater"):
            p *= 0.3
        return p

    def _go_home(self, d):
        """Deposit run: path up to open sky, then straight to the depot."""
        tr = self.host.terrain
        path = bfs(tr, d.tile, lambda c: c[1] <= SKY_ROWS - 2)
        cells = self._path_to_cells(path) if path else []
        cells.append(self.host.depot_point())
        d.path = cells
        d.state = "deposit"

    def _go_rig(self, d):
        h = self.host
        rt = h.rig.tile()
        path = bfs(h.terrain, d.tile, lambda c: c == rt)
        if path is None:
            # rig not reachable through air (sealed in) - wait at the depot
            d.path = [h.depot_point()]
        else:
            d.path = self._path_to_cells(path)
        d.state = "return"

    def _follow(self, d, dt):
        """Move along the path; returns True when the path is finished."""
        speed = self._speed() * dt
        tr = self.host.terrain
        while d.path and speed > 0:
            tx, ty = d.path[0]
            cx, cy = int(tx // T), int(ty // T)
            if cy < tr.h and tr.get(cx, cy) != AIR and cy >= 0:
                d.path = []
                return None   # blocked: caller re-plans
            dx, dy = tx - d.x, ty - d.y
            dist = math.hypot(dx, dy)
            if dist <= speed:
                d.x, d.y = tx, ty
                speed -= dist
                d.path.pop(0)
            else:
                d.x += dx / dist * speed
                d.y += dy / dist * speed
                if abs(dx) > 1:
                    d.facing = 1 if dx > 0 else -1
                speed = 0
        return not d.path

    # -- update ----------------------------------------------------------------------------
    def update(self, dt):
        h = self.host
        rig = h.rig
        for d in self.agents:
            d.bob += dt * 6
            if d.state == "bay":
                d.x, d.y = rig.x, rig.y
                if rig.dead:
                    continue
                d.wait -= dt
                if d.wait > 0:
                    continue
                d.wait = 0.9 + d.idx * 0.05
                hit = self.find_target(rig.tile(), SEARCH_RADIUS)
                if hit:
                    self._launch(d, *hit)
                    h.audio.play("dock", 0.25)
            elif d.state == "out":
                done = self._follow(d, dt)
                if done is None or not self._valid_target(d):
                    self._release(d)
                    self._next_or_home(d)
                elif done:
                    d.state = "mine"
                    d.progress = 0.0
            elif d.state == "mine":
                if not self._valid_target(d):
                    self._release(d)
                    self._next_or_home(d)
                    continue
                tx, ty = d.target
                ore = ore_of(h.terrain.get(tx, ty))
                d.progress += dt * self._power(ore) / ore.hardness
                if h.rng.random() < 0.35:
                    h.particles.spark(tx * T + 16 + h.rng.uniform(-8, 8), ty * T + 16 + h.rng.uniform(-8, 8),
                                      ore.accent, h.rng.uniform(-60, 60), h.rng.uniform(-80, 10), 0.3, 2, 300)
                if d.progress >= 1.0:
                    self._mine_out(d, tx, ty, ore)
            elif d.state == "deposit":
                done = self._follow(d, dt)
                if done is None:
                    self._go_home(d)
                elif done:
                    self._deposit(d)
                    self._go_rig(d)
            elif d.state == "return":
                done = self._follow(d, dt)
                near = math.hypot(d.x - rig.x, d.y - rig.y) < 14
                if near and not rig.dead:
                    d.state = "bay"
                    d.wait = 0.5
                    h.audio.play("dock", 0.2)
                elif done is None or done:
                    d.wait -= dt
                    if d.wait <= 0:          # rig moved or is sealed in: re-plan, but not every frame
                        d.wait = 0.8
                        if d.load:
                            self._go_home(d)
                        else:
                            self._go_rig(d)

    def _valid_target(self, d):
        if d.target is None:
            return False
        tx, ty = d.target
        self.reserved.discard(d.target)
        ok = self._valid_ore(tx, ty)
        self.reserved.add(d.target)
        return ok

    def hopper(self):
        return HOPPER + int(self.host.state.stats()["drone_hopper"])

    def _next_or_home(self, d):
        if d.load < self.hopper():
            hit = self.find_target(d.tile, CHAIN_RADIUS)
            if hit:
                self._launch(d, *hit)
                return
        if d.load:
            self._go_home(d)
        else:
            self._go_rig(d)

    def _mine_out(self, d, tx, ty, ore):
        h = self.host
        h.terrain.set(tx, ty, AIR)
        self._release(d)
        n = 1
        st = h.state.stats()
        if st.has("ks:hivemind") and h.rng.random() < st["rare_yield"]:
            n += 1
        d.cargo[ore.key] = d.cargo.get(ore.key, 0) + n
        h.particles.burst(tx * T + 16, ty * T + 16, ore.color, 10, 150, 0.6, 3)
        h.audio.play("zap", 0.3)
        h.state.totals["drone_units"] += n
        self._next_or_home(d)

    def _deposit(self, d):
        h = self.host
        if not d.cargo:
            return
        depot = h.state.planets[h.pk]["depot"]
        n = 0
        for k, v in d.cargo.items():
            depot[k] = depot.get(k, 0) + v
            n += v
        d.cargo = {}
        self.deposited += n
        if h.state.stats().has("u:drone_return_insight"):
            h.state.gain_insight(0.05 * n)
        x, y = h.depot_point()
        h.floaters.add(x, y - 24, f"+{n} DRONE HAUL", (120, 190, 255), 1.2, 13)
        h.audio.play("dock", 0.35)

    # -- queries & drawing -------------------------------------------------------------------
    def counts(self):
        out = {"bay": 0, "field": 0}
        for d in self.agents:
            out["bay" if d.state == "bay" else "field"] += 1
        return out

    def draw(self, surf, cam_x, cam_y, t, glow):
        for d in self.agents:
            if d.state == "bay":
                continue
            x = d.x - cam_x
            y = d.y - cam_y + math.sin(d.bob) * 2
            if d.state == "mine" and d.target:
                tx, ty = d.target
                ex, ey = tx * T + 16 - cam_x, ty * T + 16 - cam_y
                flick = 0.6 + 0.4 * math.sin(t * 40 + d.idx)
                col = (255, int(90 + 80 * flick), 60)
                pygame.draw.line(surf, col, (x, y + 2), (ex, ey), 2)
                pygame.draw.line(surf, (255, 240, 200), (x, y + 2), (ex, ey), 1)
                g = glow((255, 120, 60), 12)
                surf.blit(g, (ex - 12, ey - 12), special_flags=pygame.BLEND_ADD)
            pygame.draw.rect(surf, (60, 66, 76), (x - 9, y - 4, 18, 10), border_radius=4)
            pygame.draw.rect(surf, (186, 196, 208), (x - 8, y - 3, 16, 8), border_radius=4)
            pygame.draw.rect(surf, (240, 170, 60), (x - 8, y + 1, 16, 2))
            pygame.draw.line(surf, (120, 126, 136), (x - 6, y - 4), (x - 6, y - 7))
            pygame.draw.line(surf, (120, 126, 136), (x + 6, y - 4), (x + 6, y - 7))
            spin = abs(math.sin(t * 50 + d.idx)) * 8 + 1
            pygame.draw.line(surf, (225, 230, 240), (x - 6 - spin, y - 7), (x - 6 + spin, y - 7), 2)
            pygame.draw.line(surf, (225, 230, 240), (x + 6 - spin, y - 7), (x + 6 + spin, y - 7), 2)
            pygame.draw.circle(surf, (90, 190, 255), (int(x) + 4 * d.facing, int(y) - 1), 2)
            for i in range(d.load):
                surf.fill(ORE_BY_KEY[next(iter(d.cargo))].color if d.cargo else (200, 200, 200),
                          (int(x) - 6 + i * 5, int(y) + 7, 4, 3))
