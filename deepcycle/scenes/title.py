"""Title screen: continue, three save slots, settings, quit."""

import math
import random
import time

import pygame

from .. import config as C
from .. import paths
from ..state import GameState, new_game, slot_summary
from ..ui import Starfield, fmt_num, fmt_time, scale_color
from .base import Scene


class TitleScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.music_mood = "title"
        self.t = 0.0
        self.stars = Starfield(seed=3, count=300)
        self.mode = "main"
        self.confirm = None
        self.refresh_slots()
        rng = random.Random(5)
        self.ridge = [(x, 560 + 30 * math.sin(x * 0.004) + 14 * math.sin(x * 0.019) + rng.uniform(-4, 4))
                      for x in range(0, C.SCREEN_W + 21, 20)]

    def refresh_slots(self):
        self.slots = {slot: slot_summary(slot) for slot in paths.SLOTS}
        last = self.app.settings.get("last_slot", 1)
        self.last_slot = last if last in paths.SLOTS else 1

    @property
    def continue_slot(self):
        info = self.slots.get(self.last_slot)
        if info and not info.get("corrupt"):
            return self.last_slot
        for slot in paths.SLOTS:
            if self.slots[slot] and not self.slots[slot].get("corrupt"):
                return slot
        return None

    def handle(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    if self.confirm:
                        self.confirm = None
                    elif self.mode != "main":
                        self.mode = "main"
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.mode == "main" \
                        and self.continue_slot is not None:
                    self.load_slot(self.continue_slot)

    def update(self, dt):
        self.t += dt

    def load_slot(self, slot):
        state = GameState.load(slot)
        if state is None:
            self.app.audio.play("error")
            self.refresh_slots()
            return
        self.app.start(state)

    def new_game(self, slot):
        state = new_game()
        state.slot = slot
        state.save()
        self.app.start(state)

    def delete_slot(self, slot):
        paths.delete_save(slot)
        self.app.audio.play("demolish", 0.5)
        self.refresh_slots()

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
        elif self.mode == "slots":
            self.draw_slots(surf)
        else:
            self.draw_settings(surf)
        ui.text(surf, f"v{C.VERSION}  //  Windows & Linux  //  pygame-ce", (16, C.SCREEN_H - 24), 12, C.GREY)
        ui.text(surf, "F11 fullscreen", (C.SCREEN_W - 16, C.SCREEN_H - 24), 12, C.GREY, anchor="topright")
        if self.app.settings.get("crt_effect", True):
            self.app.crt.draw(surf, 1 / 60, 0.6)

    def draw_main(self, surf):
        ui = self.app.ui
        x, y, w = 86, 310, 340
        slot = self.continue_slot
        if slot is not None:
            info = self.slots[slot]
            if ui.button(surf, (x, y, w, 50), f"CONTINUE  //  SLOT {slot}", color=C.GOLD, size=18):
                self.load_slot(slot)
            ui.text(surf, f"Cycle {info['cycle']}  |  {fmt_num(info['credits'])} cr  |  "
                          f"{fmt_time(info['play_time'])} on shift", (x + 4, y + 56), 12, C.CRT_DIM)
        else:
            empty = next((sl for sl in paths.SLOTS if self.slots[sl] is None), None)
            if ui.button(surf, (x, y, w, 50), "NEW CONTRACT", color=C.GOLD, size=18):
                if empty is not None:
                    self.new_game(empty)
                else:
                    self.mode = "slots"
            if empty is not None:
                ui.text(surf, f"Starts in slot {empty}", (x + 4, y + 56), 12, C.CRT_DIM)
        y += 84
        used = sum(1 for v in self.slots.values() if v)
        if ui.button(surf, (x, y, w, 46), f"SAVE SLOTS  ({used}/{len(paths.SLOTS)})", size=17,
                     tooltip="Load, start or delete games in three independent slots"):
            self.refresh_slots()
            self.confirm = None
            self.mode = "slots"
        y += 58
        if ui.button(surf, (x, y, w, 46), "SETTINGS", size=17):
            self.mode = "settings"
        y += 58
        if ui.button(surf, (x, y, w, 46), "QUIT", color=C.RED, size=17):
            self.app.quit()

    def draw_slots(self, surf):
        ui = self.app.ui
        x, y, w, h = 86, 284, 640, 104
        ui.text(surf, "SAVE SLOTS  //  each slot is a separate contractor with its own progress", (x, y - 4),
                13, C.CRT_MID, bold=True)
        y += 18
        for slot in paths.SLOTS:
            info = self.slots.get(slot)
            r = pygame.Rect(x, y, w, h)
            last = slot == self.last_slot and info
            pygame.draw.rect(surf, (12, 22, 20) if info else (8, 12, 14), r)
            pygame.draw.rect(surf, C.GOLD if last else C.CRT_DIM, r, 2 if last else 1)
            ui.text(surf, f"SLOT {slot}", (r.x + 14, r.y + 10), 22, C.WHITE if info else C.GREY, bold=True)
            if last:
                ui.text(surf, "LAST PLAYED", (r.x + 16, r.y + 40), 11, C.GOLD, bold=True)
            tx = r.x + 150
            if info is None:
                ui.text(surf, "-- empty --", (tx, r.y + 14), 15, C.GREY)
                ui.text(surf, "Start a fresh contractor here.", (tx, r.y + 38), 12, C.GREY_DIM)
            elif info.get("corrupt"):
                ui.text(surf, "UNREADABLE SAVE FILE", (tx, r.y + 14), 15, C.RED, bold=True)
                ui.text(surf, "Delete it or start a new game in this slot.", (tx, r.y + 38), 12, C.GREY)
            else:
                ui.text(surf, f"Cycle {info['cycle']}  //  {fmt_num(info['credits'])} cr  //  "
                              f"Earth {info['recovery']:.0f}%", (tx, r.y + 12), 15, C.WHITE)
                ui.text(surf, f"Insight {info['insight']}  //  {info['nodes']} nodes  //  {info['logs']} logs  //  "
                              f"{fmt_time(info['play_time'])} on shift", (tx, r.y + 36), 12, C.CRT)
                stamp = ""
                if info.get("saved_at"):
                    try:
                        stamp = "  //  saved " + time.strftime("%Y-%m-%d %H:%M", time.localtime(info["saved_at"]))
                    except (OverflowError, OSError, ValueError, TypeError):
                        stamp = ""
                ui.text(surf, f"Last at {info['planet']}{stamp}", (tx, r.y + 56), 12, C.CRT_DIM)
            bx, by = r.x + 150, r.bottom - 34
            playable = info is not None and not info.get("corrupt")
            if playable:
                if ui.button(surf, (bx, by, 120, 26), "LOAD", color=C.GOLD, size=13):
                    self.load_slot(slot)
                bx += 130
            if info is None:
                if ui.button(surf, (bx, by, 150, 26), "NEW GAME", size=13):
                    self.new_game(slot)
            elif self.confirm == ("new", slot):
                if ui.button(surf, (bx, by, 190, 26), "CONFIRM OVERWRITE", color=C.RED, size=12):
                    self.confirm = None
                    self.new_game(slot)
            elif ui.button(surf, (bx, by, 150, 26), "NEW GAME", size=13, tooltip="Replaces this slot's save"):
                self.confirm = ("new", slot)
            bx += 200
            if info is not None:
                if self.confirm == ("delete", slot):
                    if ui.button(surf, (bx, by, 170, 26), "CONFIRM DELETE", color=C.RED, size=12):
                        self.confirm = None
                        self.delete_slot(slot)
                elif ui.button(surf, (bx, by, 110, 26), "DELETE", color=C.RED, size=13):
                    self.confirm = ("delete", slot)
            y += h + 10
        if ui.button(surf, (x, y + 2, 160, 34), "BACK", size=14):
            self.mode = "main"
            self.confirm = None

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
