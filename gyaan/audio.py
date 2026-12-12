"""Audio: Kokoro TTS voices, procedural music, sound effects, mixing.  All free/offline."""
import hashlib
import os
import wave

import numpy as np

SR = 24000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models")
CACHE = os.path.join(ROOT, "cache", "tts")
_KOKORO = None


# ============================================================================ TTS
def kokoro():
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro
        m = os.path.join(MODELS, "kokoro-v1.0.onnx")
        v = os.path.join(MODELS, "voices-v1.0.bin")
        if not (os.path.exists(m) and os.path.exists(v)):
            raise RuntimeError("Voice model missing. Run:  python setup.py   (downloads the free Kokoro voice model)")
        _KOKORO = Kokoro(m, v)
    return _KOKORO


def voices():
    try:
        return sorted(kokoro().get_voices())
    except Exception:
        return ["af_bella", "af_nicole", "af_sky", "am_michael", "am_fenrir", "am_puck", "am_onyx", "am_echo",
                "bm_george", "bf_emma", "hf_alpha", "hf_beta", "hm_omega", "hm_psi"]


def tts(text, voice, lang="en-us", speed=1.0, tone=""):
    """Returns float32 mono at SR.  Cached on disk by content hash."""
    if voice.startswith("h") and lang == "en-us":
        lang = "hi"
    sp = speed * (1.12 if any(k in tone for k in ("shout", "yell", "panic", "scream", "fast")) else
                  0.9 if any(k in tone for k in ("whisper", "quiet", "slow", "sad")) else 1.0)
    key = hashlib.sha1(("%s|%s|%s|%.3f" % (text, voice, lang, sp)).encode()).hexdigest()[:20]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, key + ".npy")
    if os.path.exists(path):
        return np.load(path)
    samples, sr = kokoro().create(text, voice=voice, speed=sp, lang=lang)
    x = np.asarray(samples, dtype=np.float32)
    if sr != SR:
        idx = np.linspace(0, len(x) - 1, int(len(x) * SR / sr))
        x = np.interp(idx, np.arange(len(x)), x).astype(np.float32)
    # trim silence
    nz = np.where(np.abs(x) > 0.01)[0]
    if len(nz):
        x = x[max(0, nz[0] - 600): nz[-1] + 1200]
    if "whisper" in tone:
        x *= 0.6
    pk = np.abs(x).max() + 1e-6
    x = x / pk * 0.9
    np.save(path, x)
    return x


def speed_change(x, factor):
    """Simple tempo change by resampling (factor < 1 = slower).  Small changes only (0.9-1.1)."""
    if abs(factor - 1.0) < 1e-3:
        return x
    idx = np.arange(0, len(x) - 1, factor)
    return np.interp(idx, np.arange(len(x)), x).astype(np.float32)


# ============================================================================ synthesis helpers
def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(n, a=0.005, r=0.1):
    e = np.ones(n, np.float32)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _noise(n, rng):
    return rng.standard_normal(n).astype(np.float32)


def _lp(x, a):
    """one-pole low-pass, a in (0,1): smaller = darker."""
    from scipy.signal import lfilter
    return lfilter([a], [1, -(1 - a)], x).astype(np.float32)


def _hp(x, a):
    return (x - _lp(x, a)).astype(np.float32)


def notify(rng=None):
    """Phone message notification: short buzz + bright two-note chime (original sound)."""
    rng = rng or np.random.default_rng(3)
    t = _t(1.1)
    out = np.zeros(len(t), np.float32)
    # vibration buzz (two pulses)
    for st in (0.0, 0.16):
        k = int(st * SR)
        tb = _t(0.11)
        b = (np.sin(2 * np.pi * 175 * tb) * 0.6 + _lp(_noise(len(tb), rng), 0.3) * 0.5) * _env(len(tb), 0.005, 0.03)
        out[k:k + len(b)] += b * 0.5
    # chime: marimba-like notes (fundamental + 4x partial), E6 then B6
    for st, f in ((0.30, 1318.5), (0.44, 1975.5)):
        k = int(st * SR)
        tn = _t(0.6)
        v = (np.sin(2 * np.pi * f * tn) + 0.35 * np.sin(2 * np.pi * f * 3.9 * tn) * np.exp(-tn * 30)) * np.exp(-tn * 8)
        out[k:k + len(v)] += v[: len(out) - k] * 0.55
    return out


