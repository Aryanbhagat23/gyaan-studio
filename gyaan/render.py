"""Render a Gyaan Studio story (YAML) to a vertical MP4 in one or more languages.

    python -m gyaan.render stories/zero.yaml --lang en hi --out output/
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import yaml
from PIL import Image

from . import audio as A
from .paint import INK, Painter, clamp, ease_in_out, get_font, rgb, wrap_words
from .scenes import SCENES, SFX, SceneCtx

W, H, FPS = 1080, 1920, 30
GAP = 0.32            # silence after each line
SHOT_TAIL = 0.35      # extra time at the end of each shot
TRANS = 0.42          # wipe transition length
WIPE_COLORS = ["#ff9f1c", "#2ec4b6", "#6c5ce7", "#f3722c", "#57cc99"]


def log(kind, **kw):
    kw["kind"] = kind
    print("PROGRESS " + json.dumps(kw, ensure_ascii=False), flush=True)


# ------------------------------------------------------------------ text timing
def word_times(text, t0, dur):
    """Spread the words of a line over its audio duration (weighted by length, pauses on punctuation)."""
    words = text.split()
    weights = []
    for w in words:
        k = len(w) + 2.5
        if w[-1:] in ",.;:?!…।":
            k += 3
        if "..." in w:
            k += 4
        weights.append(k)
    tot = sum(weights) or 1
    out, acc = [], 0.0
    for w, k in zip(words, weights):
        a = t0 + dur * acc / tot
        acc += k
        out.append((w, a, t0 + dur * acc / tot))
    return out


def chunk_words(words, maxn=5):
    """Group words into caption chunks (break on punctuation or every maxn words)."""
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxn or w[0][-1:] in ",.;:?!।" or w[0].endswith("..."):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


# ------------------------------------------------------------------ planning
def plan(story, lang, use_voice=True):
    voice = (story.get("voice") or {}).get(lang, "af_heart")
    speed = float((story.get("speed") or {}).get(lang, 1.0))
    alang = {"en": "en-us", "hi": "hi"}.get(lang, lang)
    engine = str(story.get("engine", "chatterbox")).lower()
    if engine == "chatterbox":
        from . import voice as V
        if not V.available():
            log("warn", msg="Chatterbox not installed - using the Kokoro voice instead (pip install chatterbox-tts)")
            engine = "kokoro"
    ref = story.get("voice_ref")
    if ref and not os.path.isabs(ref):
        ref = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ref)
    default_emotion = story.get("emotion", "warm")
    shots = []
    t = 0.0
    for si, shot in enumerate(story["shots"]):
        st0 = t
        lines = []
        t += 0.25
        for li, line in enumerate(shot.get("lines", [])):
            text = line.get(lang) or line.get("en", "")
            clip = None
            emotion = line.get("emotion") or shot.get("emotion") or default_emotion
            if use_voice and engine == "chatterbox":
                from . import voice as V
                clip = V.say(text, lang, emotion, ref=ref, log=lambda m: log("stage", msg=m))
                if speed != 1.0:
                    clip = A.speed_change(clip, speed)
            elif use_voice:
                clip = A.tts(text, voice, alang, speed)
            dur = (len(clip) / A.SR) if clip is not None else max(1.2, 0.36 * len(text.split()))
            lines.append(dict(text=text, t0=t, t1=t + dur, clip=clip, words=word_times(text, t, dur)))
            t += dur + GAP
        t += SHOT_TAIL
        shots.append(dict(index=si, shot=shot, t0=st0, t1=t, lines=lines))
    return shots, t


# ------------------------------------------------------------------ overlays
class Overlay:
    def __init__(self, story, lang):
        self.story, self.lang = story, lang
        self.cache = {}

    def caption(self, p, words_chunk, now):
        """Karaoke caption: whole chunk, the spoken word highlighted."""
        size = 74 if self.lang == "en" else 70
        f = get_font("baloo", size, "ExtraBold")
        from PIL import ImageDraw
        d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        text = " ".join(w for w, _, _ in words_chunk)
        lines = wrap_words(d, text, f, 900)
        # map each word to its line
        y0 = 1520 - (len(lines) - 1) * size * 0.62
        wi = 0
        sp = d.textlength(" ", font=f)
        for li, ln in enumerate(lines):
            ws = ln.split()
            widths = [d.textlength(w, font=f) for w in ws]
            total = sum(widths) + sp * (len(ws) - 1)
            x = 540 - total / 2
            y = y0 + li * size * 1.2
            for w, wd in zip(ws, widths):
                _, a, b = words_chunk[wi]
                active = a <= now < b + 0.05
                done = now >= b
                col = "#ffd166" if active else ("#ffffff" if done or now < a else "#ffffff")
                s = 1.0 + (0.12 * clamp(1 - (now - a) / 0.18) if active else 0.0)
                p.text(w, x + wd / 2, y, size, col, scale=s, outline=9, outline_color=INK, font="baloo",
                       weight="ExtraBold")
                x += wd + sp
                wi += 1

    def header(self, p, t, total):
        series = (self.story.get("series") or {}).get(self.lang, "")
        title = (self.story.get("title") or {}).get(self.lang, "")
        # series pill (always)
        if series:
            surf, w, h, _ = p.text_surface(series, 36, "#ffffff", font="baloo", weight="ExtraBold")
            p.rect(540 - w / 2 - 24, 96 - h / 2 - 4, w + 48, h + 8, "#1e1b2e", r=(h + 8) / 2, lw=4)
            p.text(series, 540, 96, 36, "#ffffff", font="baloo", weight="ExtraBold")
        # title for the first seconds
        a = clamp(t / 0.3) * clamp((5.5 - t) / 0.5)
        if title and a > 0:
            p.text(title, 540, 200, 68, "#ffffff", alpha=a, outline=9, outline_color=INK, font="baloo",
                   weight="ExtraBold", maxw=960)
        # progress bar
        p.rect(60, 34, 960, 14, (0, 0, 0, 0.15), r=7, ink=False)
        p.rect(60, 34, 960 * clamp(t / total), 14, "#ff9f1c", r=7, ink=False)


def wipe(p, u, color):
    """Diagonal band sweeping across the frame; u 0..1."""
    x = -1400 + u * 2800
    c = p.ctx
    c.move_to(x, -100)
    c.line_to(x + 900, -100)
    c.line_to(x + 300, 2100)
    c.line_to(x - 600, 2100)
    c.close_path()
    c.set_source_rgba(*rgb(color))
    c.fill_preserve()
    c.set_source_rgba(*rgb(INK))
    c.set_line_width(10)
    c.stroke()


# ------------------------------------------------------------------ render
def render(story_path, lang, out_path, use_voice=True, max_seconds=None, preview=None, engine=None):
    with open(story_path, encoding="utf-8") as fh:
        story = yaml.safe_load(fh)
    if engine:
        story["engine"] = engine
    t_start = time.time()
    log("stage", msg="Preparing voice (%s)" % lang)
    shots, total = plan(story, lang, use_voice)
    if max_seconds:
        total = min(total, max_seconds)
    log("plan", seconds=round(total, 1), shots=len(shots), lang=lang)

    # ---- audio
    mix = A.Mixer(total + 1)
    rng = np.random.default_rng(5)
    env = np.zeros(int((total + 1) * FPS) + 2, np.float32)   # mouth envelope per frame
    for sh in shots:
        for ln in sh["lines"]:
            if ln["clip"] is not None and ln["t0"] < total:
                mix.add(ln["clip"], ln["t0"], 1.0, "voice")
                x = np.abs(ln["clip"])
                spf = A.SR // FPS
                for k in range(len(x) // spf):
                    fi = int(ln["t0"] * FPS) + k
                    if fi < len(env):
                        env[fi] = max(env[fi], float(x[k * spf:(k + 1) * spf].mean()))
        for (li, frac, name) in SFX.get(sh["shot"]["scene"], []):
            if li < len(sh["lines"]):
                ln = sh["lines"][li]
                ts = ln["t0"] + (ln["t1"] - ln["t0"]) * frac
                if ts < total:
                    mix.add(A.sfx(name, rng), ts, 0.55)
        if sh["index"] > 0 and sh["t0"] < total:
            mix.add(A.sfx("swoosh", rng), sh["t0"] - 0.15, 0.7)
    if env.max() > 0:
        env = np.clip(env / (np.percentile(env[env > 0], 90) + 1e-6), 0, 1)
    music = A.music(story.get("music", "curious"), total + 1)

    # ---- video
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    tmp_v = out_path + ".video.mp4"
    enc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
    p = Painter(W, H)
    ov = Overlay(story, lang)
    nfr = int(total * FPS)
    for f in range(nfr):
        t = f / FPS
        si = next((i for i, s in enumerate(shots) if s["t0"] <= t < s["t1"]), len(shots) - 1)
        sh = shots[si]
        # transition: second half of the wipe belongs to the new shot
        draw_shot = sh
        tw, wc = None, si
        if si + 1 < len(shots) and t > sh["t1"] - TRANS / 2:
            tw = (t - (sh["t1"] - TRANS / 2)) / TRANS
        elif si > 0 and t < sh["t0"] + TRANS / 2:
            tw, wc = 0.5 + (t - sh["t0"]) / TRANS, si - 1
        cues = [(ln["t0"] - sh["t0"], ln["t1"] - sh["t0"]) for ln in sh["lines"]] or [(0.0, sh["t1"] - sh["t0"])]
        mouth = float(env[min(f, len(env) - 1)])
        mouth = mouth * (0.65 + 0.35 * math.sin(t * 23)) if mouth > 0.08 else 0.0
        S = SceneCtx(p, t - draw_shot["t0"], cues, lang, draw_shot["shot"], mouth, draw_shot["t1"] - draw_shot["t0"])
        p.ctx.identity_matrix()
        # gentle camera drift (Ken Burns)
        z = 1.0 + 0.025 * math.sin((t - sh["t0"]) * 0.35)
        p.clear("cream")
        p.ctx.save()
        p.ctx.translate(540, 900)
        p.ctx.scale(z, z)
        p.ctx.translate(-540, -900)
        SCENES[draw_shot["shot"]["scene"]](S)
        p.ctx.restore()
        # captions: chunk containing the current word
        for ln in sh["lines"]:
            if ln["t0"] - 0.05 <= t < ln["t1"] + GAP * 0.9:
                for ch in chunk_words(ln["words"], 5 if lang == "en" else 5):
                    if ch[0][1] - 0.05 <= t < ch[-1][2] + 0.25:
                        ov.caption(p, ch, t)
                        break
                break
        ov.header(p, t, total)
        if tw is not None and 0 <= tw <= 1:
            wipe(p, ease_in_out(tw), WIPE_COLORS[wc % len(WIPE_COLORS)])
        frame = p.to_array()
        enc.stdin.write(frame.tobytes())
        if f % FPS == 0:
            el = time.time() - t_start
            log("frame", done=f, total=nfr, elapsed=round(el, 1), eta=round(el / max(f, 1) * (nfr - f), 1))
            if preview and f % (FPS * 2) == 0:
                Image.fromarray(frame).resize((W // 2, H // 2)).save(preview, quality=80)
    enc.stdin.close()
    enc.wait()
    log("stage", msg="Mixing audio")
    mixed = mix.render(music, 0.22)[: int(total * A.SR)]
    wav = out_path + ".wav"
    A.write_wav(wav, mixed)
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", tmp_v, "-i", wav, "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out_path], check=True)
    for q in (tmp_v, wav):
        try:
            os.remove(q)
        except OSError:
            pass
    log("done", path=out_path, seconds=round(total, 1), render_time=round(time.time() - t_start, 1))
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--lang", nargs="+", default=["en", "hi"])
    ap.add_argument("--out", default="output")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--max-seconds", type=float, default=None)
    ap.add_argument("--engine", default=None, help="chatterbox (expressive) or kokoro (fast)")
    a = ap.parse_args(argv)
    name = os.path.splitext(os.path.basename(a.story))[0]
    for lang in a.lang:
        render(a.story, lang, os.path.join(a.out, "%s_%s.mp4" % (name, lang)), not a.no_voice, a.max_seconds,
               engine=a.engine)


if __name__ == "__main__":
    main()
