"""Interactive 360-degree skill web (Constellation and Meta-Constellation)."""

import math

import pygame

from .. import config as C
from ..skilltree import (BRANCHES, EXPANSE_R0, RINGS, describe_effects, get_meta, get_tree, node_color,
                         ring_radius)
from ..ui import Starfield, fmt_num, scale_color
from .base import Scene

PANEL_W = 300
KIND_LABEL = {"root": "ORIGIN", "gateway": "GATEWAY", "minor": "MINOR NODE", "notable": "NOTABLE",
              "major": "MAJOR NODE", "keystone": "KEYSTONE PERK", "mastery": "MASTERY BRIDGE",
              "unique": "UNIQUE NODE"}


def refund_cost(state):
    return 250 * state.cycle


class ConstellationScene(Scene):
    def __init__(self, app, meta=False):
        super().__init__(app)
        self.state = app.state
        self.meta = meta
        self.music_mood = "cosmos"
        self.tree = get_meta() if meta else get_tree()
        self.zoom = 1.0 if meta else 0.62
        self.cam_x, self.cam_y = 0.0, 0.0
        self.t = 0.0
        self.stars = Starfield(seed=12 if meta else 79, count=320)
        self.drag_from = None
        self.dragging = False
        self.hover = None
        self.search = ""
        self.search_focus = False
        self.matches = []
        self.match_i = 0
        self.flash = {}
        self.view_w = C.SCREEN_W - PANEL_W
        self.toast_margin = PANEL_W + 14

    # -- allocation model -------------------------------------------------------------
    def allocated(self):
        if self.meta:
            return {self.tree.by_key[k].id for k in self.state.meta if k in self.tree.by_key}
        return self.state.allocated

    def currency(self):
        return self.state.cores if self.meta else self.state.insight

    def try_allocate(self, nid):
        node = self.tree.nodes[nid]
        alloc = self.allocated()
        if not self.tree.can_allocate(alloc, nid):
            self.app.audio.play("error")
            return
        if self.currency() < node.cost:
            self.app.audio.play("error")
            self.state.notify(f"Not enough {self.tree.currency}", C.RED)
            return
        if self.meta:
            self.state.cores -= node.cost
            self.state.meta.add(node.key)
            self.apply_meta_now(node)
        else:
            self.state.insight -= node.cost
            self.state.allocated.add(nid)
        self.state.invalidate()
        self.flash[nid] = 1.0
        if node.kind in ("keystone", "mastery"):
            self.app.audio.play("keystone")
            self.state.notify(f"{KIND_LABEL[node.kind]} ONLINE: {node.name}", C.VIOLET)
        else:
            self.app.audio.play("unlock", 0.6)
            if node.kind == "major":
                self.state.notify(f"Major node: {node.name}", C.CYAN)

    def apply_meta_now(self, node):
        """Meta nodes that grant starting assets also apply immediately in the current cycle."""
        s = self.state
        flags = set(node.flags)
        if "meta:routes" in flags:
            for k in ("mars", "belt"):
                s.planets[k]["unlocked"] = True
        if "meta:deeproutes" in flags:
            for k in ("europa", "io"):
                s.planets[k]["unlocked"] = True
        if "meta:drones" in flags or "meta:drones2" in flags:
            s.drones["owned"] += 3
        if "meta:ship" in flags or "meta:ship2" in flags:
            from ..state import _new_ship
            s.fleet["ships"].append(_new_ship(len(s.fleet["ships"])))
        if node.effects.get("start_credits"):
            s.add_credits(node.effects["start_credits"], earned=False)
        from ..state import apply_meta_assets
        apply_meta_assets(s, flags)

    def try_refund(self, nid):
        if self.meta:
            return
        cost = refund_cost(self.state)
        if not self.tree.can_refund(self.state.allocated, nid):
            self.app.audio.play("error")
            self.state.notify("Cannot refund: other nodes depend on it", C.RED)
            return
        if self.state.credits < cost:
            self.app.audio.play("error")
            self.state.notify(f"Refund costs {cost} cr", C.RED)
            return
        self.state.credits -= cost
        self.state.allocated.discard(nid)
        self.state.insight += self.tree.nodes[nid].cost
        self.state.invalidate()
        self.app.audio.play("phase")

    # -- coordinates -------------------------------------------------------------------
    def to_screen(self, x, y):
        return (x - self.cam_x) * self.zoom + self.view_w / 2, (y - self.cam_y) * self.zoom + C.SCREEN_H / 2

    def to_world(self, sx, sy):
        return (sx - self.view_w / 2) / self.zoom + self.cam_x, (sy - C.SCREEN_H / 2) / self.zoom + self.cam_y

    def zoom_at(self, factor, sx, sy):
        wx, wy = self.to_world(sx, sy)
        self.zoom = max(0.18, min(2.4, self.zoom * factor))
        nx, ny = self.to_world(sx, sy)
        self.cam_x += wx - nx
        self.cam_y += wy - ny

    def center_on(self, node):
        self.cam_x, self.cam_y = node.x, node.y
        self.zoom = max(self.zoom, 0.9)

    # -- input ---------------------------------------------------------------------------
    def handle(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if self.search_focus:
                    if e.key in (pygame.K_ESCAPE,):
                        self.search_focus = False
                    elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.next_match()
                    elif e.key == pygame.K_BACKSPACE:
                        self.search = self.search[:-1]
                        self.update_matches()
                    elif e.unicode and e.unicode.isprintable() and len(self.search) < 24:
                        self.search += e.unicode
                        self.update_matches()
                    continue
                if e.key == pygame.K_ESCAPE:
                    self.app.pop()
                    return
                if e.key in (pygame.K_SLASH, pygame.K_f):
                    self.search_focus = True
                elif e.key == pygame.K_HOME:
                    self.cam_x = self.cam_y = 0
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    self.zoom_at(1.2, self.view_w / 2, C.SCREEN_H / 2)
                elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    self.zoom_at(1 / 1.2, self.view_w / 2, C.SCREEN_H / 2)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and e.pos[0] < self.view_w:
                self.drag_from = e.pos
                self.dragging = False
                self.search_focus = False
            elif e.type == pygame.MOUSEMOTION and self.drag_from is not None:
                if self.dragging or math.hypot(e.pos[0] - self.drag_from[0], e.pos[1] - self.drag_from[1]) > 5:
                    self.dragging = True
                    self.cam_x -= e.rel[0] / self.zoom
                    self.cam_y -= e.rel[1] / self.zoom
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                if self.drag_from is not None and not self.dragging and self.hover is not None:
                    self.try_allocate(self.hover)
                self.drag_from = None
                self.dragging = False
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 3 and e.pos[0] < self.view_w:
                if self.hover is not None:
                    self.try_refund(self.hover)
            elif e.type == pygame.MOUSEWHEEL:
                mx, my = pygame.mouse.get_pos()
                if mx < self.view_w:
                    self.zoom_at(1.15 ** e.y, mx, my)

    def update_matches(self):
        q = self.search.strip().lower()
        if not q:
            self.matches = []
            return
        self.matches = [n.id for n in self.tree.nodes
                        if q in n.name.lower() or any(q in line.lower() for line in n.lines())]
        self.match_i = 0

    def next_match(self):
        if self.matches:
            node = self.tree.nodes[self.matches[self.match_i % len(self.matches)]]
            self.center_on(node)
            self.match_i += 1

    def update(self, dt):
        self.t += dt
        held = self.app.held
        if not self.search_focus:
            speed = 700 / self.zoom * dt
            if held(pygame.K_LEFT, pygame.K_a):
                self.cam_x -= speed
            if held(pygame.K_RIGHT, pygame.K_d):
                self.cam_x += speed
            if held(pygame.K_UP, pygame.K_w):
                self.cam_y -= speed
            if held(pygame.K_DOWN, pygame.K_s):
                self.cam_y += speed
        lim = 1900 if not self.meta else 1150
        self.cam_x = max(-lim, min(lim, self.cam_x))
        self.cam_y = max(-lim, min(lim, self.cam_y))
        for k in list(self.flash):
            self.flash[k] -= dt * 1.5
            if self.flash[k] <= 0:
                del self.flash[k]

    # -- drawing ---------------------------------------------------------------------------
    def draw(self, surf):
        ui = self.app.ui
        surf.fill((4, 5, 12))
        self.stars.draw(surf, 1 / 60, drift=(2, 1))
        view = pygame.Rect(0, 0, self.view_w, C.SCREEN_H)
        surf.set_clip(view)
        alloc = self.allocated()
        tree = self.tree
        nodes = tree.nodes
        z = self.zoom
        # sector guides
        if not self.meta:
            cx, cy = self.to_screen(0, 0)
            for k in range(0, RINGS + 1, 4):
                r = int(ring_radius(k) * z)
                if r > 4:
                    pygame.draw.circle(surf, (14, 18, 30), (int(cx), int(cy)), r, 1)
            r = int((EXPANSE_R0 - 34) * z)
            if r > 4:
                pygame.draw.circle(surf, (40, 30, 60), (int(cx), int(cy)), r, 1)
                if z > 0.25:
                    ui.text(surf, "THE OUTER EXPANSE", (cx, cy - r - 14), max(11, int(18 * z)), (110, 90, 150),
                            anchor="center", bold=True)
            for br in BRANCHES:
                a = math.radians(br["angle"])
                lx, ly = self.to_screen(math.cos(a) * 1730, math.sin(a) * 1730)
                ui.text(surf, br["short"], (lx, ly), max(12, int(26 * z)), scale_color(br["color"], 0.7),
                        anchor="center", bold=True)
                if z > 0.4:
                    ui.text(surf, br["sector"], (lx, ly + max(14, int(26 * z))), 12, scale_color(br["color"], 0.45),
                            anchor="center")
        # edges
        W, H = self.view_w, C.SCREEN_H
        pos = [self.to_screen(n.x, n.y) for n in nodes]
        for a, b in tree.edges:
            ax, ay = pos[a]
            bx, by = pos[b]
            if (ax < 0 and bx < 0) or (ax > W and bx > W) or (ay < 0 and by < 0) or (ay > H and by > H):
                continue
            na, nb = nodes[a], nodes[b]
            ia, ib = a in alloc, b in alloc
            col = node_color(na if na.branch >= 0 else nb)
            if ia and ib:
                pygame.draw.line(surf, col, (ax, ay), (bx, by), 3 if z > 0.5 else 2)
            elif ia or ib:
                pygame.draw.line(surf, scale_color(col, 0.45), (ax, ay), (bx, by), 1)
            else:
                pygame.draw.line(surf, (34, 38, 52), (ax, ay), (bx, by), 1)
        # nodes
        mx, my = ui.mouse
        best, best_d = None, 1e9
        match_set = set(self.matches)
        for n in nodes:
            sx, sy = pos[n.id]
            if sx < -30 or sx > W + 30 or sy < -30 or sy > H + 30:
                continue
            is_alloc = n.id in alloc
            avail = not is_alloc and tree.can_allocate(alloc, n.id)
            col = node_color(n)
            r = self.node_radius(n)
            d = math.hypot(mx - sx, my - sy)
            if mx < W and d < max(r + 4, 8) and d < best_d:
                best, best_d = n.id, d
            self.draw_node(surf, n, sx, sy, r, col, is_alloc, avail)
            if n.id in match_set:
                pygame.draw.circle(surf, C.WHITE, (int(sx), int(sy)), int(r + 7 + 2 * math.sin(self.t * 6)), 1)
            if n.id in self.flash:
                k = self.flash[n.id]
                pygame.draw.circle(surf, col, (int(sx), int(sy)), int(r + (1 - k) * 40), 2)
            if n.kind in ("keystone", "mastery", "root") and z > 0.32 or (n.kind in ("major", "unique") and z > 0.75):
                ui.text(surf, n.name, (sx, sy + r + 4), 11 if n.kind != "keystone" else 12,
                        col if (is_alloc or avail) else scale_color(col, 0.55), anchor="midtop", bold=n.kind == "keystone")
        self.hover = best if not self.dragging else None
        surf.set_clip(None)
        if self.hover is not None:
            self.node_tooltip(nodes[self.hover], alloc)
        self.draw_panel(surf, alloc)

    def node_radius(self, n):
        z = self.zoom
        base = {"root": 22, "gateway": 10, "minor": 5, "notable": 8, "major": 11, "keystone": 16, "mastery": 12,
                "unique": 11}
        return max(2.0, base.get(n.kind, 6) * (0.55 + 0.45 * z))

    def draw_node(self, surf, n, sx, sy, r, col, is_alloc, avail):
        pulse = 0.65 + 0.35 * math.sin(self.t * 4 + n.id)
        if is_alloc:
            fill, edge = col, scale_color(col, 1.3)
            glow = self.app.get_glow(col, int(r * 2.2) + 2)
            surf.blit(glow, (sx - glow.get_width() / 2, sy - glow.get_height() / 2), special_flags=pygame.BLEND_ADD)
        elif avail:
            fill, edge = scale_color(col, 0.25), scale_color(col, pulse)
        else:
            fill, edge = (26, 28, 36), scale_color(col, 0.3)
        kind = n.kind
        if kind == "keystone":
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                rr = r if i % 2 == 0 else r * 0.45
                pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
            pygame.draw.polygon(surf, fill, pts)
            pygame.draw.polygon(surf, edge, pts, 2)
        elif kind == "major":
            pts = [(sx + math.cos(math.pi / 3 * i) * r, sy + math.sin(math.pi / 3 * i) * r) for i in range(6)]
            pygame.draw.polygon(surf, fill, pts)
            pygame.draw.polygon(surf, edge, pts, 2)
        elif kind == "unique":
            pts = [(sx + math.cos(math.pi / 8 + math.pi / 4 * i) * r, sy + math.sin(math.pi / 8 + math.pi / 4 * i) * r)
                   for i in range(8)]
            pygame.draw.polygon(surf, fill, pts)
            pygame.draw.polygon(surf, edge, pts, 2)
            pygame.draw.circle(surf, scale_color(edge, 1.2), (int(sx), int(sy)), max(1, int(r * 0.3)))
        elif kind == "mastery":
            pts = [(sx, sy - r), (sx + r * 0.8, sy), (sx, sy + r), (sx - r * 0.8, sy)]
            pygame.draw.polygon(surf, fill, pts)
            pygame.draw.polygon(surf, edge, pts, 2)
        elif kind == "root":
            pygame.draw.circle(surf, (40, 100, 200), (int(sx), int(sy)), int(r))
            pygame.draw.circle(surf, (90, 190, 120), (int(sx - r * 0.25), int(sy - r * 0.2)), int(r * 0.45))
            pygame.draw.circle(surf, C.WHITE, (int(sx), int(sy)), int(r), 2)
        else:
            pygame.draw.circle(surf, fill, (int(sx), int(sy)), int(r))
            pygame.draw.circle(surf, edge, (int(sx), int(sy)), int(r), 1 if kind == "minor" else 2)

    def node_tooltip(self, n, alloc):
        ui = self.app.ui
        col = node_color(n)
        sector = BRANCHES[n.branch]["sector"] if n.branch >= 0 else (
            "Cross-branch" if n.kind in ("mastery", "unique") else "")
        if n.kind == "unique" or (self.tree.original_count and n.id >= self.tree.original_count):
            sector = (sector + "  //  Outer Expanse").strip(" /")
        lines = [(n.name, col), (f"{KIND_LABEL.get(n.kind, n.kind)}" + (f"  //  {sector}" if sector else ""), C.GREY)]
        for line in n.lines():
            lines.append(("  " + line, C.WHITE))
        if n.id in alloc:
            lines.append(("ALLOCATED", C.CRT))
            if not self.meta and n.id != self.tree.root:
                lines.append((f"Right-click to refund ({refund_cost(self.state)} cr)", C.GREY))
        elif self.tree.can_allocate(alloc, n.id):
            ok = self.currency() >= n.cost
            lines.append((f"Click to allocate ({n.cost} {self.tree.currency})", C.CRT if ok else C.RED))
        else:
            steps = self.tree.path_cost(alloc, n.id)
            lines.append((f"Not connected - {steps} nodes away" if steps else "Not connected", C.AMBER))
        ui.tooltip(lines)

    def draw_panel(self, surf, alloc):
        ui = self.app.ui
        s = self.state
        x = self.view_w
        pygame.draw.rect(surf, (6, 10, 16), (x, 0, PANEL_W, C.SCREEN_H))
        pygame.draw.line(surf, C.CRT_DIM, (x, 0), (x, C.SCREEN_H))
        px = x + 16
        ui.wrapped(surf, self.tree.title, (px, 16, PANEL_W - 32, 50), 17, C.CRT, bold=True)
        ui.text(surf, f"{self.tree.currency.upper()}: {self.currency()}", (px, 66), 18,
                (200, 150, 255) if self.meta else C.CYAN, bold=True)
        ui.text(surf, f"Allocated {len(alloc)} / {len(self.tree.nodes)}", (px, 92), 13, C.WHITE)
        if not self.meta:
            ui.text(surf, f"Credits {fmt_num(s.credits)}", (px, 110), 13, C.GOLD)
        # search
        sr = pygame.Rect(px, 136, PANEL_W - 32, 28)
        pygame.draw.rect(surf, (12, 20, 24), sr)
        pygame.draw.rect(surf, C.CRT if self.search_focus else C.CRT_DIM, sr, 1)
        caret = "_" if self.search_focus and int(self.t * 2) % 2 == 0 else ""
        ui.text(surf, (self.search or ("" if self.search_focus else "search  [/]")) + caret, (sr.x + 8, sr.y + 6), 14,
                C.WHITE if self.search else C.GREY)
        if ui.clicked(sr):
            self.search_focus = True
        if self.search:
            ui.text(surf, f"{len(self.matches)} matches - ENTER to cycle", (px, 168), 11, C.CRT_DIM)
        # keystones / legend
        y = 192
        if not self.meta:
            ui.text(surf, "KEYSTONES", (px, y), 13, C.CRT, bold=True)
            y += 20
            for n in self.tree.nodes:
                if n.kind != "keystone":
                    continue
                col = node_color(n)
                r = pygame.Rect(px, y, PANEL_W - 32, 19)
                hov = ui.hover(r)
                if hov:
                    pygame.draw.rect(surf, (16, 26, 30), r)
                mark = "*" if n.id in alloc else "-"
                ui.text(surf, f"{mark} {n.name}", (px + 4, y + 2), 12, col if n.id in alloc else scale_color(col, 0.7))
                if hov:
                    ui.tooltip([(n.name, col)] + [(l, C.WHITE) for l in n.lines()] + [("Click to locate", C.GREY)])
                if ui.clicked(r):
                    self.center_on(n)
                y += 20
        else:
            for line in ("Meta nodes are permanent and carry", "through every Earth Rebirth.",
                         "Starting-asset perks also apply", "to the current cycle immediately."):
                ui.text(surf, line, (px, y), 12, C.GREY)
                y += 17
        y = C.SCREEN_H - 186
        ui.text(surf, "LEGEND", (px, y), 12, C.CRT, bold=True)
        legend = [("o  minor (+stat)", C.WHITE), ("O  notable (bundle)", C.WHITE), ("hex  major (gear licence)", C.WHITE),
                  ("star  keystone (build-defining)", C.WHITE), ("diamond  mastery bridge", C.WHITE),
                  ("octagon  unique (one of a kind)", C.WHITE)]
        for i, (t, c) in enumerate(legend):
            ui.text(surf, t, (px, y + 18 + i * 16), 11, C.GREY)
        ui.text(surf, "drag/WASD pan | wheel zoom | HOME centre", (px, C.SCREEN_H - 66), 11, C.CRT_DIM)
        if ui.button(surf, (px, C.SCREEN_H - 46, PANEL_W - 32, 34), "BACK TO TERMINAL  [ESC]", size=13):
            self.app.pop()