def ui_sound(name, rng):
    """Light, friendly sounds for explainer videos."""
    if name == "pop":
        t = _t(0.14)
        f = 520 + 900 * np.exp(-t * 40)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)
        return (x * 0.45).astype(np.float32)
    if name == "sparkle":
        out = np.zeros(int(0.9 * SR), np.float32)
        for i, f in enumerate((1568, 1976, 2349, 3136)):
            k = int(i * 0.07 * SR)
            tt = _t(0.6)
            v = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 7) * 0.22
            out[k:k + len(v)] += v[: len(out) - k]
        return out
    if name == "tap":
        t = _t(0.09)
        x = _lp(_noise(len(t), rng), 0.2) * np.exp(-t * 60) * 1.5 + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 50)
        return (x * 0.4).astype(np.float32)
    if name == "scratch":
        t = _t(0.45)
        x = _hp(_noise(len(t), rng), 0.35) * (0.6 + 0.4 * np.sin(2 * np.pi * 18 * t)) * _env(len(t), 0.02, 0.15)
        return (x * 0.16).astype(np.float32)
    if name == "boing":
        t = _t(0.5)
        f = 180 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
        return (x * 0.35).astype(np.float32)
    if name == "swoosh":
        t = _t(0.45)
        x = _lp(_noise(len(t), rng), 0.12) * np.sin(np.pi * t / 0.45) ** 2 * 2.0
        return (x * 0.35).astype(np.float32)
    return None


