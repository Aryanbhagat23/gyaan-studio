"""Scene types.  Each scene draws one 'shot' of the video.

draw_<scene>(S) where S is a SceneCtx with:
  p (Painter), W, H, t (seconds since shot start), cue(line, frac) -> time,
  lang ('en'/'hi'), shot (dict from the story), mouth (0..1 host talking), tr(obj) -> text for lang.
SFX[scene] lists (line, fraction, sound) cues used by the renderer.
"""
import json
import math
import os
import random

from . import rig
from .paint import ASSETS, INK, clamp, ease_in_out, ease_out, pop, rgb, shade

W_REF, H_REF = 1080, 1920
FLOOR = 1390          # y where characters stand
CAPTION_TOP = 1450    # keep visuals above this


class SceneCtx:
    def __init__(self, p, t, cues, lang, shot, mouth=0.0, shot_dur=1.0):
        self.p, self.t, self.cues, self.lang, self.shot = p, t, cues, lang, shot
        self.W, self.H = p.W, p.H
        self.mouth = mouth
        self.dur = shot_dur

    def cue(self, line, frac=0.0):
        line = min(line, len(self.cues) - 1)
        a, b = self.cues[line]
        return a + (b - a) * frac

    def tr(self, obj):
        if isinstance(obj, dict):
            return obj.get(self.lang) or obj.get("en") or ""
        return obj or ""

    def blink(self, seed=0.0):
        return ((self.t + seed) % 3.6) < 0.12


def font_for(lang):
    return "baloo"


# =================================================================== backgrounds
def bg_burst(S, c1="#fff4e0", c2="#ffe6b8", cx=540, cy=760, speed=0.08):
    p = S.p
    p.clear(c1)
    c = p.ctx
    n = 18
    rot = S.t * speed
    for i in range(n):
        a0 = rot + i * 2 * math.pi / n
        a1 = a0 + math.pi / n
        c.move_to(cx, cy)
        c.line_to(cx + math.cos(a0) * 2400, cy + math.sin(a0) * 2400)
        c.line_to(cx + math.cos(a1) * 2400, cy + math.sin(a1) * 2400)
        c.close_path()
        c.set_source_rgba(*rgb(c2))
        c.fill()


def bg_modern(S):
    p = S.p
    p.vgrad(0, 0, S.W, FLOOR, "#bde0fe", "#dfeffd")
    # window
    p.rect(640, 330, 330, 420, "#ffffff", r=18)
    p.vgrad(660, 350, 290, 380, "#8ecae6", "#cdeefc")
    p.line([(805, 350), (805, 730)], INK, 6)
    p.line([(660, 540), (950, 540)], INK, 6)
    p.circle(900, 420, 34, "#ffd166")
    # shelf + plant
    p.rect(90, 520, 330, 26, "#b08968", r=8)
    for i, col in enumerate(["#ff6b6b", "#2ec4b6", "#6c5ce7", "#ffd166"]):
        p.rect(110 + i * 46, 430, 38, 90, col, r=6)
    p.rect(330, 450, 60, 70, "#e07a5f", r=10)
    for k in range(5):
        p.ellipse(360 + (k - 2) * 16, 430 - abs(k - 2) * 10, 16, 36, "#57cc99", rot=(k - 2) * 0.35)
    # floor
    p.rect(-20, FLOOR - 10, S.W + 40, S.H - FLOOR + 30, "#e9c46a", r=0, ink=True)
    p.rect(-20, FLOOR - 10, S.W + 40, 26, "#d4a95a", ink=False)


