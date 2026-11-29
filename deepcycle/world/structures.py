"""Surface outposts: placement rules, foundations, re-seating on regenerated terrain,
and procedural sprites for refineries, mass-driver cannons, battery stations and gate rings.

A structure is stored in the planet state as ``{"kind": str, "x": int | None}``; ``x`` is
the left-most footprint column. Its row is recomputed whenever terrain is (re)generated,
so outposts survive new dig sites and save/load.
"""

import math

import pygame

from ..config import TILE
from ..data import upgrades as U
from .terrain import (AIR, DEEP, FOUNDATION, LAVA, PAD_HALF, ROCK,
                      SKY_ROWS, SOIL, is_ore)

T = TILE
BUILDABLE = {SOIL, ROCK, DEEP, FOUNDATION}
MAX_SURFACE_DEPTH = 6   # tiles below the original surface line that still count as "surface"


def size(kind):
    spec = U.STRUCTURES[kind]
    return spec["w"], spec["h"]


def top_solid(tr, x):
    for y in range(tr.h):
        if tr.get(x, y) not in (AIR, LAVA):
            return y
    return tr.h - 1


def taken_columns(structures, ignore=None):
    cols = set()
    for s in structures:
        if s is ignore or s.get("x") is None:
            continue
        w, _ = size(s["kind"])
        cols.update(range(s["x"] - 1, s["x"] + w + 1))
    return cols


def check_site(tr, structures, kind, x0, rig_rect=None):
    """Validate a site. Returns (ok, reason, ground_row)."""
    w, h = size(kind)
    if x0 < 1 or x0 + w > tr.w - 1:
        return False, "edge of the sector", None
    lo, hi = tr.pad_x - PAD_HALF - 1, tr.pad_x + PAD_HALF + 1
    if x0 <= hi and x0 + w - 1 >= lo:
        return False, "too close to the landing pad", None
    taken = taken_columns(structures)
    if any(c in taken for c in range(x0, x0 + w)):
        return False, "overlaps another structure", None
    tops = [top_solid(tr, c) for c in range(x0, x0 + w)]
    g = min(tops)
    if max(tops) - g > 2:
        return False, "ground too uneven - flatten it", None
    for c, top in zip(range(x0, x0 + w), tops):
        tile = tr.get(c, top)
        if not (tile in BUILDABLE or is_ore(tile)):
            return False, "unstable ground", None
    if g > SKY_ROWS + MAX_SURFACE_DEPTH:
        return False, "surface sites only", None
    if g - h < 1:
        return False, "no headroom", None
    for c, top in zip(range(x0, x0 + w), tops):
        for y in range(g - h, top):
            if tr.get(c, y) == LAVA:
                return False, "lava in the way", None
            if rig_rect is not None and y >= g and rig_rect.colliderect(pygame.Rect(c * T, y * T, T, T)):
                return False, "rig is in the way", None
    return True, "", g


def build_foundation(tr, x0, w, h, g):
    """Fill under the footprint, lay an undrillable foundation row, clear the footprint."""
    for c in range(x0, x0 + w):
        top = top_solid(tr, c)
        for y in range(g + 1, top):
            tr.set(c, y, ROCK)
        tr.set(c, g, FOUNDATION)
        for y in range(max(0, g - h), g):
            if tr.get(c, y) != AIR:
                tr.set(c, y, AIR)
        tr.surface[c] = g


def place(tr, structure, g):
    w, h = size(structure["kind"])
    build_foundation(tr, structure["x"], w, h, g)
    structure["y"] = g - h


def auto_site(tr, structures, kind):
    w, _ = size(kind)
    left0 = tr.pad_x - PAD_HALF - 2 - w
    right0 = tr.pad_x + PAD_HALF + 2
    for d in range(0, tr.w):
        for x0 in (left0 - d, right0 + d):
            ok, _, g = check_site(tr, structures, kind, x0)
            if ok:
                return x0, g
    return None, None