def sfx(name, rng=None, dur=None):
    rng = rng or np.random.default_rng(1)
    u = ui_sound(name, rng)
    if u is not None:
        return u
    n = name.split()[0].lower().rstrip("s") if name else ""
    if n in ("notify", "notification", "message", "text"):
        return notify(rng)
    if n in ("ding", "phone", "chime", "vibrate", "ring"):
        t = _t(0.7)
        if n == "vibrate":
            x = np.sin(2 * np.pi * 160 * t) * (np.sin(2 * np.pi * 9 * t) > 0) * 0.5
            return (x * _env(len(t), 0.01, 0.1)).astype(np.float32)
        x = (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 1975 * t)) * np.exp(-t * 7)
        x2 = np.zeros_like(x)
        k = int(0.12 * SR)
        x2[k:] = (np.sin(2 * np.pi * 1760 * t[:-k]) * np.exp(-t[:-k] * 7))
        y = 0.35 * (x + x2)
        if n == "ring":
            y = np.tile(y, 3)
        return y.astype(np.float32)
    if n == "siren":
        t = _t(dur or 6.0)
        f = 700 + 350 * np.sin(2 * np.pi * 0.35 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = 0.25 * np.sign(np.sin(ph)) * 0.3 + 0.2 * np.sin(ph)
        return (_lp(x, 0.25) * _env(len(t), 1.0, 1.5) * 0.6).astype(np.float32)
    if n in ("explosion", "boom", "rumble", "thunder"):
        d = 3.5
        t = _t(d)
        x = _lp(_noise(len(t), rng), 0.02) * 9 * np.exp(-t * (1.3 if n != "rumble" else 0.6))
        x += 0.6 * np.sin(2 * np.pi * 42 * t) * np.exp(-t * 2.2)
        x[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
        return np.tanh(x * 1.4).astype(np.float32) * 0.9
    if n in ("gunshot", "gunshots"):
        out = np.zeros(int(2.4 * SR), np.float32)
        shots = [0.0] if n == "gunshot" else [0.0, 0.32, 0.55, 1.1, 1.3]
        for s in shots:
            t = _t(0.9)
            x = _noise(len(t), rng) * np.exp(-t * 22) + _lp(_noise(len(t), rng), 0.05) * 3 * np.exp(-t * 6)
            k = int(s * SR)
            out[k:k + len(x)] += np.tanh(x)[: len(out) - k] * 0.7
        return out
    if n == "heartbeat":
        out = np.zeros(int(4 * SR), np.float32)
        for b in np.arange(0, 4, 0.75):
            for off, amp in ((0, 1.0), (0.17, 0.7)):
                t = _t(0.18)
                x = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 25) * amp
                k = int((b + off) * SR)
                out[k:k + len(x)] += x[: len(out) - k]
        return out * 0.9
    if n == "helicopter":
        t = _t(dur or 6)
        chop = (np.sin(2 * np.pi * 11 * t) > 0.6).astype(np.float32)
        x = _lp(_noise(len(t), rng), 0.08) * 3 * chop
        return (x * _env(len(t), 1.5, 1.5) * 0.5).astype(np.float32)
    if n in ("horn",):
        t = _t(0.9)
        x = np.sign(np.sin(2 * np.pi * 415 * t)) + np.sign(np.sin(2 * np.pi * 523 * t))
        return (_lp(x, 0.3) * 0.18 * _env(len(t), 0.02, 0.08)).astype(np.float32)
    if n == "alarm":
        t = _t(dur or 4)
        x = np.sin(2 * np.pi * (880 + 220 * (np.sin(2 * np.pi * 2 * t) > 0)) * t)
        return (x * 0.18 * _env(len(t), 0.05, 0.3)).astype(np.float32)
    if n in ("knock", "door"):
        out = np.zeros(int(1.4 * SR), np.float32)
        hits = [0, 0.22, 0.44] if n == "knock" else [0]
        for h in hits:
            t = _t(0.25)
            x = _lp(_noise(len(t), rng), 0.12) * 4 * np.exp(-t * (30 if n == "knock" else 12))
            x += np.sin(2 * np.pi * (110 if n == "knock" else 70) * t) * np.exp(-t * 20)
            k = int(h * SR)
            out[k:k + len(x)] += x
        return np.tanh(out).astype(np.float32) * 0.8
    if n == "glass":
        t = _t(1.5)
        x = _hp(_noise(len(t), rng), 0.3) * np.exp(-t * 6)
        for f in (2400, 3100, 4200, 5300):
            x += 0.3 * np.sin(2 * np.pi * f * t + rng.random() * 6) * np.exp(-t * rng.uniform(4, 9))
        return (x * 0.35).astype(np.float32)
    if n == "scream":
        t = _t(1.6)
        f = 820 + 160 * np.sin(2 * np.pi * 5.5 * t) - 200 * t
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * _noise(len(t), rng)
        return (_lp(x, 0.35) * 0.25 * _env(len(t), 0.05, 0.5)).astype(np.float32)
    if n in ("bus", "engine"):
        t = _t(dur or 6)
        x = _lp(_noise(len(t), rng), 0.01) * 6 + 0.3 * np.sin(2 * np.pi * 38 * t)
        return (x * 0.35 * _env(len(t), 0.8, 0.8)).astype(np.float32)
    if n == "brake":
        t = _t(1.6)
        x = np.sin(2 * np.pi * (2600 - 300 * t) * t) * 0.2 + _hp(_noise(len(t), rng), 0.4) * 0.15
        return (x * _env(len(t), 0.05, 0.4) * 0.6).astype(np.float32)
    if n == "whoosh":
        t = _t(0.6)
        x = _lp(_noise(len(t), rng), 0.08) * np.sin(np.pi * t / 0.6) ** 2 * 2.5
        return (x * 0.5).astype(np.float32)
    if n in ("radio", "static"):
        t = _t(dur or 1.5)
        x = _hp(_noise(len(t), rng), 0.5) * (0.5 + 0.5 * (np.sin(2 * np.pi * 3 * t) > 0))
        return (x * 0.12 * _env(len(t), 0.02, 0.1)).astype(np.float32)
    if n == "tick":
        t = _t(0.08)
        return (np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 90) * 0.4).astype(np.float32)
    if n == "announcement":
        t = _t(1.6)
        x = np.zeros_like(t)
        for i, f in enumerate((659, 523, 392)):
            k = int(i * 0.45 * SR)
            tt = t[: len(t) - k]
            x[k:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3)
        return (x * 0.22).astype(np.float32)
    if n == "wind":
        t = _t(dur or 6)
        x = _lp(_noise(len(t), rng), 0.02) * 4 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t))
        return (x * 0.25 * _env(len(t), 1, 1)).astype(np.float32)
    if n == "crowd":
        return ambience("crowd", dur or 5, rng)
    if n == "bird":
        return ambience("birds", dur or 4, rng)
    if n == "traffic":
        return ambience("traffic", dur or 5, rng)
    if n == "footstep":
        return step(rng, run=False)
    return np.zeros(int(0.1 * SR), np.float32)


