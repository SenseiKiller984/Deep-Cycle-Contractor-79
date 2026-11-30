"""Procedurally painted tile surfaces (no image assets needed)."""

import math
import random

import pygame

from ..config import TILE
from ..data.ores import ORES
from ..ui import lerp_color, scale_color
from .terrain import ARCHIVE, BEDROCK, DEEP, FOUNDATION, GAS, LAVA, PAD, RELAY, ROCK, RUIN, SOIL

T = TILE


def _surf():
    s = pygame.Surface((T, T))
    if pygame.display.get_surface() is not None:
        s = s.convert()
    return s


def _alpha_surf(w=T, h=T):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if pygame.display.get_surface() is not None:
        s = s.convert_alpha()
    return s


def _speckle(s, rng, base, n=110, spread=0.22, sizes=(1, 1, 2)):
    s.fill(base)
    for _ in range(n):
        k = 1 + rng.uniform(-spread, spread)
        c = scale_color(base, k)
        sz = rng.choice(sizes)
        s.fill(c, (rng.randrange(T), rng.randrange(T), sz, sz))


def _cracks(s, rng, color, n=2):
    for _ in range(n):
        x, y = rng.uniform(0, T), rng.uniform(0, T)
        ang = rng.uniform(0, 6.28)
        pts = [(x, y)]
        for _ in range(rng.randint(2, 4)):
            ang += rng.uniform(-0.8, 0.8)
            x += math.cos(ang) * rng.uniform(3, 8)
            y += math.sin(ang) * rng.uniform(3, 8)
            pts.append((x, y))
        pygame.draw.lines(s, color, False, pts, 1)


