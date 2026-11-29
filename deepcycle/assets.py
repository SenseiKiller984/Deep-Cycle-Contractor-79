"""Fonts, cached text rendering and the procedural sound engine.

Everything audible is synthesised at runtime (no asset files), so the game behaves the
same on Windows and Linux:

* SFX: essential effects are rendered at start-up; the rest are rendered by background
  *jobs* that run for a few milliseconds per frame so start-up stays fast.
* Music: a generative ambient sequencer (pads, bass drone, plucked arpeggios with echoes,
  sparkles) with a mood per scene and per planet.
* Voice: a small formant synthesiser that "speaks" encrypted audio logs.
"""

import math
import random
import time
from array import array
from collections import OrderedDict, deque

import pygame

MONO_FACES = "consolas,dejavusansmono,liberationmono,ubuntumono,menlo,couriernew,monospace"
SANS_FACES = "segoeui,dejavusans,liberationsans,ubuntu,helvetica,arial"

TAU = 2 * math.pi
TBL_N = 2048
TBL_MASK = TBL_N - 1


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


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def wavetable(harmonics):
    """Single-cycle table from [(harmonic, amplitude)], normalised to +-1."""
    tbl = [sum(a * math.sin(TAU * k * i / TBL_N) for k, a in harmonics) for i in range(TBL_N)]
    peak = max(abs(v) for v in tbl) or 1.0
    return [v / peak for v in tbl]


TABLES = {}