def step(rng, run=False, soft=True):
    """A soft, varied footstep (scuff + low thud).  Every step is different so it never sounds like a stamp."""
    d = rng.uniform(0.09, 0.15)
    t = _t(d)
    dark = rng.uniform(0.04, 0.09) if soft else 0.2
    x = _lp(_noise(len(t), rng), dark) * np.exp(-t * rng.uniform(35, 60)) * 1.6
    x += np.sin(2 * np.pi * rng.uniform(60, 90) * t) * np.exp(-t * 45) * 0.35
    a = int(0.006 * SR)
    x[:a] *= np.linspace(0, 1, a)
    return (x * rng.uniform(0.6, 1.0) * (0.32 if run else 0.22)).astype(np.float32)


def ambience(kind, dur, rng):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "crowd":
        x = _lp(_noise(n, rng), 0.06) * 2.2
        x *= 0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * t + rng.random() * 6)
        babble = np.zeros(n, np.float32)
        for _ in range(int(dur * 3)):
            k = rng.integers(0, max(1, n - SR))
            L = int(rng.uniform(0.2, 0.6) * SR)
            f = rng.uniform(140, 260)
            tt = np.arange(L) / SR
            v = np.sin(2 * np.pi * f * tt + 3 * np.sin(2 * np.pi * 5 * tt)) * np.sin(np.pi * tt / tt[-1]) * 0.1
            babble[k:k + L] += v[: n - k]
        return (_lp(x + babble, 0.2) * 0.22).astype(np.float32)
    if kind == "crickets":
        out = np.zeros(n, np.float32)
        for _ in range(3):
            f = rng.uniform(4200, 5200)
            rate = rng.uniform(14, 20)
            tt = np.arange(n) / SR
            gate = (np.sin(2 * np.pi * rate * tt + rng.random() * 6) > 0.3) * (np.sin(2 * np.pi * 0.6 * tt + rng.random() * 6) > -0.2)
            out += np.sin(2 * np.pi * f * tt) * gate * 0.025
        return (out + _lp(_noise(n, rng), 0.004) * 0.15).astype(np.float32)
    if kind == "crackle":
        out = _lp(_noise(n, rng), 0.02) * 0.6
        for _ in range(int(dur * 9)):
            k = int(rng.integers(0, max(1, n - 400)))
            L = int(rng.integers(40, 300))
            out[k:k + L] += _hp(_noise(L, rng), 0.5) * rng.uniform(0.2, 0.7) * np.exp(-np.arange(L) / (L / 3))
        return (out * 0.25).astype(np.float32)
    if kind == "birds":
        out = np.zeros(n, np.float32)
        for _ in range(int(dur * 1.6)):
            k = int(rng.integers(0, max(1, n - SR)))
            f0 = rng.uniform(2800, 4200)
            for j in range(int(rng.integers(2, 5))):
                L = int(0.07 * SR)
                tt = np.arange(L) / SR
                f = f0 + 900 * np.sin(np.pi * tt / tt[-1]) * rng.choice([-1, 1])
                v = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) * 0.08
                s = k + j * int(0.1 * SR)
                out[s:s + L] += v[: max(0, n - s)]
        return out + ambience("city", dur, rng) * 0.5
    if kind == "traffic":
        x = ambience("city", dur, rng) * 1.6
        for _ in range(int(dur / 6)):
            k = int(rng.integers(0, max(1, n - SR)))
            h = sfx("horn", rng) * 0.35
            x[k:k + len(h)] += h[: n - k]
        return x
    if kind == "city":
        x = _lp(_noise(n, rng), 0.01) * 5
        return (x * 0.12).astype(np.float32)
    if kind == "room":
        return (_lp(_noise(n, rng), 0.004) * 4 * 0.05).astype(np.float32)
    if kind == "bus":
        return sfx("bus", rng, dur) * 0.9
    if kind == "wind":
        return sfx("wind", rng, dur)
    return np.zeros(n, np.float32)


