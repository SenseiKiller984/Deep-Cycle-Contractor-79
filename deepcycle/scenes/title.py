"""Title screen: continue, new contract, settings, quit."""

import math
import random

import pygame

from .. import config as C
from .. import paths
from ..state import GameState, new_game
from ..ui import Starfield, fmt_num, fmt_time, scale_color
from .base import Scene


class TitleScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.music_mood = "title"
        self.t = 0.0
        self.stars = Starfield(seed=3, count=300)
        self.mode = "main"
        self.confirm_new = False
        self.save_info = None
        data = paths.read_json(paths.save_path())
        if data:
            self.save_info = data
        rng = random.Random(5)
        self.ridge = [(x, 560 + 30 * math.sin(x * 0.004) + 14 * math.sin(x * 0.019) + rng.uniform(-4, 4))
                      for x in range(0, C.SCREEN_W + 21, 20)]

    def handle(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    if self.mode != "main" or self.confirm_new:
                        self.mode = "main"
                        self.confirm_new = False
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.mode == "main" and self.save_info:
                    self.continue_game()

    def update(self, dt):
        self.t += dt

    def continue_game(self):
        state = GameState.load()
        if state is None:
            self.app.state = None
            self.save_info = None
            return
        self.app.start(state)

    def new_game(self):
        self.app.start(new_game())

    def draw(self, surf):
        ui = self.app.ui
        surf.fill((3, 4, 10))
        self.stars.draw(surf, 1 / 60, drift=(10, 0))
        # Earth rising
        ex, ey = C.SCREEN_W * 0.8, 210
        pygame.draw.circle(surf, (20, 40, 80), (int(ex), int(ey)), 96)
        pygame.draw.circle(surf, (40, 90, 180), (int(ex - 4), int(ey - 4)), 88)
        for i, (ox, oy, r) in enumerate(((-30, -20, 26), (20, 10, 34), (-10, 40, 18))):
            pygame.draw.circle(surf, (70, 140, 80), (int(ex + ox), int(ey + oy)), r)
        pygame.draw.circle(surf, (140, 90, 60), (int(ex + 30), int(ey - 40)), 14)   # dust belts
        pygame.draw.circle(surf, (120, 200, 255), (int(ex), int(ey)), 96, 2)
        # lunar horizon with the depot
        pts = [(0, C.SCREEN_H)] + self.ridge + [(C.SCREEN_W, C.SCREEN_H)]
        pygame.draw.polygon(surf, (60, 60, 66), pts)
        pygame.draw.lines(surf, (130, 130, 140), False, self.ridge, 2)
        bx = 930
        by = 540
        pygame.draw.rect(surf, (54, 60, 70), (bx, by - 80, 40, 80))
        pygame.draw.rect(surf, (30, 34, 40), (bx - 6, by - 92, 52, 14))
        pygame.draw.line(surf, (150, 150, 160), (bx + 20, by - 92), (bx + 20, by - 130), 2)
        if int(self.t * 2) % 2 == 0:
            pygame.draw.circle(surf, (255, 60, 50), (bx + 20, by - 132), 3)
        for i in range(3):
            pygame.draw.rect(surf, (120, 220, 255), (bx - 2 + i * 16, by - 88, 10, 6))
        # beam of a freighter launching
        k = (self.t * 0.25) % 1.0
        fx, fy = 1040 + k * 160, 520 - k * 480
        pygame.draw.line(surf, (255, 170, 80), (fx, fy), (fx - 12, fy + 30), 2)
        pygame.draw.circle(surf, (255, 240, 200), (int(fx), int(fy)), 3)
        # title
        glow = 0.75 + 0.25 * math.sin(self.t * 2)
        for off, col in ((3, (20, 60, 40)), (0, scale_color(C.CRT, glow))):
            ui.text(surf, "DEEP-CYCLE", (80 + off, 90 + off), 76, col, bold=True)
        ui.text(surf, "CONTRACTOR 79", (84, 178), 40, C.GOLD, bold=True)
        ui.text(surf, C.GAME_SUBTITLE, (86, 232), 16, C.CRT_MID)
        ui.text(surf, "Debt-laden. Solitary. Licensed to dig.", (86, 256), 14, C.GREY)
        if self.mode == "main":
            self.draw_main(surf)
        else:
            self.draw_settings(surf)
        ui.text(surf, f"v{C.VERSION}  //  Windows & Linux  //  pygame-ce", (16, C.SCREEN_H - 24), 12, C.GREY)
        ui.text(surf, "F11 fullscreen", (C.SCREEN_W - 16, C.SCREEN_H - 24), 12, C.GREY, anchor="topright")
        if self.app.settings.get("crt_effect", True):
            self.app.crt.draw(surf, 1 / 60, 0.6)

    def draw_main(self, surf):
        ui = self.app.ui
        x, y, w = 86, 310, 340
        if self.save_info:
            info = self.save_info
            label = "CONTINUE SHIFT"
            if ui.button(surf, (x, y, w, 50), label, color=C.GOLD, size=18):
                self.continue_game()
            ui.text(surf, f"Cycle {info.get('cycle', 1)}  |  {fmt_num(info.get('credits', 0))} cr  |  "
                          f"{fmt_time(info.get('play_time', 0))} on shift", (x + 4, y + 56), 12, C.CRT_DIM)
            y += 84
        if not self.confirm_new:
            if ui.button(surf, (x, y, w, 46), "NEW CONTRACT", size=17):
                if self.save_info:
                    self.confirm_new = True
                else:
                    self.new_game()
        else:
            if ui.button(surf, (x, y, w, 46), "OVERWRITE SAVE? CONFIRM", color=C.RED, size=15):
                self.new_game()
        y += 58
        if ui.button(surf, (x, y, w, 46), "SETTINGS", size=17):
            self.mode = "settings"
        y += 58
        if ui.button(surf, (x, y, w, 46), "QUIT", color=C.RED, size=17):
            self.app.quit()

    def draw_settings(self, surf):
        ui = self.app.ui
        st = self.app.settings
        x, y, w = 86, 310, 420
        ui.panel(surf, (x - 10, y - 10, w + 20, 378), "SETTINGS")
        for key, label in (("master_volume", "MASTER VOLUME"), ("music_volume", "MUSIC VOLUME"),
                           ("sfx_volume", "EFFECTS VOLUME")):
            ui.text(surf, f"{label}  {int(st[key] * 100)}%", (x + 6, y + 16), 15, C.CRT)
            if ui.button(surf, (x + 280, y + 8, 50, 32), "-"):
                st[key] = round(max(0.0, st[key] - 0.1), 2)
                paths.save_settings(st)
            if ui.button(surf, (x + 340, y + 8, 50, 32), "+"):
                st[key] = round(min(1.0, st[key] + 0.1), 2)
                paths.save_settings(st)
            y += 48
        for key, label in (("fullscreen", "FULLSCREEN"), ("crt_effect", "CRT SCANLINES"),
                           ("screen_shake", "SCREEN SHAKE")):
            on = st[key]
            if ui.button(surf, (x + 6, y + 8, w - 12, 36), f"{label}: {'ON' if on else 'OFF'}", selected=on, size=14):
                if key == "fullscreen":
                    self.app.toggle_fullscreen()
                else:
                    st[key] = not on
                    paths.save_settings(st)
            y += 46
        ui.text(surf, f"Saves: {paths.data_dir()}", (x + 6, y + 14), 11, C.GREY)
        if ui.button(surf, (x + 6, y + 36, 140, 34), "BACK", size=14):
            self.mode = "main"