def table(name):
    if name not in TABLES:
        spec = {
            "sine": [(1, 1.0)],
            "pad": [(1, 1.0), (2, 0.35), (3, 0.18), (4, 0.08)],
            "pad_bright": [(1, 1.0), (2, 0.5), (3, 0.33), (4, 0.22), (5, 0.12), (6, 0.08)],
            "bell": [(1, 1.0), (2, 0.0), (3, 0.42), (5, 0.2), (7, 0.08)],
            "square": [(k, 1.0 / k) for k in range(1, 16, 2)],
            "tri": [(k, (1.0 / (k * k)) * (1 if (k // 2) % 2 == 0 else -1)) for k in range(1, 12, 2)],
            "saw": [(k, 1.0 / k) for k in range(1, 14)],
        }[name]
        TABLES[name] = wavetable(spec)
    return TABLES[name]


# ======================================================================================
# Audio
# ======================================================================================
class Audio:
    """Synthesiser + mixer front-end. Fails soft: no audio device simply means silence."""

    N_RESERVED = 6  # 0,1 pads | 2 bass | 3,4 plucks | 5 voice

    def __init__(self, settings: dict):
        self.settings = settings
        self.enabled = False
        self.sounds = {}
        self.loops = {}
        self.jobs = deque()
        self.music = None
        self._drill = (None, None)
        self.voice_ch = None
        self.duck = 1.0
        self._duck_target = 1.0
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512, allowedchanges=0)
            freq, size, channels = pygame.mixer.get_init()
            if size not in (-16, 16):
                return
            self.freq = freq
            self.channels = channels
            pygame.mixer.set_num_channels(30)
            pygame.mixer.set_reserved(self.N_RESERVED)
            self.reserved = [pygame.mixer.Channel(i) for i in range(self.N_RESERVED)]
            self.voice_ch = self.reserved[5]
            self._build()
            self._queue_extended()
            self.music = MusicEngine(self)
            self.enabled = True
        except Exception:
            self.enabled = False

    # -- sound construction -----------------------------------------------------------
    def _to_sound(self, samples, dup=False):
        """Float samples (+-1) -> pygame Sound. ``dup`` upsamples half-rate material x2."""
        mono = array("h", [int(max(-1.0, min(1.0, s)) * 30000) for s in samples])
        if dup:
            d = array("h", [0]) * (len(mono) * 2)
            d[0::2] = mono
            d[1::2] = mono
            mono = d
        if self.channels == 2:
            st = array("h", [0]) * (len(mono) * 2)
            st[0::2] = mono
            st[1::2] = mono
            mono = st
        return pygame.mixer.Sound(buffer=mono.tobytes())

    _make = _to_sound

    def _tone(self, dur, f0, f1=None, wave="sine", decay=6.0, vol=0.5, attack=0.004, rate=None):
        rate = rate or self.freq
        n = int(rate * dur)
        f1 = f0 if f1 is None else f1
        out = []
        phase = 0.0
        tbl = table({"sine": "sine", "square": "square", "saw": "saw", "tri": "tri", "bell": "bell"}[wave])
        for i in range(n):
            t = i / rate
            f = f0 + (f1 - f0) * (i / max(1, n - 1))
            phase += f * TBL_N / rate
            env = math.exp(-decay * t)
            if t < attack:
                env *= t / attack
            out.append(tbl[int(phase) & TBL_MASK] * env * vol)
        return out

    def _noise(self, dur, decay=6.0, vol=0.5, lowpass=0.3, seed=1, attack=0.002, rate=None):
        rate = rate or self.freq
        rng = random.Random(seed)
        n = int(rate * dur)
        out = []
        last = 0.0
        for i in range(n):
            t = i / rate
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

    def _silence(self, dur):
        return [0.0] * int(self.freq * dur)

    def _build(self):
        """Essential effects, rendered synchronously at start-up."""
        f = self.freq
        S = self.sounds
        S["click"] = self._make(self._tone(0.05, 1400, 900, "square", 60, 0.18))
        S["hover"] = self._make(self._tone(0.03, 2200, 2000, "sine", 80, 0.08))
        S["ore"] = self._make(self._concat(self._tone(0.06, 880, None, "sine", 20, 0.35),
                                           self._tone(0.12, 1320, None, "sine", 18, 0.35)))
        S["coin"] = self._make(self._concat(
            self._tone(0.07, 660, None, "square", 18, 0.16), self._tone(0.07, 880, None, "square", 18, 0.16),
            self._tone(0.18, 1320, None, "square", 12, 0.16)))
        S["unlock"] = self._make(self._concat(
            self._tone(0.06, 523, None, "sine", 10, 0.35), self._tone(0.06, 659, None, "sine", 10, 0.35),
            self._tone(0.06, 784, None, "sine", 10, 0.35), self._tone(0.3, 1046, None, "sine", 6, 0.4)))
        S["alert"] = self._make(self._concat(
            self._tone(0.09, 720, None, "square", 4, 0.18), self._silence(0.05),
            self._tone(0.09, 720, None, "square", 4, 0.18)))
        S["error"] = self._make(self._tone(0.16, 140, 110, "square", 8, 0.18))
        S["break"] = self._make(self._mix(self._noise(0.14, 22, 0.55, 0.5, seed=3),
                                          self._tone(0.12, 150, 70, "sine", 20, 0.4)))
        S["explode"] = self._make(self._mix(self._noise(0.9, 4.5, 0.9, 0.12, seed=5),
                                            self._tone(0.7, 70, 35, "sine", 4, 0.6)))
        S["hurt"] = self._make(self._tone(0.22, 160, 90, "square", 12, 0.25))
        S["cool"] = self._make(self._noise(0.4, 7, 0.45, 0.9, seed=7, attack=0.02))
        S["unload"] = self._make(self._concat(
            self._tone(0.08, 300, 260, "square", 10, 0.15), self._tone(0.08, 400, 360, "square", 10, 0.15),
            self._tone(0.14, 520, 500, "square", 10, 0.15)))
        S["anchor"] = self._make(self._mix(self._tone(0.25, 90, 60, "square", 10, 0.25),
                                           self._noise(0.2, 15, 0.3, 0.3, seed=11)))
        S["thrust"] = self._make(self._thrust_loop())
        for i, params in enumerate(DRILL_VARIANTS):
            S[f"drill{i}"] = self._make(self._drill_loop(*params))
        S["drill"] = S["drill1"]
        S["klaxon"] = self._make(self._klaxon(0.55, 620, 840))

    def _queue_extended(self):
        """Less urgent effects are rendered in the background over the first seconds."""
        specs = {
            "keystone": lambda: self._mix(
                self._concat(self._tone(0.1, 392, None, "saw", 6, 0.2), self._tone(0.1, 523, None, "saw", 6, 0.2),
                             self._tone(0.6, 784, None, "saw", 3, 0.22)),
                self._tone(0.8, 196, 196, "sine", 2.5, 0.35)),
            "ping": lambda: self._mix(self._tone(0.7, 1500, 1500, "sine", 5, 0.25),
                                      self._silence(0.18) + self._tone(0.5, 1500, 1500, "sine", 7, 0.1)),
            "launch": lambda: self._mix(self._noise(1.2, 1.5, 0.5, 0.08, seed=9, attack=0.3),
                                        self._tone(1.2, 60, 220, "saw", 1.8, 0.18)),
            "phase": lambda: self._tone(0.35, 900, 300, "sine", 5, 0.25),
            "clank": lambda: self._mix(self._tone(0.25, 1870, 1840, "bell", 14, 0.22),
                                       self._tone(0.2, 2630, 2600, "bell", 18, 0.12),
                                       self._noise(0.05, 60, 0.4, 0.8, seed=13)),
            "klaxon_fast": lambda: self._klaxon(0.18, 760, 1020),
            "gate_up": lambda: self._mix(self._tone(0.7, 180, 520, "tri", 3, 0.3),
                                         self._tone(0.7, 360, 1040, "sine", 4, 0.12)),
            "gate_down": lambda: self._mix(self._tone(0.7, 520, 170, "tri", 3, 0.3),
                                           self._tone(0.7, 1040, 340, "sine", 4, 0.12)),
            "gate_stable": lambda: self._concat(self._tone(0.12, 523, None, "bell", 8, 0.3),
                                                self._tone(0.12, 659, None, "bell", 8, 0.3),
                                                self._tone(0.5, 784, None, "bell", 4, 0.32)),
            "gate_warn": lambda: self._mix(self._concat(self._tone(0.25, 466, 440, "tri", 4, 0.3),
                                                        self._tone(0.5, 392, 330, "tri", 3, 0.3)),
                                           self._noise(0.75, 3, 0.08, 0.1, seed=17)),
            "gate_crit": lambda: self._concat(*[self._concat(self._tone(0.12, 980, 700, "square", 6, 0.2),
                                                             self._silence(0.06)) for _ in range(4)]),
            "gate_hum0": lambda: self._hum(1.0, 55, 0.0, 0.0),
            "gate_hum1": lambda: self._hum(1.0, 55, 3.0, 0.08),
            "gate_hum2": lambda: self._hum(1.0, 52, 7.0, 0.25),
            "lore": lambda: self._mix(
                self._concat(self._tone(0.16, 440, None, "bell", 6, 0.28), self._tone(0.16, 523, None, "bell", 6, 0.28),
                             self._tone(0.16, 659, None, "bell", 6, 0.28), self._tone(0.9, 622, None, "bell", 3, 0.3)),
                self._silence(0.35) + self._tone(0.9, 220, None, "sine", 3, 0.25)),
            "type": lambda: self._mix(self._tone(0.018, 2400, 1800, "square", 120, 0.05),
                                      self._noise(0.012, 200, 0.06, 0.9, seed=19)),
            "decrypt": lambda: self._decrypt_loop(),
            "static": lambda: self._noise(0.35, 6, 0.35, 0.95, seed=23, attack=0.01),
            "build": lambda: self._mix(self._noise(0.35, 9, 0.6, 0.25, seed=29),
                                       self._tone(0.3, 110, 70, "square", 10, 0.3),
                                       self._silence(0.2) + self._tone(0.4, 440, 880, "tri", 5, 0.2)),
            "demolish": lambda: self._mix(self._noise(0.8, 4, 0.7, 0.15, seed=31),
                                          self._tone(0.6, 120, 40, "saw", 4, 0.3)),
            "zap": lambda: self._mix(self._tone(0.08, 1900, 900, "square", 30, 0.08),
                                     self._noise(0.06, 50, 0.12, 0.6, seed=37)),
            "dock": lambda: self._concat(self._tone(0.05, 880, None, "sine", 30, 0.12),
                                         self._tone(0.08, 1175, None, "sine", 20, 0.12)),
            "battery": lambda: self._mix(self._tone(0.3, 140, 280, "saw", 8, 0.12),
                                         self._noise(0.3, 10, 0.12, 0.7, seed=41)),
        }
        for name, fn in specs.items():
            self.jobs.append((self._wrap_sync(fn), self._store(name)))

    def _store(self, name):
        def cb(samples):
            self.sounds[name] = self._to_sound(samples)
        return cb

    @staticmethod
    def _wrap_sync(fn):
        def gen():
            yield
            return fn()
        return gen()

    # -- loop & effect recipes ---------------------------------------------------------
    def _drill_loop(self, grind_hz, saw_hz, noise_lp, metal):
        rng = random.Random(21 + int(saw_hz))
        dur = 0.5
        n = int(self.freq * dur)
        out = []
        last = 0.0
        saw = table("saw")
        bell = table("bell")
        ph = ph2 = 0.0
        inc = saw_hz * TBL_N / self.freq
        inc2 = 1870 * TBL_N / self.freq
        for i in range(n):
            t = i / self.freq
            last += (rng.uniform(-1, 1) - last) * noise_lp
            grind = 0.55 + 0.45 * math.sin(TAU * grind_hz * t)
            ph += inc
            ph2 += inc2
            v = last * 0.5 * grind + saw[int(ph) & TBL_MASK] * 0.18
            if metal:
                v += bell[int(ph2) & TBL_MASK] * metal * (0.5 + 0.5 * math.sin(TAU * 4 * t))
            out.append(v * 0.6)
        return out

    def _thrust_loop(self):
        rng = random.Random(33)
        n = int(self.freq * 0.6)
        out = []
        last = 0.0
        for _ in range(n):
            last += (rng.uniform(-1, 1) - last) * 0.07
            out.append(last * 1.6)
        return out

    def _klaxon(self, half, f_lo, f_hi):
        out = []
        for f in (f_lo, f_hi):
            seg = self._tone(half, f, f * 1.02, "square", 0.6, 0.16, attack=0.02)
            fade = int(len(seg) * 0.08)
            for i in range(fade):
                seg[-1 - i] *= i / fade
            out.extend(seg)
        return out

    def _hum(self, dur, base, wobble, crackle):
        n = int(self.freq * dur)
        rng = random.Random(int(base * 10 + wobble))
        out = []
        sine = table("sine")
        p1 = p2 = 0.0
        i1 = base * TBL_N / self.freq
        i2 = (base * 2 + wobble) * TBL_N / self.freq
        for i in range(n):
            p1 += i1
            p2 += i2
            v = sine[int(p1) & TBL_MASK] * 0.5 + sine[int(p2) & TBL_MASK] * 0.25
            if crackle and rng.random() < crackle * 0.02:
                v += rng.uniform(-0.6, 0.6)
            out.append(v * 0.4)
        return out

    def _decrypt_loop(self):
        rng = random.Random(43)
        out = []
        for _ in range(16):
            f = rng.choice((1200, 1600, 2000, 2400, 900))
            out.extend(self._tone(0.025, f, f, "square", 40, 0.07))
            out.extend(self._silence(0.006))
        return out

    # -- background jobs -----------------------------------------------------------------
    def submit(self, generator, callback, front=False):
        if not self.enabled:
            return
        if front:
            self.jobs.appendleft((generator, callback))
        else:
            self.jobs.append((generator, callback))

    def update(self, dt, budget=0.004):
        if not self.enabled:
            return
        deadline = time.perf_counter() + budget
        while self.jobs and time.perf_counter() < deadline:
            gen, cb = self.jobs[0]
            try:
                next(gen)
            except StopIteration as done:
                self.jobs.popleft()
                if done.value is not None:
                    try:
                        cb(done.value)
                    except Exception:
                        pass
            except Exception:
                self.jobs.popleft()
        self.duck += (self._duck_target - self.duck) * min(1.0, dt * 3)
        voice_on = self.voice_ch is not None and self.voice_ch.get_busy()
        self._duck_target = 0.35 if voice_on else 1.0
        if self.music:
            self.music.update(dt)

    def finish_jobs(self, timeout=30.0):
        """Run every pending job to completion (tests / tools)."""
        end = time.perf_counter() + timeout
        while self.jobs and time.perf_counter() < end:
            self.update(0.0, budget=0.05)

    # -- playback --------------------------------------------------------------------------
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

    def drill(self, variant, vol=0.35):
        """Single drill channel whose loop is swapped when rock hardness changes."""
        if not self.enabled:
            return
        cur, ch = self._drill
        if variant is None:
            if ch is not None:
                ch.stop()
            self._drill = (None, None)
            return
        if variant != cur or ch is None or not ch.get_busy():
            if ch is not None:
                ch.stop()
            snd = self.sounds.get(f"drill{variant}")
            ch = snd.play(loops=-1) if snd else None
            self._drill = (variant, ch)
        if ch is not None:
            ch.set_volume(self._volume(vol))

    def stop_loops(self):
        for name in list(self.loops):
            self.loop(name, False)
        self.drill(None)

    # -- voice -----------------------------------------------------------------------------
    def speak(self, text, speaker, on_ready=None):
        """Render ``text`` with the formant voice in the background; returns a handle."""
        handle = VoiceHandle()
        if not self.enabled:
            handle.failed = True
            return handle

        def done(sound):
            handle.sound = sound
            handle.duration = sound.get_length()
            if on_ready:
                on_ready(handle)

        self.submit(voice_job(self, text, speaker), done, front=True)
        return handle

    def play_voice(self, handle):
        if not self.enabled or handle.sound is None:
            return False
        self.voice_ch.stop()
        self.voice_ch.play(handle.sound)
        self.voice_ch.set_volume(max(0.0, min(1.0, self.settings.get("master_volume", 0.7) * 1.1)))
        handle.started = time.perf_counter()
        return True

    def stop_voice(self):
        if self.enabled and self.voice_ch is not None:
            self.voice_ch.stop()

    def voice_busy(self):
        return bool(self.enabled and self.voice_ch is not None and self.voice_ch.get_busy())


# hardness index -> (grind Hz, saw Hz, noise lowpass, metallic ring)
DRILL_VARIANTS = [
    (34, 150, 0.55, 0.0),   # 0 soil / ice: high, fast and gritty
    (26, 115, 0.40, 0.0),   # 1 rock
    (19, 86, 0.30, 0.0),    # 2 deep rock & dense ore
    (14, 66, 0.22, 0.10),   # 3 very hard exotic ore
    (10, 50, 0.16, 0.30),   # 4 Titanium-V without a percussion head: screeching metal
]


class VoiceHandle:
    def __init__(self):
        self.sound = None
        self.duration = 0.0
        self.started = None
        self.failed = False

    @property
    def ready(self):
        return self.sound is not None

    def progress(self):
        if self.started is None or not self.duration:
            return 0.0
        return max(0.0, min(1.0, (time.perf_counter() - self.started) / self.duration))


# ======================================================================================
# voice synthesis
# ======================================================================================
VOWELS = {"a": (730, 1090), "e": (530, 1840), "i": (300, 2200), "o": (570, 840), "u": (330, 900),
          "y": (400, 1900)}
SPEAKERS = {
    "Contractor 78": {"f0": 104, "jitter": 0.06, "rate": 1.0, "ring": 0.0, "crush": 6},
    "Dr. Ilse Varga": {"f0": 188, "jitter": 0.08, "rate": 1.08, "ring": 0.0, "crush": 7},
    "Earth Command": {"f0": 128, "jitter": 0.02, "rate": 0.95, "ring": 0.0, "crush": 5},
    "SIGNAL-79": {"f0": 92, "jitter": 0.0, "rate": 0.85, "ring": 0.55, "crush": 4},
    "Consortium Broadcast": {"f0": 140, "jitter": 0.04, "rate": 1.1, "ring": 0.0, "crush": 5},
    "Survey Lead Mara Quist": {"f0": 172, "jitter": 0.05, "rate": 1.02, "ring": 0.0, "crush": 6},
    "Contractor 31": {"f0": 114, "jitter": 0.07, "rate": 0.92, "ring": 0.0, "crush": 6},
    "Speaker Ilth": {"f0": 78, "jitter": 0.0, "rate": 0.8, "ring": 0.35, "crush": 5},
}


def _bandpass(fc, q, fs):
    w0 = TAU * fc / fs
    alpha = math.sin(w0) / (2 * q)
    a0 = 1 + alpha
    return alpha / a0, -alpha / a0, -2 * math.cos(w0) / a0, (1 - alpha) / a0


def voice_job(audio, text, speaker, max_seconds=13.0):
    """Generator that renders a robotic, radio-filtered voice for ``text``."""
    prof = SPEAKERS.get(speaker, SPEAKERS["Earth Command"])
    fs = audio.freq // 2
    rng = random.Random(sum(map(ord, text)) % 100000)
    words = [w for w in text.replace("\n", " ").split(" ") if w]
    out = []
    phase = 0.0
    y1a = y2a = x1 = x2 = y1b = y2b = 0.0
    total = 0
    limit = int(max_seconds * fs)
    saw = table("saw")
    for wi, word in enumerate(words):
        letters = [c for c in word.lower() if c.isalpha()]
        vowels = [c for c in letters if c in VOWELS] or ["a"]
        n_syl = max(1, min(4, len(vowels)))
        # consonant burst
        for _ in range(int(fs * 0.018)):
            out.append(rng.uniform(-0.25, 0.25))
        for s in range(n_syl):
            vowel = vowels[s % len(vowels)]
            f1, f2 = VOWELS[vowel]
            k = 1 + rng.uniform(-0.1, 0.1)
            b1, b2, a1, a2 = _bandpass(f1 * k, 5.0, fs)
            c1, c2, d1, d2 = _bandpass(f2 * k, 7.0, fs)
            dur = rng.uniform(0.085, 0.15) / prof["rate"]
            n = int(fs * dur)
            sentence_pos = (wi % 8) / 8
            f0 = prof["f0"] * (1.08 - 0.16 * sentence_pos) * (1 + rng.uniform(-prof["jitter"], prof["jitter"]))
            inc = f0 * TBL_N / fs
            for i in range(n):
                env = math.sin(math.pi * i / n) ** 0.6
                phase += inc
                x = saw[int(phase) & TBL_MASK] * env
                ya = b1 * x + b2 * x2 - a1 * y1a - a2 * y2a
                yb = c1 * x + c2 * x2 - d1 * y1b - d2 * y2b
                x2, x1 = x1, x
                y2a, y1a = y1a, ya
                y2b, y1b = y1b, yb
                out.append(ya * 1.6 + yb * 1.0)
            if len(out) - total > 2048:
                total = len(out)
                yield
        for _ in range(int(fs * rng.uniform(0.03, 0.07))):
            out.append(0.0)
        if len(out) > limit:
            break
    # radio chain: ring-mod, bit-crush, static bed, encryption dropouts
    ring_f = 31.0
    levels = 2 ** prof["crush"]
    dropout = 0
    for i in range(len(out)):
        v = out[i]
        if prof["ring"]:
            v *= (1 - prof["ring"]) + prof["ring"] * math.sin(TAU * ring_f * i / fs)
        v = round(v * levels) / levels
        v += rng.uniform(-0.035, 0.035)
        if dropout > 0:
            dropout -= 1
            v = rng.uniform(-0.3, 0.3)
        elif rng.random() < 0.00025:
            dropout = int(fs * rng.uniform(0.03, 0.09))
        out[i] = v * 0.7
        if i % 8192 == 0:
            yield
    tail = int(fs * 0.25)
    for i in range(tail):
        out.append(rng.uniform(-0.05, 0.05) * (1 - i / tail))
    yield
    return audio._to_sound(out, dup=True)


# ======================================================================================
# generative ambient music
# ======================================================================================
MINOR = [0, 2, 3, 5, 7, 8, 10]
DORIAN = [0, 2, 3, 5, 7, 9, 10]
PHRYGIAN = [0, 1, 3, 5, 7, 8, 10]
LYDIAN = [0, 2, 4, 6, 7, 9, 11]

PROGS = {
    "minor": [[0, 7, 15, 14], [-4, 3, 8, 12], [3, 10, 14, 19], [-2, 5, 10, 14]],      # i  VI  III  VII
    "dorian": [[0, 7, 10, 15], [5, 9, 12, 17], [-2, 5, 9, 14], [3, 10, 14, 19]],      # i  IV  VII  III
    "phrygian": [[0, 7, 12, 15], [1, 8, 13, 17], [-2, 5, 10, 15], [0, 3, 7, 13]],     # i  bII  vii  i(b9)
    "lydian": [[0, 7, 11, 16], [2, 9, 14, 18], [-1, 6, 11, 16], [-3, 4, 9, 14]],      # I  II  vii  vi
}

MOODS = {
    "title":     dict(root=45, scale=MINOR, prog="minor", bar=9.0, density=0.20, pluck="bell", pad="pad", sparkle=0.6, pad_vol=0.55),
    "terminal":  dict(root=48, scale=DORIAN, prog="dorian", bar=7.0, density=0.30, pluck="square", pad="pad", sparkle=0.25, pad_vol=0.40),
    "cosmos":    dict(root=50, scale=LYDIAN, prog="lydian", bar=10.0, density=0.16, pluck="bell", pad="pad_bright", sparkle=0.8, pad_vol=0.55),
    "luna":      dict(root=45, scale=MINOR, prog="minor", bar=10.0, density=0.14, pluck="tri", pad="pad", sparkle=0.35, pad_vol=0.50),
    "mars":      dict(root=50, scale=DORIAN, prog="dorian", bar=9.0, density=0.18, pluck="tri", pad="pad", sparkle=0.25, pad_vol=0.50),
    "belt":      dict(root=52, scale=LYDIAN, prog="lydian", bar=11.0, density=0.12, pluck="bell", pad="pad_bright", sparkle=0.6, pad_vol=0.45),
    "europa":    dict(root=42, scale=MINOR, prog="minor", bar=12.0, density=0.10, pluck="bell", pad="pad", sparkle=0.5, pad_vol=0.55),
    "io":        dict(root=48, scale=PHRYGIAN, prog="phrygian", bar=8.0, density=0.22, pluck="square", pad="pad", sparkle=0.15, pad_vol=0.50),
    "xeno7":     dict(root=43, scale=LYDIAN, prog="lydian", bar=10.0, density=0.20, pluck="bell", pad="pad_bright", sparkle=0.7, pad_vol=0.50),
    "magnetar":  dict(root=40, scale=PHRYGIAN, prog="phrygian", bar=12.0, density=0.12, pluck="saw", pad="pad", sparkle=0.1, pad_vol=0.60),
    # the outer Prime galaxies
    "andromeda": dict(root=49, scale=LYDIAN, prog="lydian", bar=9.0, density=0.24, pluck="bell", pad="pad_bright", sparkle=0.8, pad_vol=0.45),
    "cygnus":    dict(root=46, scale=DORIAN, prog="dorian", bar=10.0, density=0.20, pluck="tri", pad="pad", sparkle=0.4, pad_vol=0.55),
    "magellan":  dict(root=41, scale=MINOR, prog="minor", bar=13.0, density=0.10, pluck="sine", pad="pad", sparkle=0.5, pad_vol=0.55),
    # the Second Sky
    "aurelian":  dict(root=50, scale=LYDIAN, prog="lydian", bar=8.0, density=0.26, pluck="bell", pad="pad_bright", sparkle=0.7, pad_vol=0.50),
    "umbral":    dict(root=39, scale=PHRYGIAN, prog="phrygian", bar=14.0, density=0.08, pluck="sine", pad="pad", sparkle=0.3, pad_vol=0.60),
    "ember":     dict(root=45, scale=PHRYGIAN, prog="phrygian", bar=8.0, density=0.22, pluck="square", pad="pad", sparkle=0.2, pad_vol=0.50),
    "crown":     dict(root=42, scale=MINOR, prog="minor", bar=11.0, density=0.14, pluck="saw", pad="pad_bright", sparkle=0.4, pad_vol=0.55),
}

PAD_LOOP = 2.0   # seconds; every partial gets a whole number of cycles so loops are seamless


class MusicEngine:
    MAX_CACHED = 4

    def __init__(self, audio):
        self.a = audio
        self.ch = audio.reserved
        self.cache = OrderedDict()   # mood -> {"pads": {i: Sound}, "bass": Sound, "plucks": {semi: Sound}}
        self.rendering = set()
        self.mood = None
        self.pending = None
        self.gain = [0.0] * 5
        self.target = [0.0] * 5
        self.base = [0.0] * 5
        self.chord = -1
        self.active_pad = 0
        self.t = 0.0
        self.next_step = 0.0
        self.step = 0
        self.echoes = []
        self.rng = random.Random(79)
        self.depth = 0.0
        self.tension = 0.0
        self.playing = False

    # -- public -----------------------------------------------------------------------
    def set_mood(self, mood):
        if mood not in MOODS:
            mood = "terminal"
        if mood == self.mood and self.pending is None:
            return
        if mood == self.pending:
            return
        self.pending = mood
        self._ensure_render(mood)
        self.target = [0.0] * 5

    def set_depth(self, depth_frac):
        self.depth = max(0.0, min(1.0, depth_frac))

    def set_tension(self, tension):
        self.tension = max(0.0, min(1.0, tension))

    def is_ready(self, mood):
        data = self.cache.get(mood)
        return bool(data and data["pads"])

    # -- rendering ------------------------------------------------------------------------
    def _ensure_render(self, mood):
        if mood in self.cache or mood in self.rendering:
            if mood in self.cache:
                self.cache.move_to_end(mood)
            return
        self.rendering.add(mood)
        p = MOODS[mood]
        data = {"pads": {}, "bass": None, "plucks": {}}
        self.cache[mood] = data
        while len(self.cache) > self.MAX_CACHED:
            old, _ = self.cache.popitem(last=False)
            if old in (self.mood, self.pending):
                self.cache[old] = _
                break
        prog = PROGS[p["prog"]]
        root = p["root"]

        def put_pad(i):
            return lambda snd: data["pads"].__setitem__(i, snd)

        self.a.submit(self._pad_job(prog[0], root, p["pad"], p["pad_vol"]), put_pad(0))
        self.a.submit(self._pad_job([-12, -12.0001], root, "sine", 0.8),
                      lambda snd: data.__setitem__("bass", snd))
        for semi in self._pluck_notes(p):
            self.a.submit(self._pluck_job(root + semi, p["pluck"]),
                          (lambda s: (lambda snd: data["plucks"].__setitem__(s, snd)))(semi))
        for i in range(1, len(prog)):
            self.a.submit(self._pad_job(prog[i], root, p["pad"], p["pad_vol"]), put_pad(i))
        self.a.submit(self._done_job(), lambda _: self.rendering.discard(mood))

    @staticmethod
    def _pluck_notes(p):
        notes = []
        for octave in (12, 24):
            for deg in p["scale"]:
                notes.append(octave + deg)
        notes.append(36)
        return notes

    @staticmethod
    def _done_job():
        yield
        return True

    def _pad_job(self, semis, root, wave, vol):
        fs = self.a.freq // 2
        n = int(fs * PAD_LOOP)
        out = [0.0] * n
        tbl = table(wave)
        rng = random.Random(root * 31 + int(sum(semis)))
        voices = 0
        for semi in semis:
            f = round(midi_hz(root + semi) * PAD_LOOP) / PAD_LOOP
            for det in ((0.0, 1.0 / PAD_LOOP) if wave != "sine" else (0.0,)):
                inc = (f + det) * TBL_N / fs
                ph = rng.random() * TBL_N
                for i in range(n):
                    out[i] += tbl[int(ph) & TBL_MASK]
                    ph += inc
                voices += 1
                yield
        g = vol / max(1, voices) * 1.6
        for i in range(n):
            out[i] *= g * (0.82 + 0.18 * math.sin(TAU * i / n))
        yield
        return self.a._to_sound(out, dup=True)

    def _pluck_job(self, midi, wave):
        fs = self.a.freq // 2
        dur = 1.1
        n = int(fs * dur)
        tbl = table(wave)
        f = midi_hz(midi)
        inc = f * TBL_N / fs
        ph = 0.0
        out = []
        decay = 4.2 if wave != "bell" else 3.0
        for i in range(n):
            t = i / fs
            env = math.exp(-decay * t) * min(1.0, t / 0.008)
            out.append(tbl[int(ph) & TBL_MASK] * env * 0.5)
            ph += inc
        yield
        return self.a._to_sound(out, dup=True)

    # -- sequencing -----------------------------------------------------------------------
    def _music_level(self):
        s = self.a.settings
        return s.get("master_volume", 0.7) * s.get("music_volume", 0.5) * self.a.duck

    def _start(self, mood):
        self.mood = mood
        self.pending = None
        self.chord = -1
        self.t = 0.0
        self.next_step = 0.0
        self.step = 0
        self.echoes = []
        for c in self.ch[:5]:
            c.stop()
        self.gain = [0.0] * 5
        self.target = [0.0] * 5
        self.playing = False

    def update(self, dt):
        # handle mood switch: fade out, then restart
        if self.pending is not None:
            if max(self.gain) < 0.02 and self.is_ready(self.pending):
                self._start(self.pending)
        if self.mood is not None and self.pending is None and self.is_ready(self.mood):
            data = self.cache.get(self.mood)
            self._sequence(dt, data)
        level = self._music_level()
        for i in range(3):
            self.gain[i] += (self.target[i] - self.gain[i]) * min(1.0, dt * 0.9)
            if self.ch[i].get_busy():
                self.ch[i].set_volume(max(0.0, min(1.0, self.gain[i] * level)))
            elif self.gain[i] < 0.01 and self.target[i] == 0:
                self.gain[i] = 0.0
        for i in (3, 4):
            self.gain[i] = self.target[i]

    def _sequence(self, dt, data):
        p = MOODS[self.mood]
        if not self.playing:
            self.playing = True
            self._next_chord(data)
        bass = data.get("bass")
        if bass is not None and not self.ch[2].get_busy():
            self.ch[2].play(bass, loops=-1)
            self.ch[2].set_volume(0.0)
            self.gain[2] = 0.0
        self.target[2] = 0.35 * (1 + 0.3 * self.depth)
        self.t += dt
        step_len = p["bar"] / 16.0
        while self.t >= self.next_step:
            self.next_step += step_len
            self.step += 1
            if self.step % 16 == 0:
                self._next_chord(data)
            density = p["density"] * (1 - 0.6 * self.depth) * (1 - 0.7 * self.tension)
            if self.step % 2 == 0 and self.rng.random() < density:
                self._pluck(data, p, 1.0)
            if self.step % 16 == 8 and self.rng.random() < p["sparkle"] * 0.5:
                self._pluck(data, p, 0.55, high=True)
        due = [e for e in self.echoes if e[0] <= self.t]
        if due:
            self.echoes = [e for e in self.echoes if e[0] > self.t]
            for _, snd, vol in due:
                self._play_pluck(snd, vol)

    def _next_chord(self, data):
        pads = data["pads"]
        if not pads:
            return
        order = sorted(pads)
        self.chord = order[(order.index(self.chord) + 1) % len(order)] if self.chord in order else order[0]
        snd = pads[self.chord]
        old, new = self.active_pad, 1 - self.active_pad
        self.ch[new].play(snd, loops=-1)
        self.ch[new].set_volume(0.0)
        self.gain[new] = 0.0
        self.target[new] = 1.0
        self.target[old] = 0.0
        self.active_pad = new

    def _pluck(self, data, p, vol, high=False):
        plucks = data["plucks"]
        if not plucks:
            return
        chord = PROGS[p["prog"]][self.chord] if self.chord >= 0 else [0]
        tones = {(c % 12) for c in chord}
        cands = [s for s in plucks if (s % 12) in tones] or list(plucks)
        if high:
            cands = [s for s in cands if s >= 24] or cands
        semi = self.rng.choice(cands)
        snd = plucks[semi]
        v = vol * self.rng.uniform(0.35, 0.6)
        self._play_pluck(snd, v)
        step_len = p["bar"] / 16.0
        self.echoes.append((self.t + step_len * 3, snd, v * 0.45))
        self.echoes.append((self.t + step_len * 6, snd, v * 0.2))

    def _play_pluck(self, snd, vol):
        ch = self.ch[3] if not self.ch[3].get_busy() else self.ch[4]
        ch.play(snd)
        ch.set_volume(max(0.0, min(1.0, vol * 0.55 * self._music_level())))
