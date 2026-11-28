"""The Contractor-79 mining rig: tile collision physics and procedural sprite."""

import math

import pygame

from ..config import TILE
from ..data.ores import ORE_BY_KEY

T = TILE


class Rig:
    W = 24
    H = 22

    def __init__(self, x, y, stats, ambient):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.hull = stats.max_hull
        self.energy = stats.max_energy
        self.heat = ambient
        self.cargo = {}
        self.facing = 1
        self.on_ground = False
        self.anchored = False
        self.thrusting = False
        self.drilling = False
        self.drill_target = None
        self.drill_dir = (0, 1)
        self.drill_progress = 0.0
        self.cool_cd = 0.0
        self.ricochet_t = 0.0
        self.anim = 0.0
        self.dead = False
        self.impact = 0.0
        self.touch_left = False
        self.touch_right = False

    # -- cargo ---------------------------------------------------------------------
    @property
    def cargo_units(self):
        return int(sum(self.cargo.values()))

    @property
    def cargo_weight(self):
        return sum(ORE_BY_KEY[k].weight * n for k, n in self.cargo.items())

    # -- geometry ------------------------------------------------------------------
    @property
    def left(self):
        return self.x - self.W / 2

    @property
    def right(self):
        return self.x + self.W / 2

    @property
    def top(self):
        return self.y - self.H / 2

    @property
    def bottom(self):
        return self.y + self.H / 2

    def rect(self):
        return pygame.Rect(int(self.left), int(self.top), self.W, self.H)

    def tile(self):
        return int(self.x // T), int(self.y // T)

    # -- physics -------------------------------------------------------------------
    def move(self, terrain, dt):
        """Integrate velocity with swept tile collision. Returns landing impact speed."""
        impact = 0.0
        steps = max(1, int(math.ceil(max(abs(self.vx), abs(self.vy)) * dt / 6.0)))
        sdt = dt / steps
        for _ in range(steps):
            if self.vx:
                self._collide_x(terrain, self.vx * sdt)
            if self.vy:
                hit = self._collide_y(terrain, self.vy * sdt)
                if hit:
                    impact = max(impact, hit)
        self._probe(terrain)
        return impact

    def _rows(self):
        return int(self.top // T), int((self.bottom - 0.01) // T)

    def _cols(self):
        return int(self.left // T), int((self.right - 0.01) // T)

    def _collide_x(self, terrain, dx):
        self.x += dx
        ty0, ty1 = self._rows()
        if dx > 0:
            tx = int((self.right - 0.01) // T)
            for ty in range(ty0, ty1 + 1):
                if terrain.solid(tx, ty):
                    self.x = tx * T - self.W / 2
                    self.vx = 0.0
                    return True
        else:
            tx = int(self.left // T)
            for ty in range(ty0, ty1 + 1):
                if terrain.solid(tx, ty):
                    self.x = (tx + 1) * T + self.W / 2
                    self.vx = 0.0
                    return True
        return False

    def _collide_y(self, terrain, dy):
        self.y += dy
        tx0, tx1 = self._cols()
        if dy > 0:
            ty = int((self.bottom - 0.01) // T)
            for tx in range(tx0, tx1 + 1):
                if terrain.solid(tx, ty):
                    self.y = ty * T - self.H / 2
                    v = self.vy
                    self.vy = 0.0
                    return max(0.01, v)
        else:
            ty = int(self.top // T)
            for tx in range(tx0, tx1 + 1):
                if terrain.solid(tx, ty):
                    self.y = (ty + 1) * T + self.H / 2
                    self.vy = 0.0
                    return 0.0
        return 0.0

    def _probe(self, terrain):
        tx0, tx1 = self._cols()
        below = int((self.bottom + 1) // T)
        self.on_ground = any(terrain.solid(tx, below) for tx in range(tx0, tx1 + 1))
        row = int(self.y // T)
        self.touch_right = terrain.solid(int((self.right + 1) // T), row)
        self.touch_left = terrain.solid(int((self.left - 1) // T), row)

    def nudge_x(self, terrain, target, speed, dt):
        d = target - self.x
        if abs(d) < 0.5:
            return
        step = max(-speed * dt, min(speed * dt, d))
        self._collide_x(terrain, step)

    # -- drawing -------------------------------------------------------------------
    def draw(self, surf, cam_x, cam_y, t):
        x = int(self.x - cam_x)
        y = int(self.y - cam_y)
        f = self.facing
        body_col = (232, 150, 40)
        dark = (60, 46, 30)
        # thruster flames
        if self.thrusting:
            for nx in (-8, 8):
                flick = 6 + int(5 * abs(math.sin(t * 40 + nx)))
                pygame.draw.polygon(surf, (255, 120, 40), [(x + nx - 4, y + 9), (x + nx + 4, y + 9),
                                                           (x + nx, y + 9 + flick + 6)])
                pygame.draw.polygon(surf, (255, 240, 160), [(x + nx - 2, y + 9), (x + nx + 2, y + 9),
                                                            (x + nx, y + 9 + flick)])
        # anchor legs
        if self.anchored:
            pygame.draw.line(surf, (150, 150, 160), (x - 8, y + 6), (x - 15, y + 12), 3)
            pygame.draw.line(surf, (150, 150, 160), (x + 8, y + 6), (x + 15, y + 12), 3)
        # treads
        pygame.draw.rect(surf, (40, 40, 46), (x - 12, y + 4, 24, 7), border_radius=3)
        off = int(t * 30 * (1 if abs(self.vx) > 5 else 0)) % 4
        for i in range(-11 + off, 12, 4):
            pygame.draw.line(surf, (90, 90, 100), (x + i, y + 5), (x + i, y + 9))
        # body
        pygame.draw.rect(surf, dark, (x - 11, y - 10, 22, 16), border_radius=3)
        pygame.draw.rect(surf, body_col, (x - 10, y - 9, 20, 13), border_radius=3)
        pygame.draw.rect(surf, (250, 200, 90), (x - 10, y - 9, 20, 3), border_radius=2)
        # hazard stripe
        for i in range(-8, 8, 5):
            pygame.draw.line(surf, (40, 30, 20), (x + i, y + 2), (x + i + 3, y - 1), 2)
        # cabin
        cx = x + 3 * f
        pygame.draw.rect(surf, (30, 40, 50), (cx - 4, y - 7, 9, 6), border_radius=2)
        pygame.draw.rect(surf, (120, 220, 255), (cx - 3, y - 6, 7, 4), border_radius=1)
        # exhaust stack & beacon
        pygame.draw.rect(surf, (80, 80, 90), (x - 7 * f - 2, y - 14, 4, 5))
        if int(t * 3) % 2 == 0:
            pygame.draw.circle(surf, (255, 200, 60), (x - 7 * f, y - 15), 2)
        # drill
        dx, dy = self.drill_dir if self.drilling else (f, 0)
        spin = t * 30 if self.drilling else 0
        if dy > 0:
            base_l, base_r, tip = (x - 6, y + 10), (x + 6, y + 10), (x, y + 20)
        else:
            sx = x + 11 * dx
            base_l, base_r, tip = (sx, y - 6), (sx, y + 4), (sx + 10 * dx, y - 1)
        pygame.draw.polygon(surf, (150, 156, 170), [base_l, base_r, tip])
        pygame.draw.polygon(surf, (70, 74, 84), [base_l, base_r, tip], 1)
        if self.drilling:
            for k in range(3):
                ph = (spin + k * 2.1) % 6.28
                fr = 0.25 + 0.6 * (0.5 + 0.5 * math.sin(ph))
                ax = base_l[0] + (tip[0] - base_l[0]) * fr
                ay = base_l[1] + (tip[1] - base_l[1]) * fr
                bx = base_r[0] + (tip[0] - base_r[0]) * fr
                by = base_r[1] + (tip[1] - base_r[1]) * fr
                pygame.draw.line(surf, (230, 230, 240), (ax, ay), (bx, by), 1)
        # tiny "79"
        surf.fill((40, 30, 20), (x - 2 - 5 * f, y - 2, 1, 1))