# ============================================================================ music
def music(style, dur, rng=None, bpm=None):
    rng = rng or np.random.default_rng(7)
    style = (style or "tense").lower()
    n = int(dur * SR)
    if style in ("none", "off", "no"):
        return np.zeros(n, np.float32)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    if style in ("curious", "explainer", "learn"):
        # playful plucked arpeggio (pizzicato-like) over a soft pad, ~100 bpm
        beat = 0.6
        prog = [(60, 64, 67, 72), (57, 60, 64, 69), (53, 57, 60, 65), (55, 59, 62, 67)]
        for i, k in enumerate(np.arange(0, dur, beat / 2)):
            chord = prog[int(k // (beat * 4)) % len(prog)]
            m = chord[i % 4] + (12 if i % 8 in (5, 6) else 0)
            f = 440 * 2 ** ((m - 69) / 12)
            s0 = int(k * SR)
            tt = np.arange(min(int(0.5 * SR), n - s0)) / SR
            v = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 9) * 0.16
            out[s0:s0 + len(tt)] += v
        for i, k in enumerate(np.arange(0, dur, beat * 4)):
            chord = prog[i % len(prog)]
            s0 = int(k * SR)
            tt = np.arange(min(int(beat * 4.2 * SR), n - s0)) / SR
            for m in chord[:3]:
                f = 440 * 2 ** ((m - 12 - 69) / 12)
                out[s0:s0 + len(tt)] += np.sin(2 * np.pi * f * tt) * 0.05 * np.minimum(1, tt * 4) * np.exp(-tt * 0.5)
            kk = np.arange(min(int(0.2 * SR), n - s0)) / SR
            out[s0:s0 + len(kk)] += np.sin(2 * np.pi * (50 + 60 * np.exp(-kk * 30)) * kk) * np.exp(-kk * 18) * 0.25
        for k in np.arange(beat / 2, dur, beat):
            s0 = int(k * SR)
            L = min(int(0.05 * SR), n - s0)
            if L > 0:
                out[s0:s0 + L] += _hp(_noise(L, rng), 0.5) * np.exp(-np.arange(L) / (L / 4)) * 0.05
        pk = np.abs(out).max() + 1e-6
        return (out / pk * 0.45).astype(np.float32)
    if style in ("calm", "peaceful", "chill", "happy"):
        # warm lo-fi: slow major-7 chords, soft pulse, no ticking
        prog = [(60, 64, 67, 71), (57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 65)]
        bar = 3.2
        for i, k in enumerate(np.arange(0, dur, bar)):
            chord = prog[i % len(prog)]
            for j, m in enumerate(chord):
                f = 440 * 2 ** ((m - 69) / 12)
                s = int((k + j * 0.06) * SR)
                if s >= n:
                    continue
                tt = np.arange(min(int(bar * 1.4 * SR), n - s)) / SR
                v = (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 0.9) * 0.10
                out[s:s + len(tt)] += v
            # gentle melody note
            mel = chord[(i * 3) % 4] + 12
            s = int((k + bar / 2) * SR)
            if s < n:
                tt = np.arange(min(int(1.2 * SR), n - s)) / SR
                out[s:s + len(tt)] += np.sin(2 * np.pi * 440 * 2 ** ((mel - 69) / 12) * tt) * np.exp(-tt * 3) * 0.08
        out += _lp(_noise(n, rng), 0.003) * 0.25
        pk = np.abs(out).max() + 1e-6
        return (out / pk * 0.42).astype(np.float32)
    if style in ("tense", "action", "horror", "thriller", "suspense"):
        bpm = bpm or (128 if style == "action" else 96)
        beat = 60 / bpm
        root = 55.0 if style != "horror" else 51.9
        # drone pad (minor)
        for f, a in ((root, 0.5), (root * 1.5, 0.22), (root * 2.0, 0.18), (root * 2.378, 0.12)):
            out += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.07 * t))
        out = _lp(out, 0.05) * 0.6
        # pulse bass (8ths)
        for k in np.arange(0, dur, beat / 2):
            L = int(beat / 2 * SR * 0.9)
            s = int(k * SR)
            tt = np.arange(min(L, n - s)) / SR
            out[s:s + len(tt)] += 0.35 * np.sin(2 * np.pi * root * tt) * np.exp(-tt * 9)
        # ticking clock (16ths, accent) - sells the ticking-clock POV feel
        for i, k in enumerate(np.arange(0, dur, beat / 2)):
            s = int(k * SR)
            tt = np.arange(min(int(0.03 * SR), n - s)) / SR
            out[s:s + len(tt)] += (0.08 if i % 2 == 0 else 0.04) * np.sin(2 * np.pi * 3200 * tt) * np.exp(-tt * 200)
        # rising swell every 8 bars
        bar = beat * 4
        sw = (t % (bar * 8)) / (bar * 8)
        hiss = _hp(_noise(n, rng), 0.3) * sw ** 3 * 0.06
        out += hiss
        if style == "action":
            for k in np.arange(0, dur, beat):
                s = int(k * SR)
                tt = np.arange(min(int(0.25 * SR), n - s)) / SR
                out[s:s + len(tt)] += 0.5 * np.sin(2 * np.pi * (60 * np.exp(-tt * 20) + 45) * tt) * np.exp(-tt * 14)
    else:
        # sad / hopeful: soft piano-ish chords
        prog = {"sad": [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)],
                "hopeful": [(48, 52, 55), (55, 59, 62), (57, 60, 64), (53, 57, 60)]}.get(style, [(57, 60, 64), (53, 57, 60)])
        bar = 2.6
        for i, k in enumerate(np.arange(0, dur, bar)):
            chord = prog[i % len(prog)]
            for j, m in enumerate(chord + (chord[0] - 12,)):
                f = 440 * 2 ** ((m - 69) / 12)
                s = int((k + j * 0.18) * SR)
                L = int(bar * 1.6 * SR)
                tt = np.arange(min(L, n - s)) / SR if s < n else np.arange(0) / SR
                v = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 1.4) * 0.12
                out[s:s + len(tt)] += v
        out += _lp(_noise(n, rng), 0.002) * 0.3
    pk = np.abs(out).max() + 1e-6
    return (out / pk * 0.5).astype(np.float32)


