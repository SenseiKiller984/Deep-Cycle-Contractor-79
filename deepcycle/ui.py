"""Immediate-mode UI helpers: buttons, panels, bars, text wrapping, tooltips,
scroll areas and the CRT post-processing overlay."""

import math

import pygame

from . import config as C


def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def scale_color(c, k):
    return (max(0, min(255, int(c[0] * k))), max(0, min(255, int(c[1] * k))), max(0, min(255, int(c[2] * k))))


def fmt_num(n) -> str:
    n = float(n)
    sign = "-" if n < 0 else ""
    n = abs(n)
    if n >= 1e9:
        return f"{sign}{n / 1e9:.2f}B"
    if n >= 1e6:
        return f"{sign}{n / 1e6:.2f}M"
    if n >= 1e4:
        return f"{sign}{n / 1e3:.1f}K"
    return f"{sign}{int(n):,}"


def fmt_time(seconds) -> str:
    seconds = max(0, int(seconds))
    if seconds >= 3600:
        return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"
    return f"{seconds // 60}:{seconds % 60:02d}"


class UI:
    def __init__(self, app):
        self.app = app
        self.fonts = app.fonts
        self.mouse = (0, 0)
        self.click = None
        self.rclick = None
        self.wheel = 0
        self.mouse_down = False
        self._tooltip = None
        self._scroll = {}
        self._wrap_cache = {}
        self._hot = None
        self._last_hot = None
        self.clip = None

    # -- frame lifecycle -------------------------------------------------------
    def begin(self, events):
        self.mouse = pygame.mouse.get_pos()
        self.click = None
        self.rclick = None
        self.wheel = 0
        self._tooltip = None
        self._last_hot, self._hot = self._hot, None
        for e in events:
            if e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:
                    self.click = e.pos
                    self.mouse_down = True
                elif e.button == 3:
                    self.rclick = e.pos
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.mouse_down = False
            elif e.type == pygame.MOUSEWHEEL:
                self.wheel += e.y

    def push_clip(self, surf, rect):
        self.clip = pygame.Rect(rect)
        surf.set_clip(self.clip)

    def pop_clip(self, surf):
        self.clip = None
        surf.set_clip(None)

    def _in_clip(self, pos):
        return self.clip is None or self.clip.collidepoint(pos)

    def hover(self, rect) -> bool:
        return pygame.Rect(rect).collidepoint(self.mouse) and self._in_clip(self.mouse)

    def clicked(self, rect) -> bool:
        if self.click and pygame.Rect(rect).collidepoint(self.click) and self._in_clip(self.click):
            self.click = None
            return True
        return False

    def rclicked(self, rect) -> bool:
        if self.rclick and pygame.Rect(rect).collidepoint(self.rclick):
            self.rclick = None
            return True
        return False

    # -- text -----------------------------------------------------------------
    def font(self, size=16, bold=False, kind="mono"):
        return self.fonts.get(kind, size, bold)

    def text(self, surf, text, pos, size=16, color=C.CRT, anchor="topleft", bold=False, kind="mono"):
        img = self.fonts.render(self.font(size, bold, kind), str(text), color)
        rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
        surf.blit(img, rect)
        return rect

    def text_width(self, text, size=16, bold=False, kind="mono"):
        return self.font(size, bold, kind).size(str(text))[0]

    def wrap(self, text, width, size=16, bold=False, kind="mono"):
        key = (text, width, size, bold, kind)
        lines = self._wrap_cache.get(key)
        if lines is not None:
            return lines
        font = self.font(size, bold, kind)
        lines = []
        for para in str(text).split("\n"):
            words = para.split(" ")
            cur = ""
            for w in words:
                trial = w if not cur else cur + " " + w
                if font.size(trial)[0] <= width:
                    cur = trial
                else:
                    if cur:
                        lines.append(cur)
                    cur = w
            lines.append(cur)
        if len(self._wrap_cache) > 2000:
            self._wrap_cache.clear()
        self._wrap_cache[key] = lines
        return lines

    def wrapped(self, surf, text, rect, size=15, color=C.CRT, line_h=None, bold=False, kind="mono", max_lines=None):
        rect = pygame.Rect(rect)
        line_h = line_h or int(size * 1.25)
        lines = self.wrap(text, rect.w, size, bold, kind)
        if max_lines is not None:
            lines = lines[:max_lines]
        y = rect.y
        for line in lines:
            self.text(surf, line, (rect.x, y), size, color, bold=bold, kind=kind)
            y += line_h
        return y - rect.y

    # -- widgets --------------------------------------------------------------
    def panel(self, surf, rect, title=None, color=C.CRT_DIM, fill=C.PANEL, title_color=None, alpha=None):
        rect = pygame.Rect(rect)
        if alpha is not None:
            s = pygame.Surface(rect.size, pygame.SRCALPHA)
            s.fill((*fill, alpha))
            surf.blit(s, rect)
        else:
            pygame.draw.rect(surf, fill, rect)
        pygame.draw.rect(surf, color, rect, 1)
        # corner ticks
        L = 7
        for cx, cy, dx, dy in ((rect.left, rect.top, 1, 1), (rect.right - 1, rect.top, -1, 1),
                               (rect.left, rect.bottom - 1, 1, -1), (rect.right - 1, rect.bottom - 1, -1, -1)):
            pygame.draw.line(surf, title_color or C.CRT, (cx, cy), (cx + dx * L, cy), 2)
            pygame.draw.line(surf, title_color or C.CRT, (cx, cy), (cx, cy + dy * L), 2)
        if title:
            img = self.fonts.render(self.font(14, True), f" {title} ", title_color or C.CRT)
            bg = pygame.Rect(rect.x + 12, rect.y - 8, img.get_width(), 16)
            pygame.draw.rect(surf, C.BG, bg)
            surf.blit(img, (bg.x, rect.y - 9))
        return rect

    def button(self, surf, rect, label, enabled=True, color=C.CRT, size=15, selected=False, tooltip=None,
               sound="click", bold=True):
        rect = pygame.Rect(rect)
        hovered = self.hover(rect)
        if hovered:
            self._hot = (rect.x, rect.y, label)
            if tooltip:
                self.tooltip(tooltip)
        if not enabled:
            fill, edge, fg = (14, 18, 20), C.GREY_DIM, C.GREY
        elif selected:
            fill, edge, fg = scale_color(color, 0.35), color, C.WHITE
        elif hovered:
            fill, edge, fg = scale_color(color, 0.22), color, C.WHITE
        else:
            fill, edge, fg = scale_color(color, 0.09), scale_color(color, 0.6), color
        pygame.draw.rect(surf, fill, rect)
        pygame.draw.rect(surf, edge, rect, 1)
        if hovered and enabled:
            pygame.draw.line(surf, color, (rect.x + 2, rect.bottom - 2), (rect.right - 3, rect.bottom - 2))
        self.text(surf, label, rect.center, size, fg, anchor="center", bold=bold)
        if enabled and self.clicked(rect):
            if sound:
                self.app.audio.play(sound)
            return True
        if not enabled and self.click and rect.collidepoint(self.click) and self._in_clip(self.click):
            self.click = None
            self.app.audio.play("error")
        return False

    def bar(self, surf, rect, frac, color, back=(20, 26, 30), border=C.GREY_DIM, marker=None):
        rect = pygame.Rect(rect)
        pygame.draw.rect(surf, back, rect)
        frac = max(0.0, min(1.0, frac))
        if frac > 0:
            pygame.draw.rect(surf, color, (rect.x, rect.y, max(1, int(rect.w * frac)), rect.h))
        if marker is not None:
            mx = rect.x + int(rect.w * marker)
            pygame.draw.line(surf, C.WHITE, (mx, rect.y - 2), (mx, rect.bottom + 1))
        pygame.draw.rect(surf, border, rect, 1)

    def pips(self, surf, pos, filled, total, color, size=8, gap=3):
        x, y = pos
        for i in range(total):
            r = pygame.Rect(x + i * (size + gap), y, size, size)
            if i < filled:
                pygame.draw.rect(surf, color, r)
            else:
                pygame.draw.rect(surf, scale_color(color, 0.35), r, 1)

    # -- tooltip ----------------------------------------------------------------
    def tooltip(self, lines):
        if isinstance(lines, str):
            lines = [lines]
        self._tooltip = lines

    def draw_tooltip(self, surf):
        if not self._tooltip:
            return
        lines = []
        for item in self._tooltip:
            if isinstance(item, tuple):
                text, color = item
            else:
                text, color = item, C.WHITE
            for wl in self.wrap(text, 360, 14):
                lines.append((wl, color))
        w = max(self.text_width(t, 14) for t, _ in lines) + 20
        h = len(lines) * 18 + 14
        x, y = self.mouse[0] + 18, self.mouse[1] + 14
        if x + w > C.SCREEN_W - 4:
            x = self.mouse[0] - w - 12
        if y + h > C.SCREEN_H - 4:
            y = C.SCREEN_H - h - 4
        box = pygame.Surface((w, h), pygame.SRCALPHA)
        box.fill((6, 10, 12, 236))
        surf.blit(box, (x, y))
        pygame.draw.rect(surf, C.CRT_MID, (x, y, w, h), 1)
        for i, (t, color) in enumerate(lines):
            self.text(surf, t, (x + 10, y + 7 + i * 18), 14, color)

    # -- scroll areas ----------------------------------------------------------------
    def scroll(self, key, rect, content_h, step=40):
        rect = pygame.Rect(rect)
        off = self._scroll.get(key, 0)
        max_off = max(0, content_h - rect.h)
        if self.wheel and rect.collidepoint(self.mouse):
            off -= self.wheel * step
            self.wheel = 0
        off = max(0, min(max_off, off))
        self._scroll[key] = off
        if max_off > 0:
            track = pygame.Rect(rect.right - 4, rect.y, 3, rect.h)
            pygame.draw.rect(self.app.screen, C.CRT_DARK, track)
            th = max(20, int(rect.h * rect.h / content_h))
            ty = rect.y + int((rect.h - th) * off / max_off)
            pygame.draw.rect(self.app.screen, C.CRT_DIM, (track.x, ty, 3, th))
        return off

    def reset_scroll(self, key):
        self._scroll.pop(key, None)


