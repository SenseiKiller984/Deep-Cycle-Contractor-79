"""Application shell: window, main loop, scene stack, autosave and toasts."""

import argparse
import os
import random
import sys
import traceback

import pygame

from . import config as C
from . import paths
from . import sim


def _windows_dpi_awareness():
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def _make_icon():
    icon = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.rect(icon, (232, 150, 40), (4, 8, 24, 14), border_radius=4)
    pygame.draw.rect(icon, (120, 220, 255), (17, 11, 7, 5))
    pygame.draw.rect(icon, (40, 40, 46), (4, 21, 24, 6), border_radius=3)
    pygame.draw.polygon(icon, (170, 176, 190), [(10, 27), (22, 27), (16, 32)])
    return icon


class App:
    def __init__(self, fast=False, fullscreen=None):
        _windows_dpi_awareness()
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.init()
        pygame.key.set_repeat()
        self.settings = paths.load_settings()
        paths.migrate_legacy_save()
        if fullscreen is not None:
            self.settings["fullscreen"] = fullscreen
        self.fast = fast
        flags = pygame.SCALED | pygame.RESIZABLE
        if self.settings.get("fullscreen"):
            flags |= pygame.FULLSCREEN
        try:
            self.screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H), flags, vsync=0 if fast else 1)
        except pygame.error:
            self.screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H), flags)
        pygame.display.set_caption(C.WINDOW_TITLE)
        try:
            pygame.display.set_icon(_make_icon())
        except pygame.error:
            pass
        from .assets import Audio, Fonts
        from .ui import UI, CRTOverlay
        self.fonts = Fonts()
        self.audio = Audio(self.settings)
        self.ui = UI(self)
        self.crt = CRTOverlay((C.SCREEN_W, C.SCREEN_H))
        self.clock = pygame.time.Clock()
        self.state = None
        self.scenes = []
        self._pending = []
        self.keys = set()
        self.terrain_cache = {}
        self.art_cache = {}
        self.glow_cache = {}
        self.autosave_t = 0.0
        self.last_tab = "CONTRACTS"
        self.running = True
        self.frame = 0
        self.time = 0.0
        self.script = None
        from .scenes.title import TitleScene
        self.scenes.append(TitleScene(self))

    # -- scene stack (deferred so scenes can switch from inside draw()) -----------------
    @property
    def scene(self):
        return self.scenes[-1]

    def switch(self, scene):
        self._pending.append(("switch", scene))

    def push(self, scene):
        self._pending.append(("push", scene))

    def pop(self):
        self._pending.append(("pop", None))

    def _apply_pending(self):
        while self._pending:
            op, scene = self._pending.pop(0)
            if op == "switch":
                for s in self.scenes:
                    s.exit()
                self.scenes = [scene]
                scene.enter()
            elif op == "push":
                self.scenes.append(scene)
                scene.enter()
            elif op == "pop" and len(self.scenes) > 1:
                self.scenes.pop().exit()
            self.keys.clear()

    def start(self, state):
        """Begin playing a state (new game, continue, or rebirth)."""
        from .scenes.mining import MiningScene
        from .scenes.terminal import TerminalScene
        self.state = state
        self.settings["last_slot"] = state.slot
        paths.save_settings(self.settings)
        self.terrain_cache.clear()
        sim.fill_board(state)
        if not state.tutorial_seen and state.totals.get("tiles", 0) == 0:
            self.switch(MiningScene(self, "luna"))
        else:
            self.switch(TerminalScene(self))

    # -- input ------------------------------------------------------------------------
    def held(self, *keys):
        return any(k in self.keys for k in keys)

    # -- world caches -------------------------------------------------------------------
    def get_terrain(self, key):
        from .data.planets import PLANET_BY_KEY, universe_of
        from .world.structures import seat_all, unseat
        from .world.terrain import generate
        t = self.terrain_cache.get(key)
        if t is None:
            st = self.state.stats()
            seed = random.randrange(1, 2 ** 30)
            p = PLANET_BY_KEY[key]
            richness = st.ore_richness
            if p.galaxy != "sol":
                richness *= 1 + st["galaxy_richness"]
            if universe_of(key) == "fold":
                richness *= 0.7      # the Second Sky is stingier with its veins
            t = generate(p, seed, richness=richness)
            structs = self.state.planets[key].setdefault("structures", [])
            unseat(structs)
            seat_all(t, structs)
            self.terrain_cache[key] = t
        return t

    def reroll_terrain(self, key):
        self.terrain_cache.pop(key, None)

    def get_tile_art(self, key):
        from .data.planets import PLANET_BY_KEY
        from .world.tiles import TileArt
        art = self.art_cache.get(key)
        if art is None:
            art = TileArt(PLANET_BY_KEY[key])
            self.art_cache[key] = art
        return art

    def get_glow(self, color, radius):
        key = (color, radius)
        g = self.glow_cache.get(key)
        if g is None:
            # additive blending ignores alpha, so bake the falloff into RGB on black
            g = pygame.Surface((radius * 2, radius * 2))
            g.fill((0, 0, 0))
            for r in range(radius, 0, -2):
                k = 0.42 * (1 - r / radius) ** 1.6
                pygame.draw.circle(g, (int(color[0] * k), int(color[1] * k), int(color[2] * k)), (radius, radius), r)
            if len(self.glow_cache) > 400:
                self.glow_cache.clear()
            self.glow_cache[key] = g
        return g

    # -- settings ------------------------------------------------------------------------
    def toggle_fullscreen(self):
        try:
            pygame.display.toggle_fullscreen()
            self.settings["fullscreen"] = not self.settings.get("fullscreen", False)
            paths.save_settings(self.settings)
        except pygame.error:
            pass

    def set_volume(self, v, key="master_volume"):
        self.settings[key] = round(max(0.0, min(1.0, v)), 2)
        paths.save_settings(self.settings)

    def save_game(self):
        if self.state is not None:
            try:
                self.state.save()
            except OSError as exc:
                self.state.notify(f"SAVE FAILED: {exc}", C.RED)

    def quit(self):
        self.running = False

    # -- main loop --------------------------------------------------------------------------
    def run(self, max_frames=None):
        while self.running:
            if self.fast:
                self.clock.tick()
                dt = 1 / 60
            else:
                dt = min(0.05, self.clock.tick(C.FPS) / 1000.0)
            if self.script is not None:
                try:
                    next(self.script)
                except StopIteration:
                    self.script = None
                    self.running = False
            events = pygame.event.get()
            for e in events:
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.KEYDOWN:
                    self.keys.add(e.key)
                    if e.key == pygame.K_F11:
                        self.toggle_fullscreen()
                elif e.type == pygame.KEYUP:
                    self.keys.discard(e.key)
                elif e.type in (getattr(pygame, "WINDOWFOCUSLOST", -1), getattr(pygame, "ACTIVEEVENT", -1)):
                    if e.type != getattr(pygame, "ACTIVEEVENT", -1) or not getattr(e, "gain", 1):
                        self.keys.clear()
            self.ui.begin(events)
            self.time += dt
            if self.state is not None:
                sim.update(self.state, dt)
                self.autosave_t += dt
                if self.autosave_t > 60:
                    self.autosave_t = 0
                    self.save_game()
            scene = self.scene
            if self.audio.music is not None:
                self.audio.music.set_mood(getattr(scene, "music_mood", "terminal"))
            self.audio.update(dt, budget=0.002 if self.fast else 0.004)
            scene.handle(events)
            scene.update(dt)
            scene.draw(self.screen)
            self._draw_toasts(dt)
            self.ui.draw_tooltip(self.screen)
            pygame.display.flip()
            self._apply_pending()
            self.frame += 1
            if max_frames is not None and self.frame >= max_frames:
                self.running = False
        self.save_game()
        self.audio.stop_loops()

    def _draw_toasts(self, dt):
        if self.state is None:
            return
        toasts = self.state.toasts
        margin = getattr(self.scene, "toast_margin", 14)
        y = C.SCREEN_H - 70
        for toast in reversed(toasts):
            if toast.get("sound") and not toast.get("played"):
                toast["played"] = True
                self.audio.play(toast["sound"], 0.7)
            toast["t"] -= dt
            k = max(0.0, min(1.0, toast["t"] / 0.6))
            text = toast["text"]
            max_w = 640
            if self.ui.text_width(text, 14) + 24 > max_w:
                while text and self.ui.text_width(text + "...", 14) + 24 > max_w:
                    text = text[:-1]
                text += "..."
            w = self.ui.text_width(text, 14) + 24
            rect = pygame.Rect(C.SCREEN_W - w - margin, y - 26, w, 26)
            box = pygame.Surface(rect.size, pygame.SRCALPHA)
            box.fill((4, 12, 12, int(220 * k)))
            self.screen.blit(box, rect)
            col = tuple(int(c * k) for c in toast["color"])
            pygame.draw.rect(self.screen, col, rect, 1)
            self.ui.text(self.screen, text, (rect.x + 12, rect.y + 5), 14, col)
            y -= 30
        self.state.toasts = [t for t in toasts if t["t"] > 0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=C.WINDOW_TITLE)
    parser.add_argument("--smoke-test", action="store_true",
                        help="run a scripted headless playthrough of every scene and exit (CI)")
    parser.add_argument("--screenshots", metavar="DIR", help="with --smoke-test: save screenshots to DIR")
    parser.add_argument("--fullscreen", action="store_true", default=None)
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--data-dir", metavar="DIR", help="override the save/settings folder")
    args = parser.parse_args(argv)
    if args.data_dir:
        os.environ["DEEPCYCLE_DATA_DIR"] = args.data_dir
    if args.smoke_test:
        from .smoke import run_smoke
        sys.exit(run_smoke(args.screenshots))
    fullscreen = False if args.windowed else args.fullscreen
    try:
        app = App(fullscreen=fullscreen)
        app.run()
    except Exception:
        crash = paths.data_dir() / "crash.log"
        with open(crash, "w", encoding="utf-8") as fh:
            traceback.print_exc(file=fh)
        traceback.print_exc()
        raise
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