def bg_village(S, sky_top="#ffd6a5", sky_bot="#fff1d6"):
    p = S.p
    p.vgrad(0, 0, S.W, FLOOR, sky_top, sky_bot)
    p.glow(820, 380, 260, "#ffb347", 0.55)
    p.circle(820, 380, 90, "#ffb347", ink=False)
    # hills
    p.poly([(-50, 1050), (180, 880), (420, 1000), (640, 860), (900, 990), (1150, 900), (1150, FLOOR), (-50, FLOOR)],
           "#e9b872", ink=False, smooth=False)
    p.poly([(-50, 1150), (250, 1040), (520, 1120), (820, 1030), (1150, 1110), (1150, FLOOR), (-50, FLOOR)],
           "#d39b56", ink=False)
    # huts
    for (x, s) in ((150, 1.0), (860, 0.85)):
        _hut(p, x, FLOOR - 10, s)
    # palm
    _palm(p, 990, FLOOR, 1.0, S.t)
    _palm(p, 60, FLOOR, 0.8, S.t + 1)
    p.rect(-20, FLOOR - 10, S.W + 40, S.H - FLOOR + 30, "#c98b4a", ink=True)


def _hut(p, x, y, s):
    p.rect(x - 110 * s, y - 170 * s, 220 * s, 170 * s, "#c2703d", r=10 * s)
    p.rect(x - 30 * s, y - 100 * s, 60 * s, 100 * s, "#6b3e26", r=8 * s)
    p.poly([(x - 150 * s, y - 160 * s), (x, y - 300 * s), (x + 150 * s, y - 160 * s)], "#e9c46a")
    for k in range(5):
        p.line([(x - 120 * s + k * 60 * s, y - 165 * s), (x - 60 * s + k * 30 * s, y - 230 * s)], "#c9a24a", 4)


def _palm(p, x, y, s, t):
    sway = math.sin(t * 0.9) * 6
    p.poly([(x - 14 * s, y), (x + 14 * s, y), (x + 8 * s + sway, y - 380 * s), (x - 6 * s + sway, y - 380 * s)],
           "#8d5a3b")
    tx, ty = x + sway, y - 385 * s
    for a in (-2.6, -2.0, -1.4, -0.9, -0.4, 0.2):
        ex, ey = tx + math.cos(a) * 150 * s, ty + math.sin(a) * 80 * s + 40 * s
        p.poly([(tx, ty), (ex, ey - 20 * s), (ex + 10 * s, ey + 10 * s)], "#2a9d8f", smooth=True)


def bg_study(S):
    p = S.p
    p.vgrad(0, 0, S.W, FLOOR, "#1d2b53", "#3a4a7a")
    # window with moon + stars
    p.rect(110, 300, 360, 470, "#0f1a3a", r=160)
    p.circle(330, 430, 46, "#fff3c4", ink=False)
    p.circle(312, 418, 46, "#0f1a3a", ink=False)
    rnd = random.Random(3)
    for _ in range(16):
        x, y = rnd.uniform(140, 440), rnd.uniform(330, 740)
        tw = 0.5 + 0.5 * math.sin(S.t * 3 + x)
        p.circle(x, y, 3 + 2 * tw, "#fff3c4", ink=False)
    p.rect(110, 300, 360, 470, None, r=160, lw=10)
    # lamp glow
    p.glow(820, 980, 420, "#ffb347", 0.45 + 0.05 * math.sin(S.t * 9))
    # floor
    p.rect(-20, FLOOR - 10, S.W + 40, S.H - FLOOR + 30, "#6b4226", ink=True)


def bg_ocean(S):
    p = S.p
    p.vgrad(0, 0, S.W, S.H, "#7ec8e3", "#5fb4d6")


def bg_digital(S):
    p = S.p
    p.vgrad(0, 0, S.W, S.H, "#0b1026", "#1b2450")
    rnd = random.Random(9)
    cols = 14
    for i in range(cols):
        x = 40 + i * (S.W - 80) / (cols - 1)
        speed = rnd.uniform(160, 320)
        off = rnd.uniform(0, 2000)
        for j in range(16):
            y = (S.t * speed + off + j * 120) % 2100 - 100
            ch = "1" if rnd.random() < 0.5 else "0"
            a = 0.18 + 0.5 * (j / 16)
            p.text(ch, x, y, 54, "#57cc99", alpha=a, font="inter", weight="Bold")


