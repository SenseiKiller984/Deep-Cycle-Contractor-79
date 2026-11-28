"""Fonts, cached text rendering and procedurally synthesised sound effects.

Everything is generated at runtime so the game ships with zero asset files and
behaves identically on Windows and Linux.
"""

import math
import random
from array import array

import pygame

MONO_FACES = "consolas,dejavusansmono,liberationmono,ubuntumono,menlo,couriernew,monospace"
SANS_FACES = "segoeui,dejavusans,liberationsans,ubuntu,helvetica,arial"


class Fonts:
    def __init__(self):
        self._cache = {}
        self._text_cache = {}

    def get(self, kind: str, size: int, bold: bool = False) -> pygame.font.Font:
        key = (kind, size, bold)
        font = self._cache.get(key)
        if font is None:
            faces = MONO_FACES if kind == "mono" else SANS_FACES
            try:
                font = pygame.font.SysFont(faces, size, bold=bold)
            except Exception:  # pragma: no cover - font subsystem quirks
                font = pygame.font.Font(None, size + 4)
            self._cache[key] = font
        return font

    def mono(self, size: int, bold: bool = False) -> pygame.font.Font:
        return self.get("mono", size, bold)

    def sans(self, size: int, bold: bool = False) -> pygame.font.Font:
        return self.get("sans", size, bold)

    def render(self, font: pygame.font.Font, text: str, color) -> pygame.Surface:
        key = (id(font), text, tuple(color))
        surf = self._text_cache.get(key)
        if surf is None:
            if len(self._text_cache) > 4000:
                self._text_cache.clear()
            surf = font.render(text, True, color)
            self._text_cache[key] = surf
        return surf


# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------