def seat_all(tr, structures):
    """Seat structures that have no row yet onto the terrain (already-seated ones are obstacles).

    Fresh terrain: clear every ``y`` first (``unseat``) so all structures are re-seated."""
    placed = [s for s in structures if s.get("x") is not None and s.get("y") is not None]
    fixed = [s for s in structures if s.get("x") is not None and s.get("y") is None]
    floating = [s for s in structures if s.get("x") is None]
    for s in fixed:
        w, h = size(s["kind"])
        x0 = max(1, min(tr.w - 1 - w, s["x"]))
        s["x"] = x0
        g = min(top_solid(tr, c) for c in range(x0, x0 + w))
        g = max(h + 1, min(g, SKY_ROWS + MAX_SURFACE_DEPTH))
        place(tr, s, g)
        placed.append(s)
    for s in floating:
        x0, g = auto_site(tr, placed, s["kind"])
        if x0 is None:
            continue
        s["x"] = x0
        place(tr, s, g)
        placed.append(s)


def unseat(structures):
    for s in structures:
        s.pop("y", None)


def structure_at(structures, tx, ty):
    for s in structures:
        if s.get("x") is None or s.get("y") is None:
            continue
        w, h = size(s["kind"])
        if s["x"] <= tx < s["x"] + w and s["y"] <= ty < s["y"] + h:
            return s
    return None


def footprint_cells(structures):
    cells = set()
    for s in structures:
        if s.get("x") is None or s.get("y") is None:
            continue
        w, h = size(s["kind"])
        for y in range(s["y"], s["y"] + h):
            for x in range(s["x"], s["x"] + w):
                cells.add((x, y))
    return cells


def center_px(s):
    w, h = size(s["kind"])
    return (s["x"] + w / 2) * T, (s["y"] + h / 2) * T


# ======================================================================================
# sprites
# ======================================================================================
def draw(surf, s, px, py, t, info, ghost=None):
    """Draw structure ``s`` with its footprint's top-left at screen (px, py).

    ``info`` carries live state for animation: active, fire, gate, charging, powered.
    ``ghost`` is None for real buildings or (r, g, b) for a translucent placement preview.
    """
    kind = s["kind"]
    w, h = size(kind)
    W, H = w * T, h * T
    px, py = int(round(px)), int(round(py))
    if ghost is not None:
        layer = pygame.Surface((W + 40, H + 40), pygame.SRCALPHA)
        _DRAW[kind](layer, 20, 20, W, H, t, info)
        tint = pygame.Surface(layer.get_size(), pygame.SRCALPHA)
        tint.fill((*ghost, 120))
        layer.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(layer, (px - 20, py - 20))
        pygame.draw.rect(surf, ghost, (px, py, W, H), 1)
        return
    _DRAW[kind](surf, px, py, W, H, t, info)


def _refinery(surf, x, y, W, H, t, info):
    active = info.get("active")
    base = (70, 74, 82)
    pygame.draw.rect(surf, (40, 42, 48), (x + 2, y + 18, W - 4, H - 18))
    pygame.draw.rect(surf, base, (x + 4, y + 20, W - 8, H - 22))
    pygame.draw.rect(surf, (100, 106, 116), (x + 4, y + 20, W - 8, 4))
    # smokestack
    pygame.draw.rect(surf, (56, 58, 64), (x + 10, y - 14, 12, 36))
    pygame.draw.rect(surf, (200, 70, 40), (x + 10, y - 10, 12, 3))
    # furnace window
    flick = 0.7 + 0.3 * math.sin(t * 11) * math.sin(t * 3.7) if active else 0.25
    glow = (int(255 * flick), int(130 * flick), int(40 * flick))
    pygame.draw.rect(surf, (30, 20, 16), (x + 34, y + 28, 30, 18))
    pygame.draw.rect(surf, glow, (x + 36, y + 30, 26, 14))
    # hopper
    pygame.draw.polygon(surf, (90, 96, 104), [(x + W - 30, y + 8), (x + W - 6, y + 8), (x + W - 14, y + 22),
                                              (x + W - 22, y + 22)])
    # conveyor
    pygame.draw.rect(surf, (36, 36, 40), (x + 4, y + H - 8, W - 8, 5))
    off = int(t * 30) % 8 if active else 0
    for i in range(x + 6 + off, x + W - 6, 8):
        pygame.draw.line(surf, (120, 120, 130), (i, y + H - 7), (i, y + H - 4))


