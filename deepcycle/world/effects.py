"""Particles, floating combat-text and beams."""

import math
import random

import pygame


class Particles:
    MAX = 900

    def __init__(self):
        self.items = []  # [x, y, vx, vy, life, max_life, color, size, gravity, glow]
        self.rng = random.Random()

    def burst(self, x, y, color, n=12, speed=160, life=0.6, size=3, gravity=500, spread=math.pi * 2,
              angle=-math.pi / 2, glow=False):
        rng = self.rng
        for _ in range(n):
            if len(self.items) >= self.MAX:
                self.items.pop(0)
            a = angle + rng.uniform(-spread / 2, spread / 2)
            v = rng.uniform(0.3, 1.0) * speed
            lf = rng.uniform(0.5, 1.0) * life
            c = tuple(max(0, min(255, int(ch * rng.uniform(0.75, 1.15)))) for ch in color)
            self.items.append([x, y, math.cos(a) * v, math.sin(a) * v, lf, lf, c, rng.randint(1, size), gravity,
                               glow])

    def spark(self, x, y, color, vx, vy, life=0.4, size=2, gravity=0):
        if len(self.items) >= self.MAX:
            self.items.pop(0)
        self.items.append([x, y, vx, vy, life, life, color, size, gravity, True])

    def update(self, dt):
        alive = []
        for p in self.items:
            p[4] -= dt
            if p[4] <= 0:
                continue
            p[2] *= 0.985
            p[3] += p[8] * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            alive.append(p)
        self.items = alive

    def draw(self, surf, cam_x, cam_y):
        fill = surf.fill
        for x, y, vx, vy, life, mx, color, size, g, glow in self.items:
            sx, sy = int(x - cam_x), int(y - cam_y)
            k = life / mx
            if glow:
                c = (int(color[0] * k + 20), int(color[1] * k + 10), int(color[2] * k))
                c = (min(255, c[0]), min(255, c[1]), min(255, c[2]))
                fill(c, (sx, sy, size, size), special_flags=pygame.BLEND_ADD)
            else:
                fill(color, (sx, sy, size, size))


class Floaters:
    def __init__(self):
        self.items = []

    def add(self, x, y, text, color, life=1.4, size=15):
        # avoid stacking identical labels on top of each other
        for f in self.items:
            if f["text"] == text and abs(f["x"] - x) < 40 and f["life"] > life - 0.25:
                return
        self.items.append({"x": x, "y": y, "text": text, "color": color, "life": life, "max": life, "size": size})
        if len(self.items) > 30:
            self.items.pop(0)

    def update(self, dt):
        for f in self.items:
            f["life"] -= dt
            f["y"] -= 34 * dt
        self.items = [f for f in self.items if f["life"] > 0]

    def draw(self, surf, ui, cam_x, cam_y):
        for f in self.items:
            k = min(1.0, f["life"] / f["max"] * 2)
            c = tuple(int(ch * k) for ch in f["color"])
            ui.text(surf, f["text"], (f["x"] - cam_x, f["y"] - cam_y), f["size"], c, anchor="center", bold=True)


class Beams:
    def __init__(self):
        self.items = []

    def add(self, x0, y0, x1, y1, color, life=0.35):
        self.items.append([x0, y0, x1, y1, color, life, life])

    def update(self, dt):
        for b in self.items:
            b[5] -= dt
        self.items = [b for b in self.items if b[5] > 0]

    def draw(self, surf, cam_x, cam_y):
        for x0, y0, x1, y1, color, life, mx in self.items:
            k = life / mx
            c = tuple(int(ch * k) for ch in color)
            pygame.draw.line(surf, c, (x0 - cam_x, y0 - cam_y), (x1 - cam_x, y1 - cam_y), 2)
