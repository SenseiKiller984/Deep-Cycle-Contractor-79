"""Tile map storage and procedural sector generation."""

import math
import random

from ..data.ores import ORE_INDEX, ORES

AIR, SOIL, ROCK, DEEP, BEDROCK, LAVA, GAS, RUIN, RELAY, PAD, ARCHIVE, FOUNDATION = range(12)
ORE0 = 16  # ORE0 + ore index

SKY_ROWS = 12
PAD_HALF = 3
ORE_DENSITY = 1.6   # global vein multiplier

NON_SOLID = {AIR, LAVA}
UNDRILLABLE = {BEDROCK, PAD, RELAY, AIR, LAVA, FOUNDATION}
PROTECTED = {BEDROCK, PAD, RELAY, AIR, FOUNDATION, ARCHIVE}   # explosions never remove these
SOFT = {SOIL, ROCK, DEEP}

BASE_HARDNESS = {SOIL: 0.30, ROCK: 0.55, DEEP: 0.95, GAS: 0.4, RUIN: 0.8, ARCHIVE: 1.0}


def is_ore(t):
    return t >= ORE0


def ore_of(t):
    return ORES[t - ORE0]


class Terrain:
    def __init__(self, planet, width, height, seed):
        self.planet = planet
        self.w = width
        self.h = height
        self.seed = seed
        self.tiles = bytearray(width * height)
        self.surface = [SKY_ROWS] * width
        self.pad_x = width // 2
        self.pad_y = SKY_ROWS
        self.relays = {}          # contract id -> (x, y)
        self.calibrated = set()   # (x, y)
        self.revealed = bytearray(width * height)
        self.dirty = set()        # tiles changed since minimap refresh
        self.lava_cells = set()

    # -- access ----------------------------------------------------------------
    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.tiles[y * self.w + x]
        return BEDROCK if y >= 0 else AIR

    def set(self, x, y, t):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            old = self.tiles[i]
            self.tiles[i] = t
            self.dirty.add(i)
            if t == LAVA:
                self.lava_cells.add((x, y))
            elif old == LAVA:
                self.lava_cells.discard((x, y))

    def solid(self, x, y):
        return self.get(x, y) not in NON_SOLID

    def depth_frac(self, y):
        return max(0.0, (y - SKY_ROWS) / max(1, self.h - SKY_ROWS - 2))

    def reveal(self, cx, cy, r):
        r2 = r * r
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            for x in range(max(0, cx - r), min(self.w, cx + r + 1)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                    i = y * self.w + x
                    if not self.revealed[i]:
                        self.revealed[i] = 1
                        self.dirty.add(i)

    def place_relay(self, cid, depth_frac, x_frac):
        y = SKY_ROWS + 6 + int(depth_frac * (self.h - SKY_ROWS - 10))
        x = 3 + int(x_frac * (self.w - 6))
        if abs(x - self.pad_x) <= PAD_HALF + 1:
            x = min(self.w - 4, x + PAD_HALF + 4)
        for yy in range(y - 1, y + 2):
            for xx in range(x - 1, x + 2):
                if self.inside(xx, yy) and self.get(xx, yy) in (AIR, LAVA, GAS):
                    self.set(xx, yy, ROCK)
        self.set(x, y, RELAY)
        self.relays[cid] = (x, y)


def _noise1d(rng, n, octaves=((0.08, 2.0), (0.21, 1.0), (0.5, 0.4))):
    phases = [(rng.uniform(0, 6.28), f, a) for f, a in octaves]
    return [sum(a * math.sin(x * f + p) for p, f, a in phases) for x in range(n)]


def generate(planet, seed, richness=1.0, relays=()):
    rng = random.Random(seed)
    W = planet.width
    H = SKY_ROWS + planet.depth
    t = Terrain(planet, W, H, seed)
    tiles = t.tiles

    surf_noise = _noise1d(rng, W)
    soil_noise = _noise1d(rng, W, ((0.15, 2.0), (0.4, 1.0)))
    for x in range(W):
        s = SKY_ROWS + int(round(surf_noise[x] * 0.9))
        if abs(x - t.pad_x) <= PAD_HALF + 1:
            s = SKY_ROWS
        t.surface[x] = s
        soil_depth = 7 + int(soil_noise[x] * 1.5)
        for y in range(s, H):
            df = (y - SKY_ROWS) / planet.depth
            if y < s + soil_depth:
                tile = SOIL
            elif df < 0.5 + 0.05 * math.sin(x * 0.3):
                tile = ROCK
            else:
                tile = DEEP
            tiles[y * W + x] = tile

    # caves (worms)
    area = W * planet.depth
    for _ in range(int(planet.caves * area / 700)):
        x = rng.uniform(2, W - 2)
        y = rng.uniform(SKY_ROWS + 10, H - 4)
        ang = rng.uniform(0, 6.28)
        rad = rng.choice((0.8, 1.0, 1.2, 1.6))
        for _ in range(rng.randint(12, 46)):
            ang += rng.uniform(-0.6, 0.6)
            x += math.cos(ang)
            y += math.sin(ang) * 0.7
            if not (2 <= x < W - 2 and SKY_ROWS + 9 <= y < H - 3):
                break
            r = int(math.ceil(rad))
            for yy in range(int(y) - r, int(y) + r + 1):
                for xx in range(int(x) - r, int(x) + r + 1):
                    if (xx - x) ** 2 + (yy - y) ** 2 <= rad * rad and 1 <= xx < W - 1 and yy < H - 2:
                        tiles[yy * W + xx] = AIR

    def solid_here(x, y):
        return 1 <= x < W - 1 and t.surface[x] < y < H - 2 and tiles[y * W + x] in (SOIL, ROCK, DEEP)

    # ore veins
    for key, dmin, dmax, density, (smin, smax) in planet.ores:
        count = int(ORE_DENSITY * density * area / 1000 * richness + rng.random())
        ore_tile = ORE0 + ORE_INDEX[key]
        for _ in range(count):
            y0 = SKY_ROWS + 3 + int(rng.uniform(dmin, dmax) * (planet.depth - 6))
            x0 = rng.randint(1, W - 2)
            size = rng.randint(smin, smax)
            if rng.random() < richness - 1.0:
                size += 1
            x, y = x0, y0
            for _ in range(size):
                if solid_here(x, y):
                    tiles[y * W + x] = ore_tile
                d = rng.randint(0, 3)
                x += (1, -1, 0, 0)[d]
                y += (0, 0, 1, -1)[d]

    # ruins: rectangular wreckage with an air pocket
    ruin_boxes = []
    for _ in range(int(planet.ruins * area / 1000 + rng.random())):
        rw, rh = rng.randint(4, 8), rng.randint(3, 5)
        x0 = rng.randint(2, W - rw - 2)
        y0 = SKY_ROWS + 12 + rng.randint(0, max(1, planet.depth - rh - 16))
        for yy in range(y0, y0 + rh):
            for xx in range(x0, x0 + rw):
                edge = yy in (y0, y0 + rh - 1) or xx in (x0, x0 + rw - 1)
                if edge:
                    tiles[yy * W + xx] = RUIN if rng.random() < 0.85 else ROCK
                else:
                    tiles[yy * W + xx] = AIR if rng.random() < 0.7 else RUIN
        ruin_boxes.append((x0, y0, rw, rh))

    # archive caches (narrative logs): amber terminals inside ruins, plus buried data pods
    archives = 0
    for x0, y0, rw, rh in ruin_boxes:
        if rng.random() < 0.55:
            tiles[(y0 + rh - 2) * W + x0 + rng.randint(1, rw - 2)] = ARCHIVE
            archives += 1
    while archives < 2:
        cx = rng.randint(4, W - 5)
        cy = SKY_ROWS + 14 + rng.randint(0, planet.depth - 22)
        for yy in range(cy - 1, cy + 2):
            for xx in range(cx - 1, cx + 2):
                tiles[yy * W + xx] = RUIN
        tiles[cy * W + cx] = ARCHIVE
        archives += 1

    # lava pockets
    for _ in range(int(planet.lava * area / 1000 + rng.random())):
        x, y = rng.randint(3, W - 4), SKY_ROWS + 8 + rng.randint(0, planet.depth - 12)
        for _ in range(rng.randint(3, 12)):
            if solid_here(x, y):
                tiles[y * W + x] = LAVA
            d = rng.randint(0, 3)
            x += (1, -1, 0, 0)[d]
            y += (0, 0, 1, 0)[d]

    # gas pockets
    for _ in range(int(planet.gas * area)):
        x, y = rng.randint(2, W - 3), SKY_ROWS + 10 + rng.randint(0, planet.depth - 14)
        if solid_here(x, y):
            tiles[y * W + x] = GAS

    # borders
    for y in range(H):
        tiles[y * W] = BEDROCK
        tiles[y * W + W - 1] = BEDROCK
    for x in range(W):
        for y in range(H - 2, H):
            tiles[y * W + x] = BEDROCK
        if rng.random() < 0.5:
            tiles[(H - 3) * W + x] = BEDROCK

    # landing pad (flattened, cleared above)
    for x in range(t.pad_x - PAD_HALF, t.pad_x + PAD_HALF + 1):
        for y in range(0, SKY_ROWS):
            tiles[y * W + x] = AIR
        tiles[SKY_ROWS * W + x] = PAD
        for y in range(SKY_ROWS + 1, SKY_ROWS + 3):
            if tiles[y * W + x] in (AIR, LAVA, GAS):
                tiles[y * W + x] = ROCK

    t.lava_cells = {(i % W, i // W) for i, v in enumerate(tiles) if v == LAVA}
    for cid, depth_frac, x_frac in relays:
        t.place_relay(cid, depth_frac, x_frac)
    # the surface strip is visible from the start
    for x in range(W):
        for y in range(0, t.surface[x] + 2):
            t.revealed[y * W + x] = 1
    return t