def _driver(surf, x, y, W, H, t, info):
    bx, by = x + W // 2, y + H - 14
    pygame.draw.rect(surf, (54, 58, 66), (x + 2, y + H - 18, W - 4, 18))
    pygame.draw.rect(surf, (90, 96, 106), (x + 2, y + H - 18, W - 4, 4))
    tip = (x + W + 18, y + 2)
    pygame.draw.line(surf, (120, 128, 140), (bx - 6, by), (tip[0] - 6, tip[1]), 6)
    pygame.draw.line(surf, (160, 168, 180), (bx + 2, by), (tip[0] + 2, tip[1] + 2), 3)
    charge = (0.5 + 0.5 * math.sin(t * 6)) if info.get("active") else 0.15
    for k in range(1, 6):
        f = k / 6
        cx = bx + (tip[0] - bx) * f
        cy = by + (tip[1] - by) * f
        col = (int(60 + 120 * charge), int(160 + 80 * charge), 255)
        pygame.draw.circle(surf, col, (int(cx), int(cy)), 6, 2)
    fire = info.get("fire", 0.0)
    if fire > 0:
        k = fire
        pygame.draw.circle(surf, (255, 255, 220), (int(tip[0] + 10 * (1 - k)), int(tip[1] - 20 * (1 - k))),
                           int(3 + 6 * k))


def _battery(surf, x, y, W, H, t, info):
    pygame.draw.rect(surf, (46, 50, 56), (x + 2, y + H - 10, W - 4, 10))
    level = 0.55 + 0.45 * math.sin(t * 0.7 + x)
    for i in range(2):
        cx = x + 6 + i * 28
        pygame.draw.rect(surf, (70, 76, 86), (cx, y + 10, 22, H - 20), border_radius=6)
        pygame.draw.rect(surf, (30, 34, 38), (cx + 5, y + 16, 12, H - 32))
        fill = int((H - 32) * level)
        col = (90, 230, 120) if not info.get("charging") else (150, 255, 200)
        pygame.draw.rect(surf, col, (cx + 5, y + 16 + (H - 32 - fill), 12, fill))
        pygame.draw.rect(surf, (140, 150, 160), (cx + 8, y + 6, 6, 5))
    if int(t * 4) % 3 == 0:
        pygame.draw.line(surf, (190, 255, 220), (x + W // 2 - 4, y + 4), (x + W // 2 + 4, y - 6), 1)


def _gate(surf, x, y, W, H, t, info):
    gate = info.get("gate") or {}
    cx, cy = x + W // 2, y + H // 2 - 6
    pygame.draw.polygon(surf, (60, 62, 72), [(x + 6, y + H), (x + 22, y + H), (cx - 26, cy + 30)])
    pygame.draw.polygon(surf, (60, 62, 72), [(x + W - 6, y + H), (x + W - 22, y + H), (cx + 26, cy + 30)])
    stab = gate.get("stability", 100.0) / 100.0
    offline = gate.get("offline", 0) > 0
    lvl = gate.get("level", 0)
    pygame.draw.circle(surf, (50, 52, 62), (cx, cy), 54, 10)
    pygame.draw.circle(surf, (110, 116, 130), (cx, cy), 54, 2)
    for k in range(8):
        a = k * math.pi / 4
        pygame.draw.circle(surf, (150, 120, 255) if not offline else (70, 50, 70),
                           (int(cx + math.cos(a) * 54), int(cy + math.sin(a) * 54)), 3)
    if offline:
        if int(t * 8) % 2 == 0:
            pygame.draw.circle(surf, (120, 40, 50), (cx, cy), 40, 1)
        return
    if lvl <= 0:
        pygame.draw.circle(surf, (60, 50, 90), (cx, cy), 42, 1)
        return
    hue = (int(120 + 60 * stab), int(80 * stab + 40), int(170 + 85 * stab)) if stab > 0.6 else \
        (255, int(90 + 120 * stab), int(80 + 100 * stab))
    for k in range(5):
        r = 44 - k * 8
        a0 = t * (1.5 + k * 0.6) * (1 if k % 2 else -1)
        rect = pygame.Rect(cx - r, cy - r, r * 2, r * 2)
        pygame.draw.arc(surf, hue, rect, a0, a0 + 2.2 + stab, 2)
    jitter = (1 - stab) * 6
    pygame.draw.circle(surf, hue, (int(cx + math.sin(t * 40) * jitter), cy), 6)


_DRAW = {"refinery": _refinery, "driver": _driver, "battery": _battery, "gate": _gate}