class Audio:
    """Tiny synthesiser. Fails soft: no audio device simply means silence."""

    def __init__(self, settings: dict):
        self.settings = settings
        self.enabled = False
        self.sounds = {}
        self.loops = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512, allowedchanges=0)
            freq, size, channels = pygame.mixer.get_init()
            if size not in (-16, 16):
                return
            self.freq = freq
            self.channels = channels
            pygame.mixer.set_num_channels(24)
            self._build()
            self.enabled = True
        except Exception:
            self.enabled = False

    # -- synthesis helpers ---------------------------------------------------
    def _make(self, samples):
        buf = array("h")
        if self.channels == 2:
            for s in samples:
                v = int(max(-1.0, min(1.0, s)) * 30000)
                buf.append(v)
                buf.append(v)
        else:
            for s in samples:
                buf.append(int(max(-1.0, min(1.0, s)) * 30000))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _tone(self, dur, f0, f1=None, wave="sine", decay=6.0, vol=0.5, attack=0.004):
        n = int(self.freq * dur)
        f1 = f0 if f1 is None else f1
        out = []
        phase = 0.0
        for i in range(n):
            t = i / self.freq
            frac = i / max(1, n - 1)
            f = f0 + (f1 - f0) * frac
            phase += 2 * math.pi * f / self.freq
            if wave == "sine":
                v = math.sin(phase)
            elif wave == "square":
                v = 1.0 if math.sin(phase) >= 0 else -1.0
            else:  # saw
                v = ((phase / (2 * math.pi)) % 1.0) * 2 - 1
            env = math.exp(-decay * t)
            if t < attack:
                env *= t / attack
            out.append(v * env * vol)
        return out

    def _noise(self, dur, decay=6.0, vol=0.5, lowpass=0.3, seed=1, attack=0.002):
        rng = random.Random(seed)
        n = int(self.freq * dur)
        out = []
        last = 0.0
        for i in range(n):
            t = i / self.freq
            last += (rng.uniform(-1, 1) - last) * lowpass
            env = math.exp(-decay * t)
            if t < attack:
                env *= t / attack
            out.append(last * env * vol)
        return out

    @staticmethod
    def _mix(*tracks):
        n = max(len(t) for t in tracks)
        out = [0.0] * n
        for track in tracks:
            for i, v in enumerate(track):
                out[i] += v
        return out

    @staticmethod
    def _concat(*tracks):
        out = []
        for t in tracks:
            out.extend(t)
        return out

    def _build(self):
        f = self.freq
        self.sounds["click"] = self._make(self._tone(0.05, 1400, 900, "square", 60, 0.18))
        self.sounds["hover"] = self._make(self._tone(0.03, 2200, 2000, "sine", 80, 0.08))
        self.sounds["ore"] = self._make(self._concat(
            self._tone(0.06, 880, 880, "sine", 20, 0.35), self._tone(0.12, 1320, 1320, "sine", 18, 0.35)))
        self.sounds["coin"] = self._make(self._concat(
            self._tone(0.07, 660, None, "square", 18, 0.16), self._tone(0.07, 880, None, "square", 18, 0.16),
            self._tone(0.18, 1320, None, "square", 12, 0.16)))
        self.sounds["unlock"] = self._make(self._concat(
            self._tone(0.06, 523, None, "sine", 10, 0.35), self._tone(0.06, 659, None, "sine", 10, 0.35),
            self._tone(0.06, 784, None, "sine", 10, 0.35), self._tone(0.3, 1046, None, "sine", 6, 0.4)))
        self.sounds["keystone"] = self._make(self._mix(
            self._concat(self._tone(0.1, 392, None, "saw", 6, 0.2), self._tone(0.1, 523, None, "saw", 6, 0.2),
                         self._tone(0.6, 784, None, "saw", 3, 0.22)),
            self._tone(0.8, 196, 196, "sine", 2.5, 0.35)))
        self.sounds["alert"] = self._make(self._concat(
            self._tone(0.09, 720, None, "square", 4, 0.18), [0.0] * int(f * 0.05),
            self._tone(0.09, 720, None, "square", 4, 0.18)))
        self.sounds["error"] = self._make(self._tone(0.16, 140, 110, "square", 8, 0.18))
        self.sounds["break"] = self._make(self._mix(
            self._noise(0.14, 22, 0.55, 0.5, seed=3), self._tone(0.12, 150, 70, "sine", 20, 0.4)))
        self.sounds["explode"] = self._make(self._mix(
            self._noise(0.9, 4.5, 0.9, 0.12, seed=5), self._tone(0.7, 70, 35, "sine", 4, 0.6)))
        self.sounds["hurt"] = self._make(self._tone(0.22, 160, 90, "square", 12, 0.25))
        self.sounds["cool"] = self._make(self._noise(0.4, 7, 0.45, 0.9, seed=7, attack=0.02))
        self.sounds["ping"] = self._make(self._mix(
            self._tone(0.7, 1500, 1500, "sine", 5, 0.25), [0.0] * int(f * 0.18) + self._tone(0.5, 1500, 1500, "sine", 7, 0.1)))
        self.sounds["launch"] = self._make(self._mix(
            self._noise(1.2, 1.5, 0.5, 0.08, seed=9, attack=0.3), self._tone(1.2, 60, 220, "saw", 1.8, 0.18)))
        self.sounds["unload"] = self._make(self._concat(
            self._tone(0.08, 300, 260, "square", 10, 0.15), self._tone(0.08, 400, 360, "square", 10, 0.15),
            self._tone(0.14, 520, 500, "square", 10, 0.15)))
        self.sounds["phase"] = self._make(self._tone(0.35, 900, 300, "sine", 5, 0.25))
        self.sounds["anchor"] = self._make(self._mix(
            self._tone(0.25, 90, 60, "square", 10, 0.25), self._noise(0.2, 15, 0.3, 0.3, seed=11)))
        # loops: whole number of cycles so they wrap seamlessly
        self.sounds["drill"] = self._make(self._drill_loop())
        self.sounds["thrust"] = self._make(self._thrust_loop())

    def _drill_loop(self):
        rng = random.Random(21)
        dur = 0.5
        n = int(self.freq * dur)
        out = []
        last = 0.0
        for i in range(n):
            t = i / self.freq
            last += (rng.uniform(-1, 1) - last) * 0.35
            grind = 0.55 + 0.45 * math.sin(2 * math.pi * 24 * t)
            saw = ((t * 96) % 1.0) * 2 - 1
            out.append((last * 0.5 * grind + saw * 0.18) * 0.6)
        return out

    def _thrust_loop(self):
        rng = random.Random(33)
        n = int(self.freq * 0.6)
        out = []
        last = 0.0
        for i in range(n):
            last += (rng.uniform(-1, 1) - last) * 0.07
            out.append(last * 1.6)
        return out

    # -- playback ------------------------------------------------------------
    def _volume(self, vol):
        return max(0.0, min(1.0, vol * self.settings.get("master_volume", 0.7) * self.settings.get("sfx_volume", 0.8)))

    def play(self, name: str, vol: float = 1.0):
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            ch = snd.play()
            if ch is not None:
                ch.set_volume(self._volume(vol))
        except Exception:
            pass

    def loop(self, name: str, on: bool, vol: float = 1.0):
        if not self.enabled:
            return
        ch = self.loops.get(name)
        if on:
            if ch is None or not ch.get_busy():
                snd = self.sounds.get(name)
                if snd is None:
                    return
                try:
                    ch = snd.play(loops=-1)
                except Exception:
                    ch = None
                self.loops[name] = ch
            if ch is not None:
                ch.set_volume(self._volume(vol))
        elif ch is not None:
            ch.stop()
            self.loops[name] = None

    def stop_loops(self):
        for name in list(self.loops):
            self.loop(name, False)