class CRTOverlay:
    """Scanlines + vignette + faint flicker, precomputed once."""

    def __init__(self, size):
        w, h = size
        self.scan = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(0, h, 3):
            pygame.draw.line(self.scan, (0, 0, 0, 46), (0, y), (w, y))
        self.vignette = pygame.Surface(size, pygame.SRCALPHA)
        steps = 28
        for i in range(steps):
            t = i / steps
            a = int(140 * (1 - t) ** 2.4)
            inset_x = int(t * w * 0.18)
            inset_y = int(t * h * 0.18)
            pygame.draw.rect(self.vignette, (0, 0, 0, a), (inset_x, inset_y, w - 2 * inset_x, h - 2 * inset_y),
                             max(1, int(w * 0.18 / steps) + 1))
        self.t = 0.0

    def draw(self, surf, dt, strength=1.0):
        self.t += dt
        surf.blit(self.scan, (0, 0))
        surf.blit(self.vignette, (0, 0))
        flick = 6 + 4 * math.sin(self.t * 13.0) + 3 * math.sin(self.t * 61.0)
        band_y = int((self.t * 90) % (C.SCREEN_H + 120)) - 60
        band = pygame.Surface((C.SCREEN_W, 60), pygame.SRCALPHA)
        band.fill((120, 255, 170, int(6 * strength)))
        surf.blit(band, (0, band_y))
        if flick > 0:
            fl = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
            fl.fill((0, 0, 0, int(flick * strength)))
            surf.blit(fl, (0, 0))


class Starfield:
    def __init__(self, seed=79, count=260, size=(C.SCREEN_W, C.SCREEN_H)):
        import random
        rng = random.Random(seed)
        self.w, self.h = size
        self.stars = [(rng.uniform(0, self.w), rng.uniform(0, self.h), rng.uniform(0.2, 1.0), rng.uniform(0, 6.28))
                      for _ in range(count)]
        self.t = 0.0

    def draw(self, surf, dt, drift=(6.0, 0.0), tint=(200, 220, 255)):
        self.t += dt
        for x, y, depth, ph in self.stars:
            px = (x - self.t * drift[0] * depth) % self.w
            py = (y - self.t * drift[1] * depth) % self.h
            tw = 0.6 + 0.4 * math.sin(self.t * 2.0 + ph)
            c = scale_color(tint, depth * tw)
            if depth > 0.85:
                pygame.draw.circle(surf, c, (int(px), int(py)), 2)
            else:
                surf.fill(c, (int(px), int(py), 1, 1))