class TileArt:
    def __init__(self, planet, seed=7):
        rng = random.Random(seed + sum(map(ord, planet.key)))
        self.planet = planet
        self.variants = {}
        soil, rock, deep = planet.soil, planet.rock, planet.deep
        self.variants[SOIL] = [self._soil(rng, soil) for _ in range(4)]
        self.variants[ROCK] = [self._rock(rng, rock) for _ in range(4)]
        self.variants[DEEP] = [self._rock(rng, deep, cracks=3) for _ in range(4)]
        self.variants[BEDROCK] = [self._bedrock(rng)]
        self.variants[GAS] = [self._gas(rng, rock)]
        self.variants[RUIN] = [self._ruin(rng, i) for i in range(3)]
        self.variants[PAD] = [self._pad()]
        self.variants[RELAY] = [self._relay(rng, rock)]
        self.variants[ARCHIVE] = [self._archive(rng)]
        self.variants[FOUNDATION] = [self._foundation(rng)]
        self.lava = [self._lava(rng, i) for i in range(4)]
        self.back_soil = [scale_surface(v, 0.34) for v in self.variants[SOIL]]
        self.back_rock = [scale_surface(v, 0.30) for v in self.variants[ROCK]]
        self.back_deep = [scale_surface(v, 0.30) for v in self.variants[DEEP]]
        self.ores = []
        self.ore_ghost = []
        for o in ORES:
            host = rock if o.tier <= 2 else deep
            host = lerp_color(host, o.base, 0.5)
            self.ores.append([self._ore(rng, o, host) for _ in range(2)])
            ghost = self._rock(rng, host)
            ghost.set_alpha(150)
            self.ore_ghost.append(ghost)
        self.edges = [self._edge(mask) for mask in range(16)]
        self.glow_cache = {}

    # -- painters ------------------------------------------------------------------
    def _soil(self, rng, c):
        s = _surf()
        _speckle(s, rng, c, 140, 0.25)
        for _ in range(3):
            pygame.draw.circle(s, scale_color(c, 0.8), (rng.randrange(T), rng.randrange(T)), rng.randint(1, 3))
        return s

    def _rock(self, rng, c, cracks=2):
        s = _surf()
        _speckle(s, rng, c, 90, 0.18, (1, 2, 2))
        _cracks(s, rng, scale_color(c, 0.65), cracks)
        for _ in range(2):
            x, y = rng.randrange(4, T - 4), rng.randrange(4, T - 4)
            pygame.draw.circle(s, scale_color(c, 1.12), (x, y), rng.randint(2, 4))
            pygame.draw.circle(s, scale_color(c, 0.85), (x + 1, y + 1), rng.randint(1, 3))
        return s

    def _bedrock(self, rng):
        s = _surf()
        _speckle(s, rng, (26, 24, 30), 60, 0.3)
        for i in range(-T, T, 6):
            pygame.draw.line(s, (40, 38, 46), (i, T), (i + T, 0), 1)
        return s

    def _gas(self, rng, c):
        s = self._rock(rng, c)
        for _ in range(5):
            x, y = rng.randrange(5, T - 5), rng.randrange(5, T - 5)
            pygame.draw.circle(s, (110, 170, 70), (x, y), rng.randint(2, 4), 1)
        pygame.draw.circle(s, (150, 210, 90), (T // 2, T // 2), 3)
        return s

    def _ruin(self, rng, i):
        s = _surf()
        _speckle(s, rng, (44, 54, 58), 70, 0.15)
        pygame.draw.rect(s, (64, 78, 82), (1, 1, T - 2, T - 2), 1)
        for _ in range(3):
            y = rng.randrange(6, T - 6)
            x0 = rng.randrange(2, 10)
            x1 = rng.randrange(18, T - 2)
            pygame.draw.line(s, (40, 160, 140), (x0, y), (x1, y))
            pygame.draw.line(s, (40, 160, 140), (x1, y), (x1, y + rng.choice((-5, 5))))
        for _ in range(2):
            s.fill((90, 255, 220), (rng.randrange(4, T - 6), rng.randrange(4, T - 6), 2, 2))
        for x in (3, T - 5):
            for y in (3, T - 5):
                s.fill((90, 100, 104), (x, y, 2, 2))
        return s

    def _pad(self):
        s = _surf()
        s.fill((70, 74, 80))
        for x in range(0, T, 4):
            pygame.draw.line(s, (52, 56, 60), (x, 6), (x, T))
        for i in range(0, T, 8):
            pygame.draw.polygon(s, (230, 180, 40), [(i, 0), (i + 4, 0), (i + 8, 5), (i + 4, 5)])
            pygame.draw.polygon(s, (30, 30, 30), [(i + 4, 0), (i + 8, 0), (i + 12, 5), (i + 8, 5)])
        pygame.draw.line(s, (120, 126, 134), (0, 5), (T, 5))
        return s

    def _archive(self, rng):
        s = self._ruin(rng, 0)
        pygame.draw.rect(s, (20, 18, 14), (5, 6, 22, 16))
        pygame.draw.rect(s, (255, 176, 60), (7, 8, 18, 12))
        for i in range(3):
            pygame.draw.line(s, (120, 70, 20), (9, 11 + i * 3), (9 + rng.randint(6, 14), 11 + i * 3))
        pygame.draw.rect(s, (90, 96, 100), (11, 23, 10, 4))
        return s

    def _foundation(self, rng):
        s = _surf()
        _speckle(s, rng, (118, 120, 124), 60, 0.08)
        pygame.draw.rect(s, (86, 88, 92), (0, 0, T, T), 1)
        pygame.draw.line(s, (150, 152, 156), (0, 1), (T, 1))
        for x in (6, T - 7):
            pygame.draw.circle(s, (70, 72, 76), (x, T // 2), 2)
        return s

    def _relay(self, rng, c):
        s = self._rock(rng, scale_color(c, 0.7))
        pygame.draw.rect(s, (90, 100, 110), (13, 8, 6, 22))
        pygame.draw.rect(s, (140, 150, 160), (8, 26, 16, 5))
        pygame.draw.arc(s, (170, 180, 190), (6, 2, 20, 14), 0.2, 2.9, 2)
        return s

    def _lava(self, rng, frame):
        s = _surf()
        base = (200, 70, 20)
        s.fill(base)
        r = random.Random(frame * 13 + 1)
        for _ in range(16):
            x, y = r.randrange(T), r.randrange(T)
            pygame.draw.circle(s, (255, 150 + r.randint(0, 80), 40), (x, y), r.randint(2, 5))
        for _ in range(6):
            x, y = r.randrange(T), r.randrange(T)
            pygame.draw.circle(s, (120, 30, 10), (x, y), r.randint(1, 3))
        return s

    def _ore(self, rng, o, host):
        s = self._rock(rng, host)
        col, acc = o.color, o.accent
        style = o.style
        if style == "nodule":
            for _ in range(rng.randint(3, 5)):
                x, y, r = rng.randrange(6, T - 6), rng.randrange(6, T - 6), rng.randint(3, 5)
                pygame.draw.circle(s, scale_color(col, 0.7), (x + 1, y + 1), r)
                pygame.draw.circle(s, col, (x, y), r)
                pygame.draw.circle(s, acc, (x - 1, y - 1), max(1, r // 2))
        elif style in ("crystal", "shard"):
            for _ in range(rng.randint(3, 5)):
                cx, cy = rng.uniform(7, T - 7), rng.uniform(7, T - 7)
                ang = rng.uniform(0, math.pi)
                ln, wd = rng.uniform(5, 10), rng.uniform(2, 3.5)
                dx, dy = math.cos(ang), math.sin(ang)
                pts = [(cx + dx * ln, cy + dy * ln), (cx - dy * wd, cy + dx * wd),
                       (cx - dx * ln, cy - dy * ln), (cx + dy * wd, cy - dx * wd)]
                pygame.draw.polygon(s, col, pts)
                pygame.draw.line(s, acc, pts[0], pts[2], 1)
                if style == "shard":
                    pygame.draw.line(s, scale_color(acc, 0.8), (cx - 6, cy + 3), (cx + 6, cy + 3), 1)
        elif style == "ice":
            pygame.draw.ellipse(s, scale_color(col, 0.8), (3, 6, T - 6, T - 12))
            pygame.draw.ellipse(s, col, (5, 7, T - 10, T - 16))
            pygame.draw.line(s, acc, (9, 12), (17, 10), 2)
        elif style == "plate":
            for _ in range(rng.randint(3, 4)):
                x, y = rng.randrange(3, T - 12), rng.randrange(3, T - 12)
                w, h = rng.randint(7, 12), rng.randint(6, 10)
                pts = [(x, y + 2), (x + w - 2, y), (x + w, y + h - 2), (x + 2, y + h)]
                pygame.draw.polygon(s, col, pts)
                pygame.draw.lines(s, acc, True, pts, 1)
        elif style == "vein":
            for _ in range(3):
                pts = [(rng.uniform(0, 6), rng.uniform(0, T))]
                x = pts[0][0]
                while x < T:
                    x += rng.uniform(4, 8)
                    pts.append((x, rng.uniform(4, T - 4)))
                pygame.draw.lines(s, col, False, pts, 3)
                pygame.draw.lines(s, acc, False, pts, 1)
        elif style == "blob":
            for _ in range(6):
                pygame.draw.circle(s, col, (rng.randrange(9, T - 9), rng.randrange(9, T - 9)), rng.randint(4, 7))
            pygame.draw.circle(s, acc, (12, 11), 3)
        elif style == "void":
            for r, k in ((13, 0.7), (10, 0.45), (7, 0.25), (4, 0.1)):
                pygame.draw.circle(s, scale_color(col, k + 0.3), (T // 2, T // 2), r)
            pygame.draw.circle(s, acc, (T // 2, T // 2), 13, 1)
        elif style == "prism":
            hues = [col, acc, (255, 220, 140), (140, 200, 255)]
            for i in range(5):
                cx, cy = rng.uniform(6, T - 6), rng.uniform(6, T - 6)
                r = rng.uniform(4, 7)
                a0 = rng.uniform(0, 6.28)
                pts = [(cx + math.cos(a0 + k * 2.094) * r, cy + math.sin(a0 + k * 2.094) * r) for k in range(3)]
                pygame.draw.polygon(s, hues[i % len(hues)], pts)
                pygame.draw.polygon(s, (255, 255, 255), pts, 1)
        elif style == "bloom":
            for _ in range(2):
                cx, cy = rng.uniform(9, T - 9), rng.uniform(9, T - 9)
                for k in range(5):
                    a = k * 1.2566 + rng.uniform(-0.2, 0.2)
                    pygame.draw.ellipse(s, col, (cx + math.cos(a) * 4 - 3, cy + math.sin(a) * 4 - 3, 6, 6))
                pygame.draw.circle(s, acc, (int(cx), int(cy)), 2)
        elif style == "orb":
            for _ in range(rng.randint(2, 3)):
                cx, cy, r = rng.randrange(8, T - 8), rng.randrange(8, T - 8), rng.randint(4, 6)
                pygame.draw.circle(s, scale_color(col, 0.6), (cx + 1, cy + 1), r)
                pygame.draw.circle(s, col, (cx, cy), r)
                pygame.draw.circle(s, acc, (cx - r // 3, cy - r // 3), max(1, r // 3))
        elif style == "core":
            pygame.draw.circle(s, scale_color(col, 0.5), (T // 2, T // 2), 12)
            pygame.draw.circle(s, col, (T // 2, T // 2), 9)
            pygame.draw.circle(s, acc, (T // 2 - 2, T // 2 - 2), 4)
            for a in range(0, 360, 60):
                rad = math.radians(a)
                pygame.draw.line(s, acc, (T // 2 + math.cos(rad) * 10, T // 2 + math.sin(rad) * 10),
                                 (T // 2 + math.cos(rad) * 14, T // 2 + math.sin(rad) * 14), 1)
        return s

    def _edge(self, mask):
        s = _alpha_surf()
        if mask & 1:   # air above: lit lip
            s.fill((255, 255, 255, 50), (0, 0, T, 2))
            s.fill((0, 0, 0, 40), (0, 2, T, 1))
        if mask & 2:   # right
            s.fill((0, 0, 0, 90), (T - 3, 0, 3, T))
        if mask & 4:   # below
            s.fill((0, 0, 0, 120), (0, T - 4, T, 4))
        if mask & 8:   # left
            s.fill((0, 0, 0, 70), (0, 0, 3, T))
        return s

    def glow(self, color, radius):
        key = (color, radius)
        g = self.glow_cache.get(key)
        if g is None:
            # additive blending ignores alpha, so bake the falloff into RGB on black
            g = pygame.Surface((radius * 2, radius * 2))
            g.fill((0, 0, 0))
            for r in range(radius, 0, -2):
                k = 0.30 * (1 - r / radius) ** 1.5
                pygame.draw.circle(g, scale_color(color, k), (radius, radius), r)
            self.glow_cache[key] = g
        return g


def scale_surface(src, k):
    s = src.copy()
    dark = pygame.Surface(s.get_size())
    v = int(255 * k)
    dark.fill((v, v, v))
    s.blit(dark, (0, 0), special_flags=pygame.BLEND_MULT)
    return s