# =================================================================== scene helpers
def host(S, x, y, h=900, hold=None, expr="smile", arms=None, flip=False, talk=True):
    pose = dict(t=S.t, talk=S.mouth if talk else 0.0, blink=S.blink(), expr=expr, flip=flip,
                talk_gesture=0.7 if (talk and S.mouth > 0.05) else 0.0, arms=arms or {}, look=0.2)
    return rig.draw(S.p, x, y, h, pose, "host", hold=hold)


def label_pill(S, text, x, y, size=46, bg="#1e1b2e", fg="#ffffff", alpha=1.0, scale=1.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    p = S.p
    surf, w, h, _ = p.text_surface(text, size, fg)
    c = p.ctx
    c.save()
    c.translate(x, y)
    c.scale(max(scale, 1e-3), max(scale, 1e-3))
    p.rect(-w / 2 - 22, -h / 2 - 4, w + 44, h + 8, bg, r=(h + 8) / 2, lw=5, alpha=alpha)
    c.restore()
    p.text(text, x, y, size, fg, scale=scale, alpha=alpha)


def icon(p, kind, x, y, s=1.0):
    c = p.ctx
    c.save()
    c.translate(x, y)
    c.scale(max(s, 1e-3), max(s, 1e-3))
    if kind == "photo":
        p.rect(-70, -55, 140, 110, "#ffffff", r=14)
        p.circle(-28, -18, 14, "#ffd166")
        p.poly([(-55, 40), (-10, -5), (15, 20), (35, 0), (58, 40)], "#57cc99")
    elif kind == "chat":
        p.rect(-70, -50, 140, 90, "#2ec4b6", r=30)
        p.poly([(-30, 38), (-48, 66), (-6, 38)], "#2ec4b6")
        for k in range(3):
            p.circle(-32 + k * 32, -5, 10, "#ffffff", ink=False)
    elif kind == "rupee":
        p.circle(0, 0, 62, "#ffd166")
        p.circle(0, 0, 46, "#ffbf3c", ink=False)
        p.text("₹", 0, 4, 78, INK, font="baloo", weight="ExtraBold")
    elif kind == "stone":
        p.ellipse(0, 0, 34, 24, "#9a8c98")
        p.ellipse(-8, -6, 10, 5, "#b8aab6", ink=False)
    c.restore()


def big_digit(S, text, x, y, size, color, alpha=1.0, scale=1.0, rot=0.0, outline=10):
    S.p.text(text, x, y, size, color, scale=scale, alpha=alpha, rot=rot, font="baloo", weight="ExtraBold",
             outline=outline, outline_color=INK)


# =================================================================== scenes
def draw_phone_hook(S):
    p, t = S.p, S.t
    bg_burst(S)
    # host holding phone
    hx, hy = 470, FLOOR + 30
    host(S, hx, hy, 820, hold=None, arms={"r": (20, 135), "l": (10, 10)}, expr="smile")
    # big phone floating
    ph = pop(t, 0.05, 0.45)
    if ph > 0:
        c = p.ctx
        c.save()
        c.translate(790, 900)
        c.rotate(0.12 + math.sin(t * 1.5) * 0.03)
        c.scale(max(ph, 1e-3), max(ph, 1e-3))
        p.rect(-120, -210, 240, 420, "#2b2d42", r=36, lw=8)
        p.rect(-102, -186, 204, 360, "#8ecae6", r=20, ink=False)
        p.rect(-40, -200, 80, 14, "#1e1b2e", r=7, ink=False)
        c.restore()
    # icons burst out of the phone
    items = [("photo", 0.12, (220, 520)), ("chat", 0.38, (540, 420)), ("rupee", 0.62, (860, 520))]
    zero_t = S.cue(1, 0.0)
    for kind, frac, (tx, ty) in items:
        k = pop(t, S.cue(0, frac), 0.5)
        if k <= 0:
            continue
        m = ease_in_out((t - zero_t) / 0.6) if t > zero_t else 0.0   # fly into the zero
        x = 790 + (tx - 790) * min(k, 1.2) * (1 - m) + (540 - 790) * m
        y = 900 + (ty - 900) * min(k, 1.2) * (1 - m) + (420 - 900) * m
        icon(p, kind, x, y + math.sin(t * 2 + tx) * 8, max(0.01, k * (1 - m)))
    # the zero
    z = pop(t, zero_t + 0.45, 0.6)
    if z > 0:
        p.glow(540, 420, 300 * z, "#ffd166", 0.8)
        big_digit(S, "0", 540, 420, 330, "#ff9f1c", scale=z, rot=math.sin(t * 2) * 0.05)


def draw_ancient_counting(S):
    p, t = S.p, S.t
    bg_village(S)
    # wall with tally marks
    p.rect(560, 640, 440, 330, "#d9a05b", r=16)
    for i in range(int(clamp((t - S.cue(0, 0.35)) / 0.25, 0, 9))):
        x = 610 + (i % 5) * 34 + (i // 5) * 200
        if i % 5 == 4 and i > 0:
            p.line([(x - 140, 700), (x - 10, 860)], INK, 9)
        else:
            p.line([(x, 690), (x, 870)], INK, 9)
    # villager with stones
    villager_pose = dict(t=t, blink=S.blink(1.3), expr="think" if t > S.cue(1, 0.0) else "smile",
                         arms={"r": (30, 95), "l": (15, 20)}, look=0.6)
    rig.draw(p, 300, FLOOR + 20, 860, villager_pose, "villager", hold="stone")
    n = int(clamp((t - S.cue(0, 0.1)) / 0.3, 0, 6))
    for i in range(n):
        icon(p, "stone", 160 + i * 62, FLOOR + 70 + (i % 2) * 10, 1.0)
    # "nothing" slot
    if t > S.cue(1, 0.05):
        k = pop(t, S.cue(1, 0.05))
        c = p.ctx
        c.save()
        c.translate(780, 520)
        c.scale(max(k, 1e-3), max(k, 1e-3))
        p.rect(-110, -110, 220, 220, (1, 1, 1, 0.85), r=30, lw=7)
        c.set_dash([18, 14])
        p.rect(-80, -80, 160, 160, None, r=20, lw=6)
        c.set_dash([])
        big_digit(S, "?", 0, 0, 170, "#ff6b6b", scale=1.0 + 0.06 * math.sin(t * 6), outline=8)
        c.restore()


def draw_confusion(S):
    p, t = S.p, S.t
    bg_burst(S, "#fdf0f0", "#fde0e0")
    # "2 5" with a gap
    a = pop(t, 0.05)
    shake = math.sin(t * 40) * 6 if S.cue(1, 0.0) < t < S.cue(1, 0.0) + 0.5 else 0
    if a > 0:
        big_digit(S, "2", 330 + shake, 500, 340, "#6c5ce7", scale=a)
        big_digit(S, "5", 750 + shake, 500, 340, "#6c5ce7", scale=a)
        gap = 0.5 + 0.5 * math.sin(t * 5)
        c = p.ctx
        c.set_dash([16, 12])
        p.rect(470, 370, 140, 270, None, r=20, lw=6, alpha=0.4 + 0.6 * gap)
        c.set_dash([])
    # 25 or 205 options
    o1 = pop(t, S.cue(0, 0.15))
    o2 = pop(t, S.cue(0, 0.55))
    if o1 > 0:
        p.rect(130, 720, 360, 170, "#ffffff", r=30)
        big_digit(S, "25", 310, 805, 140, "#2ec4b6", scale=o1, outline=7)
    if o2 > 0:
        p.rect(590, 720, 360, 170, "#ffffff", r=30)
        big_digit(S, "205", 770, 805, 140, "#f3722c", scale=o2, outline=7)
    if t > S.cue(0, 0.35):
        p.text("?", 540, 805, 120, "#1e1b2e", scale=1 + 0.1 * math.sin(t * 7), font="baloo")
    # confused host
    host(S, 540, FLOOR + 10, 500, expr="think" if t < S.cue(1, 0.0) else "wow",
         arms={"r": (150, 40), "l": (20, 20)})


def draw_scholar_rules(S):
    p, t = S.p, S.t
    bg_study(S)
    # desk
    p.rect(420, 1040, 640, 60, "#8d5a3b", r=12)
    p.rect(460, 1095, 40, 300, "#6b4226", r=8)
    p.rect(980, 1095, 40, 300, "#6b4226", r=8)
    # oil lamp
    p.ellipse(930, 1025, 60, 22, "#c98b4a")
    flick = 1 + 0.12 * math.sin(t * 17) + 0.06 * math.sin(t * 31)
    p.ellipse(960, 985 - 10 * flick, 14, 32 * flick, "#ffd166", lw=4)
    # big scroll with the rules
    s_open = ease_out((t - 0.2) / 0.8)
    if s_open > 0:
        top, h = 270, 520 * s_open
        p.rect(530, top, 470, h, "#f6e7c1", r=12, lw=7)
        p.rect(510, top - 20, 510, 40, "#c98b4a", r=20)
        p.rect(510, top + h - 20, 510, 40, "#c98b4a", r=20)
        rules = S.shot.get("rules", [])
        for i, r in enumerate(rules):
            k = pop(t, S.cue(1, 0.25 + i * 0.22), 0.4)
            if k > 0 and h > 120 + i * 150:
                p.text(r, 765, top + 110 + i * 150, 96, "#7a1f2b", scale=k, font="baloo", weight="ExtraBold")
    # the scholar writing
    pose = dict(t=t, blink=S.blink(0.7), expr="smile", arms={"r": (40, 60), "l": (15, 30)}, look=0.5,
                talk_gesture=0.0)
    rig.draw(p, 290, FLOOR + 20, 980, pose, "scholar_india", hold="quill")
    lab = S.tr(S.shot.get("label"))
    k = pop(t, S.cue(0, 0.35), 0.45)
    label_pill(S, lab, 540, 1300 - 70, 56, "#ff9f1c", "#1e1b2e", scale=k)


def draw_big_word(S):
    p, t = S.p, S.t
    bg_burst(S, "#fff4e0", "#ffe0b3", speed=0.15)
    k = pop(t, 0.05, 0.6)
    p.glow(540, 700, 420 * max(k, 0.01), "#ff9f1c", 0.5)
    p.text(S.shot.get("word", ""), 540, 700, 250, "#ff9f1c", scale=k, font="baloo", weight="ExtraBold", outline=12,
           outline_color=INK)
    k2 = pop(t, S.cue(0, 0.45), 0.5)
    label_pill(S, S.tr(S.shot.get("sub")), 540, 1000, 72, "#1e1b2e", "#ffffff", scale=k2)
    # the empty circle being drawn
    a = ease_out((t - 0.4) / 1.2)
    if a > 0:
        c = p.ctx
        c.new_path()
        c.arc(540, 1200, 110, -math.pi / 2, -math.pi / 2 + 2 * math.pi * a)
        c.set_source_rgba(*rgb("#2ec4b6"))
        c.set_line_width(26)
        c.stroke()


_WORLD = None


def _world():
    global _WORLD
    if _WORLD is None:
        with open(os.path.join(ASSETS, "world_110m.json")) as fh:
            _WORLD = json.load(fh)
    return _WORLD


def draw_map_journey(S):
    p, t = S.p, S.t
    bg_ocean(S)
    stops = S.shot.get("stops", [])
    # camera: frame from India -> Europe, slowly panning west
    pan = ease_in_out(t / max(S.dur, 0.1))
    cx = 44.2
    cy = 31.0
    scale = 10.0 + 0.7 * pan     # px per degree (slow zoom in)

    def proj(lon, lat):
        return (540 + (lon - cx) * scale, 760 - (lat - cy) * scale * 1.15)
    c = p.ctx
    # land: strokes first, then fills (hides internal borders -> no country borders shown)
    land = [r for f in _world() for r in f["rings"]]
    vis = []
    for ring in land:
        xs = [proj(x, y) for x, y in ring]
        if max(x for x, _ in xs) < -100 or min(x for x, _ in xs) > 1180:
            continue
        vis.append(xs)
    for xs in vis:
        c.move_to(*xs[0])
        for q in xs[1:]:
            c.line_to(*q)
        c.close_path()
    c.set_source_rgba(*rgb(INK))
    c.set_line_width(10)
    c.stroke()
    for xs in vis:
        c.move_to(*xs[0])
        for q in xs[1:]:
            c.line_to(*q)
        c.close_path()
    c.set_source_rgba(*rgb("#f6e3b4"))
    c.fill()
    # route
    pts = [proj(s["lon"], s["lat"]) for s in stops]
    times = [S.cue(0, 0.0), S.cue(0, 0.55), S.cue(1, 0.3)]
    for i in range(len(pts) - 1):
        a = clamp((t - times[i] - 0.3) / 1.4)
        if a <= 0:
            continue
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        mx, my = (x0 + x1) / 2, min(y0, y1) - 160
        segs = 40
        path = []
        for k in range(int(segs * a) + 1):
            u = k / segs
            path.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1,
                         (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1))
        if len(path) > 1:
            p.line(path, "#f3722c", 12, dash=[26, 18])
    for i, (s, (x, y)) in enumerate(zip(stops, pts)):
        k = pop(t, times[i], 0.45)
        if k <= 0:
            continue
        p.glow(x, y, 90 * k, "#ff9f1c", 0.6)
        p.circle(x, y, 20 * k, "#f3722c", lw=6)
        # medallion portrait
        mx, my = x, y - 200
        c.save()
        c.translate(mx, my)
        c.scale(max(k, 1e-3), max(k, 1e-3))
        p.circle(0, 0, 105, "#ffffff", lw=8)
        c.save()
        c.new_sub_path()
        c.arc(0, 0, 98, 0, 2 * math.pi)
        c.clip()
        rig.draw(p, 0, 345, 430, dict(t=t, blink=S.blink(i), expr="smile"), s.get("who", "scholar_india"))
        c.restore()
        p.circle(0, 0, 105, None, lw=8)
        c.restore()
        label_pill(S, S.tr(s.get("label")), x, y + 70, 44, "#1e1b2e", "#ffffff", scale=k)


def draw_word_chain(S):
    p, t = S.p, S.t
    bg_burst(S, "#eef7f6", "#d7efec", speed=0.06)
    chain = S.shot.get("chain", [])
    n = len(chain)
    colors = ["#ff9f1c", "#2ec4b6", "#6c5ce7", "#f3722c"]
    for i, item in enumerate(chain):
        k = pop(t, S.cue(0, 0.02 + i * 0.24), 0.45)
        y = 330 + i * 270
        if i > 0 and k > 0:
            p.line([(540, y - 160), (540, y - 95)], INK, 10)
            p.poly([(515, y - 105), (565, y - 105), (540, y - 75)], INK)
        if k <= 0:
            continue
        c = p.ctx
        c.save()
        c.translate(540, y)
        c.scale(max(k, 1e-3), max(k, 1e-3))
        p.rect(-330, -100, 660, 200, colors[i % 4], r=40, lw=8)
        c.restore()
        word = item.get("word", "")
        p.text(word, 540, y - 22, 92 if i < n - 1 else 108, "#ffffff", scale=k, font="baloo", weight="ExtraBold",
               outline=8, outline_color=INK)
        p.text(S.tr(item.get("tag")), 540, y + 66, 38, "#1e1b2e", scale=k, font="baloo", weight="ExtraBold")


def draw_binary_world(S):
    p, t = S.p, S.t
    bg_digital(S)
    # laptop
    k = pop(t, 0.05, 0.5)
    c = p.ctx
    c.save()
    c.translate(540, 820)
    c.scale(max(k, 1e-3), max(k, 1e-3))
    p.rect(-330, -230, 660, 420, "#2b2d42", r=24, lw=8)
    p.rect(-300, -200, 600, 360, "#0f2a2a", r=10, ink=False)
    p.poly([(-400, 190), (400, 190), (440, 240), (-440, 240)], "#8d99ae")
    c.restore()
    if k > 0.6:
        for i in range(6):
            for j in range(9):
                ch = "1" if math.sin(i * 7.1 + j * 3.3 + int(t * 6) * 1.7) > 0 else "0"
                p.text(ch, 540 - 240 + j * 60, 820 - 160 + i * 56, 46, "#57cc99", font="inter", weight="Bold",
                       alpha=0.9 * k)
    # big 0 and 1
    z = pop(t, S.cue(0, 0.7), 0.5)
    o = pop(t, S.cue(0, 0.85), 0.5)
    if z > 0:
        big_digit(S, "0", 330, 380, 300, "#ff9f1c", scale=z)
    if o > 0:
        big_digit(S, "1", 750, 380, 300, "#2ec4b6", scale=o)
    host(S, 180, FLOOR + 380, 700, expr="smile", arms={"r": (120, 30)})


def draw_outro(S):
    p, t = S.p, S.t
    bg_burst(S, "#fff4e0", "#ffd8a8", speed=0.12)
    k = pop(t, 0.05, 0.6)
    p.glow(540, 520, 330 * max(k, 0.01), "#ffd166", 0.7)
    big_digit(S, "0", 540, 470, 340, "#ff9f1c", scale=k, rot=math.sin(t * 2) * 0.05)
    badge_k = pop(t, S.cue(0, 0.5), 0.5)
    if badge_k > 0:
        globe(p, 540, 760, 105 * badge_k, t)
    host(S, 540, FLOOR + 330, 680, expr="smile", arms={"r": (150, 20), "l": (150, 20)})
    a = pop(t, S.cue(1, 0.0), 0.5)
    label_pill(S, S.tr(S.shot.get("ask")), 540, 930, 50, "#2ec4b6", "#1e1b2e", scale=a)


def globe(p, x, y, r, t):
    """Small spinning cartoon Earth."""
    if r < 1:
        return
    c = p.ctx
    p.circle(x, y, r, "#4cc9f0", lw=7)
    c.save()
    c.new_sub_path()
    c.arc(x, y, r - 3, 0, 2 * math.pi)
    c.clip()
    off = (t * 0.25) % 1.0
    blobs = [(-0.55, -0.35, 0.35, 0.22), (-0.35, 0.25, 0.2, 0.35), (0.2, -0.4, 0.3, 0.2), (0.35, 0.1, 0.25, 0.3),
             (0.75, -0.15, 0.22, 0.16), (0.05, 0.55, 0.18, 0.12)]
    for k in (-1, 0, 1):
        for (bx, by, rx, ry) in blobs:
            cx = x + ((bx + off * 2) % 2 - 1 + k * 2) * r
            p.ellipse(cx, y + by * r, rx * r, ry * r, "#57cc99", ink=False)
    c.restore()
    for k in (0.45, 0.85):
        p.ellipse(x, y, r * k, r, None, lw=3, alpha=0.35)
    p.line([(x - r, y), (x + r, y)], INK, 3, alpha=0.35)
    p.circle(x, y, r, None, lw=7)


def draw_world_zeros(S):
    """Two earlier 'zeros': the Babylonian placeholder and the Maya zero."""
    p, t = S.p, S.t
    bg_burst(S, "#f3f0ff", "#e4defc", speed=0.07)
    cards = S.shot.get("cards", [])
    for i, card in enumerate(cards[:2]):
        k = pop(t, S.cue(i, 0.05), 0.5)
        if k <= 0:
            continue
        y = 520 + i * 470
        c = p.ctx
        c.save()
        c.translate(540, y)
        c.scale(max(k, 1e-3), max(k, 1e-3))
        p.rect(-430, -200, 860, 400, "#ffffff", r=40, lw=8)
        if card.get("kind") == "babylon":
            # clay tablet with wedge numerals and the slanted 'gap' marker
            p.rect(-390, -150, 380, 300, "#c8a27a", r=26, lw=7)
            for j, wx in enumerate((-330, -280, -230)):
                p.poly([(wx, -60), (wx + 30, -60), (wx + 15, 10)], INK, ink=False)
            glow = 0.5 + 0.5 * math.sin(t * 5)
            p.glow(-150, -25, 70, "#ffd166", 0.4 + 0.4 * glow)
            for j, (wx, wy) in enumerate(((-175, -50), (-140, -15))):
                c.save()
                c.translate(wx, wy)
                c.rotate(-0.7)
                p.poly([(0, -22), (26, -22), (13, 22)], "#7a1f2b", ink=False)
                c.restore()
            for j, wx in enumerate((-90, -50)):
                p.poly([(wx, -60), (wx + 30, -60), (wx + 15, 10)], INK, ink=False)
            p.line([(-370, 60), (-30, 60)], "#9c7650", 5)
            p.line([(-370, 100), (-120, 100)], "#9c7650", 5)
        else:
            # Maya shell glyph for zero + dot/bar numerals
            p.rect(-390, -150, 380, 300, "#e9d8a6", r=26, lw=7)
            p.ellipse(-200, -10, 120, 70, "#f4f1de", lw=7)
            for j in range(4):
                c.new_path()
                c.arc(-200, 40, 60 + j * 18, math.radians(205), math.radians(335))
                c.set_source_rgba(*rgb(INK))
                c.set_line_width(5)
                c.stroke()
            p.circle(-200, -45, 10, INK, ink=False)
        p.text(S.tr(card.get("title")), 215, -55, 58, "#1e1b2e", font="baloo", weight="ExtraBold", maxw=390)
        p.text(S.tr(card.get("sub")), 215, 60, 40, "#6c5ce7", font="baloo", weight="Bold", maxw=390)
        c.restore()


SCENES = {
    "world_zeros": draw_world_zeros,
    "phone_hook": draw_phone_hook, "ancient_counting": draw_ancient_counting, "confusion": draw_confusion,
    "scholar_rules": draw_scholar_rules, "big_word": draw_big_word, "map_journey": draw_map_journey,
    "word_chain": draw_word_chain, "binary_world": draw_binary_world, "outro": draw_outro,
}

# (line index, fraction of the line, sound)
SFX = {
    "phone_hook": [(0, 0.12, "pop"), (0, 0.38, "pop"), (0, 0.62, "pop"), (1, 0.15, "sparkle")],
    "ancient_counting": [(0, 0.1, "tap"), (0, 0.35, "scratch"), (1, 0.05, "pop")],
    "confusion": [(0, 0.15, "pop"), (0, 0.55, "pop"), (1, 0.0, "boing")],
    "scholar_rules": [(0, 0.35, "pop"), (1, 0.25, "scratch"), (1, 0.47, "scratch"), (1, 0.69, "scratch")],
    "big_word": [(0, 0.0, "sparkle"), (0, 0.45, "pop")],
    "map_journey": [(0, 0.0, "pop"), (0, 0.55, "pop"), (1, 0.3, "pop")],
    "word_chain": [(0, 0.02, "pop"), (0, 0.26, "pop"), (0, 0.5, "pop"), (0, 0.74, "sparkle")],
    "binary_world": [(0, 0.0, "pop"), (0, 0.7, "pop"), (0, 0.85, "pop")],
    "outro": [(0, 0.0, "sparkle"), (1, 0.0, "pop")],
    "world_zeros": [(0, 0.05, "pop"), (1, 0.05, "pop")],
}


# extra scene packs register themselves here
from . import scenes_photo as _photo  # noqa: E402

SCENES.update(_photo.SCENES)
SFX.update(_photo.SFX)