# ============================================================================ mix
class Mixer:
    def __init__(self, dur):
        self.n = int(dur * SR) + SR
        self.voice = np.zeros(self.n, np.float32)
        self.fx = np.zeros(self.n, np.float32)
        self.bed = np.zeros(self.n, np.float32)

    def add(self, x, t, gain=1.0, bus="fx"):
        buf = getattr(self, bus)
        s = int(max(0, t) * SR)
        if s >= self.n or x is None or len(x) == 0:
            return
        e = min(self.n, s + len(x))
        buf[s:e] += x[: e - s] * gain

    def render(self, music_track=None, music_gain=0.32):
        v = self.voice
        out = v + self.fx + self.bed
        if music_track is not None:
            m = np.zeros(self.n, np.float32)
            m[: min(self.n, len(music_track))] = music_track[: self.n]
            # duck music under voice
            env = np.abs(v)
            from scipy.ndimage import maximum_filter1d, uniform_filter1d
            env = uniform_filter1d(maximum_filter1d(env, int(0.25 * SR)), int(0.3 * SR))
            duck = 1 - 0.55 * np.clip(env / 0.25, 0, 1)
            out += m * music_gain * duck
        # soft limiter
        out = np.tanh(out * 1.1) * 0.92
        return out.astype(np.float32)


def write_wav(path, x):
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(y.tobytes())
