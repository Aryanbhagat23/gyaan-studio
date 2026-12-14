"""Scenes for 'The first photo took 8 hours' (How It Started #2).  Registered into scenes.SCENES."""
import math
import random

from . import rig
from .paint import INK, clamp, ease_in_out, ease_out, pop, rgb
from .scenes import (FLOOR, big_digit, bg_burst, globe, host, label_pill)


# ------------------------------------------------------------------ props
def box_camera(p, x, y, s=1.0, wood=True, flash=0.0):
    """1820s wooden box camera (wood=True) or 1888 black box camera."""
    c = p.ctx
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    body = "#a0522d" if wood else "#2b2d42"
    p.rect(-150, -100, 300, 200, body, r=16)
    if wood:
        for k in range(3):
            p.line([(-140, -60 + k * 55), (140, -60 + k * 55)], "#7a3e1f", 4)
        p.rect(-40, -130, 80, 32, "#7a3e1f", r=8)
    else:
        p.rect(-130, -88, 90, 30, "#8d99ae", r=6)
        p.rect(80, -128, 50, 28, "#c1121f", r=8)        # the button
    p.circle(0, 10, 72, "#c9a227" if wood else "#8d99ae")
    p.circle(0, 10, 50, "#1e1b2e")
    p.circle(-16, -6, 14, "#ffffff", ink=False)
    c.restore()
    if flash > 0:
        p.glow(x, y, 420 * s, "#ffffff", 0.9 * flash)


def phone(p, x, y, s=1.0, screen="#8ecae6", rot=0.0):
    c = p.ctx
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    p.rect(-120, -210, 240, 420, "#2b2d42", r=36, lw=8)
    p.rect(-102, -186, 204, 360, screen, r=20, ink=False)
    p.rect(-40, -200, 80, 14, "#1e1b2e", r=7, ink=False)
    c.restore()


def clock_face(p, x, y, r, hours, alpha=1.0):
    p.circle(x, y, r, "#ffffff", lw=8, alpha=alpha)
    for k in range(12):
        a = k * math.pi / 6
        p.line([(x + math.sin(a) * r * 0.78, y - math.cos(a) * r * 0.78),
                (x + math.sin(a) * r * 0.9, y - math.cos(a) * r * 0.9)], INK, 5, alpha=alpha)
    ah = hours / 12 * 2 * math.pi
    am = hours * 2 * math.pi
    p.line([(x, y), (x + math.sin(ah) * r * 0.5, y - math.cos(ah) * r * 0.5)], INK, 10, alpha=alpha)
    p.line([(x, y), (x + math.sin(am) * r * 0.75, y - math.cos(am) * r * 0.75)], "#f3722c", 7, alpha=alpha)
    p.circle(x, y, 10, INK, ink=False, alpha=alpha)


def tree(p, x, y, s=1.0, flip=False):
    sg = -1 if flip else 1
    p.rect(x - 14 * s, y - (0 if not flip else -160 * s) - (160 * s if not flip else 0), 28 * s, 160 * s, "#8d5a3b",
           r=6 * s)
    cy = y - sg * 230 * s
    for (dx, dy, r) in ((-60, 20, 80), (60, 20, 80), (0, -40, 95), (0, 40, 85)):
        p.circle(x + dx * s, cy + sg * dy * s, r * s, "#57cc99")


def photo_card(p, x, y, s, kind="rooftop", sepia=True, alpha=1.0, rot=0.0):
    """A small 'photograph' print."""
    c = p.ctx
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    p.rect(-130, -105, 260, 210, "#ffffff", r=8, lw=6, alpha=alpha)
    base = "#c9a77c" if sepia else "#8ecae6"
    p.rect(-112, -88, 224, 150, base, r=4, ink=False, alpha=alpha)
    if kind == "rooftop":
        p.poly([(-112, 20), (-60, -30), (-10, 20)], "#8a6a45", ink=False, alpha=alpha)
        p.rect(-5, -20, 70, 80, "#a3835c", ink=False, alpha=alpha)
        p.poly([(-15, -20), (30, -60), (75, -20)], "#7a5c3a", ink=False, alpha=alpha)
        p.rect(-112, 30, 224, 32, "#9b7b52", ink=False, alpha=alpha)
    else:
        p.circle(-40, -20, 30, "#ffd166", ink=False, alpha=alpha)
        p.rect(10, -40, 80, 90, "#57cc99", ink=False, alpha=alpha)
    c.restore()


# ------------------------------------------------------------------ scenes
def draw_photo_hook(S):
    p, t = S.p, S.t
    bg_burst(S)
    host(S, 330, FLOOR + 20, 760, arms={"r": (40, 100), "l": (10, 10)}, expr="smile" if t < S.cue(1, 0) else "wow")
    # snap! phone + flash
    ph = pop(t, 0.05, 0.45)
    if ph > 0:
        phone(S.p, 720, 820, 0.8 * ph, rot=0.12)
    snap = S.cue(0, 0.55)
    if snap < t < snap + 0.35:
        p.glow(720, 760, 520, "#ffffff", 0.9 * (1 - (t - snap) / 0.35))
    k = pop(t, snap, 0.4)
    label_pill(S, "0.01 s", 720, 520, 64, "#2ec4b6", "#1e1b2e", scale=k)
    # 8 hours
    h = pop(t, S.cue(1, 0.25), 0.5)
    if h > 0:
        spin = (t - S.cue(1, 0.25)) * 3.0
        c = p.ctx
        c.save()
        c.translate(780, 360)
        c.scale(max(h, 1e-3), max(h, 1e-3))
        clock_face(p, 0, 0, 120, min(spin, 8.0))
        c.restore()
        label_pill(S, S.tr(S.shot.get("hours_label")) or "≈ 8 HOURS", 780, 540, 64, "#ff9f1c", "#1e1b2e", scale=h)


def draw_camera_obscura(S):
    p, t = S.p, S.t
    # outside (left) bright, dark room (right)
    p.vgrad(0, 0, 420, S.H, "#bde0fe", "#e9f5db")
    p.circle(170, 300, 60, "#ffd166", ink=False)
    p.rect(0, 1120, 420, 800, "#a7c957", ink=False)
    tree(p, 210, 1120, 1.0)
    p.rect(420, 0, S.W - 420, S.H, "#1d2240", ink=False)
    p.rect(400, 0, 50, S.H, "#6b4226", ink=True)
    # pinhole + light rays
    hx, hy = 425, 900
    p.rect(400, hy - 14, 50, 28, "#ffffff", ink=False)
    vis = clamp((t - 0.4) / 1.0)
    fade = 1.0
    if len(S.cues) > 3 and t > S.cue(3, 0.3):
        fade = clamp(1 - (t - S.cue(3, 0.3)) / 1.6)
    if vis > 0:
        for (sx, sy), (ex, ey) in (((210, 800), (790, 1035)), ((210, 1115), (790, 760))):
            a = vis * fade
            c = p.ctx
            c.move_to(sx, sy)
            c.line_to(hx, hy)
            c.line_to(ex, ey)
            c.set_source_rgba(1, 0.95, 0.6, 0.55 * a)
            c.set_line_width(10)
            c.stroke()
        # upside-down image on the back wall
        c = p.ctx
        c.save()
        c.translate(790, 960)
        c.scale(-0.85, -0.85)              # inverted (and mirrored) like a real camera obscura
        c.translate(-210, -880)
        c.push_group()
        tree(p, 210, 1120, 1.0)
        c.pop_group_to_source()
        c.paint_with_alpha(0.85 * vis * fade)
        c.restore()
    # labels / people
    k1 = pop(t, S.cue(0, 0.2), 0.45)
    label_pill(S, S.tr(S.shot.get("label1")), 740, 360, 46, "#ff9f1c", "#1e1b2e", scale=k1)
    if len(S.cues) > 2:
        k3 = pop(t, S.cue(2, 0.1), 0.45)
        if k3 > 0:
            rig.draw(p, 570, FLOOR + 60, 480, dict(t=t, blink=S.blink(), expr="smile", arms={"r": (70, 60)},
                                                   look=0.6), "scholar_baghdad")
            label_pill(S, S.tr(S.shot.get("label2")), 740, 460, 42, "#2ec4b6", "#1e1b2e", scale=k3)
    if fade < 1:
        big_digit(S, "?", 790, 900, 220, "#ff6b6b", alpha=1 - fade, outline=10)


def draw_first_photo(S):
    p, t = S.p, S.t
    # room wall + big window
    p.vgrad(0, 0, S.W, FLOOR, "#e8d5b5", "#f3e6cc")
    wx, wy, ww, wh = 380, 230, 620, 640
    # sky through window with the sun moving across (time-lapse during line 3)
    lapse = clamp((t - S.cue(2, 0.0)) / max(0.1, S.cue(2, 0.75) - S.cue(2, 0.0))) if len(S.cues) > 2 else 0
    sky = "#8ecae6" if lapse < 0.5 else "#f4a261"
    p.rect(wx, wy, ww, wh, sky, r=10)
    c = p.ctx
    c.save()
    c.rectangle(wx, wy, ww, wh)
    c.clip()
    sun_a = math.pi * (0.15 + 0.7 * lapse)
    p.circle(wx + ww / 2 - math.cos(sun_a) * 260, wy + 380 - math.sin(sun_a) * 300, 46, "#ffd166", ink=False)
    p.poly([(wx, wy + 520), (wx + 160, wy + 400), (wx + 320, wy + 520)], "#b08968", ink=False)
    p.rect(wx + 330, wy + 420, 170, 220, "#c9a27a", ink=False)
    p.poly([(wx + 310, wy + 420), (wx + 415, wy + 330), (wx + 520, wy + 420)], "#8d5a3b", ink=False)
    p.rect(wx, wy + 560, ww, 80, "#a7c957", ink=False)
    c.restore()
    p.rect(wx, wy, ww, wh, None, r=10, lw=10)
    p.line([(wx + ww / 2, wy), (wx + ww / 2, wy + wh)], INK, 8)
    # sill + camera pointing out
    p.rect(wx - 30, wy + wh, ww + 60, 40, "#8d5a3b", r=8)
    box_camera(p, wx + ww / 2 + 140, wy + wh - 60, 0.65)
    # inventor
    arms = {"r": (80, 30)} if t < S.cue(1, 0.3) else {"r": (55, 60)}
    rig.draw(p, 210, FLOOR + 30, 900, dict(t=t, blink=S.blink(0.4), expr="wow" if lapse > 0.95 else "smile",
                                            arms=arms, look=0.6), "inventor_1800s")
    k = pop(t, S.cue(0, 0.4), 0.45)
    label_pill(S, S.tr(S.shot.get("label")), 540, 1000 - 30, 48, "#ff9f1c", "#1e1b2e", scale=k)
    # clock spinning 8 hours
    if len(S.cues) > 2 and t > S.cue(2, 0.0):
        hk = pop(t, S.cue(2, 0.0), 0.4)
        c.save()
        c.translate(860, 1180)
        c.scale(max(hk, 1e-3), max(hk, 1e-3))
        clock_face(p, 0, 0, 95, 8 * lapse)
        c.restore()
    # the result: the first photograph
    r = pop(t, S.cue(2, 0.8) if len(S.cues) > 2 else 99, 0.6)
    if r > 0:
        p.glow(540, 560, 460 * r, "#ffd166", 0.6)
        photo_card(p, 540, 560, 1.6 * r, "rooftop", sepia=True, rot=-0.05)


def _paris_bg(S):
    p = S.p
    p.vgrad(0, 0, S.W, FLOOR, "#cfe8f7", "#eef6fb")
    for i, x in enumerate((-40, 300, 640)):
        p.rect(x, 380, 380, FLOOR - 380, ["#f1e3c6", "#e9d8b4", "#f4e8d0"][i], r=0)
        p.poly([(x - 10, 390), (x + 30, 300), (x + 350, 300), (x + 390, 390)], "#7d8597")
        for r_ in range(3):
            for k in range(3):
                p.rect(x + 50 + k * 110, 450 + r_ * 220, 70, 120, "#5c6b7a", r=6)
    p.rect(-20, FLOOR - 10, S.W + 40, S.H - FLOOR + 30, "#bfb6a6")


def draw_street_1838(S):
    p, t = S.p, S.t
    _paris_bg(S)
    ghost = clamp((t - S.cue(0, 0.75)) / 1.2)            # walkers fade out (too fast for the plate)
    rnd = random.Random(4)
    for i in range(5):
        x = (100 + i * 230 + t * (90 + i * 20) * (-1) ** i) % 1300 - 110
        a = 1 - ghost * 0.92
        if a > 0.05:
            c = p.ctx
            c.push_group()
            rig.draw(p, x, FLOOR + 10, 520, dict(t=t + i, blink=False, expr="smile", flip=i % 2 == 0),
                     rnd.choice(["gentleman_1800s", "lady_1800s", "inventor_1800s"]))
            c.pop_group_to_source()
            c.paint_with_alpha(a)
    # the man standing still + shoe shiner
    still = pop(t, S.cue(1, 0.35), 0.5) if len(S.cues) > 1 else 0
    if still > 0 or ghost > 0.5:
        rig.draw(p, 620, FLOOR + 30, 560, dict(t=t, blink=S.blink(), expr="smile", arms={"l": (10, 20)}),
                 "gentleman_1800s")
        rig.draw(p, 820, FLOOR + 30, 330, dict(t=t, blink=S.blink(1), expr="smile", arms={"l": (80, 40)}),
                 "worker_1800s")
        if still > 0:
            c = p.ctx
            c.set_dash([18, 12])
            p.circle(690, FLOOR - 230, 260 * still, None, lw=8)
            c.set_dash([])
    # sepia 'photograph' look once it's a photo
    sep = clamp((t - S.cue(0, 0.6)) / 0.8)
    if sep > 0:
        p.rect(0, 0, S.W, S.H, (0.55, 0.4, 0.2, 0.22 * sep), ink=False)
    k = pop(t, S.cue(0, 0.2), 0.45)
    label_pill(S, S.tr(S.shot.get("label")), 540, 330, 46, "#ff9f1c", "#1e1b2e", scale=k)
    if len(S.cues) > 2:
        f = pop(t, S.cue(2, 0.1), 0.5)
        label_pill(S, S.tr(S.shot.get("tag")), 540, 1000 - 30, 50, "#2ec4b6", "#1e1b2e", scale=f)


def draw_kodak(S):
    p, t = S.p, S.t
    bg_burst(S, "#fff8e6", "#ffe8b3", speed=0.1)
    k = pop(t, 0.1, 0.5)
    box_camera(p, 540, 700, 1.25 * max(k, 0.01), wood=False)
    rig.draw(p, 210, FLOOR + 30, 760, dict(t=t, blink=S.blink(), expr="smile", arms={"r": (70, 40)}), "lady_1800s")
    lab = pop(t, S.cue(0, 0.3), 0.45)
    label_pill(S, S.tr(S.shot.get("label")), 540, 400, 50, "#ff9f1c", "#1e1b2e", scale=lab)
    if len(S.cues) > 1:
        sl = pop(t, S.cue(1, 0.1), 0.5)
        p.text(S.tr(S.shot.get("slogan")), 660, 1040, 56, "#1e1b2e", scale=sl, maxw=620, font="baloo",
               weight="ExtraBold")
        # button presses -> photos fly out
        n = int(clamp((t - S.cue(1, 0.3)) / 0.5, 0, 6))
        for i in range(n):
            a = ease_out((t - S.cue(1, 0.3) - i * 0.5) / 0.8)
            photo_card(p, 560 + (i - 2.5) * 170 * a, 700 - 170 * a + (i % 2) * 60 * a, 0.5, "park", sepia=False,
                       rot=(i - 2.5) * 0.15 * a)


def draw_digital_1975(S):
    p, t = S.p, S.t
    p.vgrad(0, 0, S.W, FLOOR, "#e9edc9", "#fefae0")
    p.rect(-20, FLOOR - 10, S.W + 40, S.H - FLOOR + 30, "#bc8a5f")
    # toaster-sized camera on a bench
    p.rect(470, 980, 560, 30, "#8d5a3b", r=8)
    k = pop(t, 0.1, 0.5)
    c = p.ctx
    c.save()
    c.translate(750, 840)
    c.scale(max(k, 1e-3), max(k, 1e-3))
    p.rect(-230, -140, 460, 280, "#adb5bd", r=20)
    p.rect(-200, -110, 180, 120, "#495057", r=10)
    for j in range(4):
        p.rect(-190 + j * 42, -95, 30, 18, ["#2ec4b6", "#ffd166", "#ff6b6b", "#57cc99"][j], r=4, ink=False)
    p.circle(120, 0, 80, "#6c757d")
    p.circle(120, 0, 52, INK)
    p.rect(-200, 40, 180, 70, "#343a40", r=8)           # cassette tape
    p.circle(-150, 75, 18, "#adb5bd", ink=False)
    p.circle(-70, 75, 18, "#adb5bd", ink=False)
    c.restore()
    rig.draw(p, 220, FLOOR + 30, 880, dict(t=t, blink=S.blink(), expr="smile", arms={"r": (60, 50)}, look=0.6),
             "engineer_1970s")
    lab = pop(t, S.cue(0, 0.3), 0.45)
    label_pill(S, S.tr(S.shot.get("label")), 540, 330, 48, "#ff9f1c", "#1e1b2e", scale=lab)
    if len(S.cues) > 1:
        a = pop(t, S.cue(1, 0.05), 0.45)
        b = pop(t, S.cue(1, 0.55), 0.45)
        label_pill(S, "0.01 MP", 360, 500, 70, "#2ec4b6", "#1e1b2e", scale=a)
        label_pill(S, "23 s", 780, 500, 70, "#f3722c", "#1e1b2e", scale=b)
        if b > 0:
            prog = clamp((t - S.cue(1, 0.55)) / 2.3)
            p.rect(560, 590, 440, 34, "#ffffff", r=17)
            p.rect(564, 594, 432 * prog, 26, "#57cc99", r=13, ink=False)


def draw_photo_today(S):
    p, t = S.p, S.t
    bg_burst(S, "#eef7ff", "#d8ecff", speed=0.1)
    rnd = random.Random(2)
    n = int(clamp(t / 0.12, 0, 26))
    for i in range(n):
        x = rnd.uniform(80, 1000)
        y0 = rnd.uniform(-200, 300)
        y = y0 + (t - i * 0.12) * rnd.uniform(160, 260)
        photo_card(p, x, (y % 1500) + 150, 0.42, rnd.choice(["park", "rooftop"]), sepia=False,
                   rot=rnd.uniform(-0.4, 0.4))
    phone(p, 540, 820, 1.25, screen="#ffffff")
    for r_ in range(4):
        for k in range(3):
            col = ["#ffd166", "#57cc99", "#8ecae6", "#ff6b6b", "#cdb4db"][(r_ * 3 + k + int(t * 2)) % 5]
            p.rect(540 - 112 + k * 76, 820 - 200 + r_ * 100, 68, 90, col, r=6, ink=False)
    lab = pop(t, S.cue(0, 0.5), 0.5)
    label_pill(S, S.tr(S.shot.get("label")), 540, 330, 60, "#ff9f1c", "#1e1b2e", scale=lab)


def draw_outro_globe(S):
    p, t = S.p, S.t
    bg_burst(S, "#fff4e0", "#ffd8a8", speed=0.12)
    k = pop(t, 0.05, 0.6)
    if k > 0:
        hero = S.shot.get("hero", "camera")
        if hero == "camera":
            box_camera(p, 540, 450, 1.1 * k, wood=False)
        else:
            big_digit(S, str(hero), 540, 470, 340, "#ff9f1c", scale=k)
    badge = pop(t, S.cue(0, 0.5), 0.5)
    if badge > 0:
        globe(p, 540, 760, 105 * badge, t)
    host(S, 540, FLOOR + 330, 680, expr="smile", arms={"r": (150, 20), "l": (150, 20)})
    a = pop(t, S.cue(1, 0.0) if len(S.cues) > 1 else 99, 0.5)
    label_pill(S, S.tr(S.shot.get("ask")), 540, 930, 50, "#2ec4b6", "#1e1b2e", scale=a)


SCENES = {
    "photo_hook": draw_photo_hook, "camera_obscura": draw_camera_obscura, "first_photo": draw_first_photo,
    "street_1838": draw_street_1838, "kodak": draw_kodak, "digital_1975": draw_digital_1975,
    "photo_today": draw_photo_today, "outro_globe": draw_outro_globe,
}
SFX = {
    "photo_hook": [(0, 0.55, "sparkle"), (1, 0.25, "pop")],
    "camera_obscura": [(0, 0.2, "pop"), (1, 0.1, "sparkle"), (2, 0.1, "pop"), (3, 0.3, "swoosh")],
    "first_photo": [(0, 0.4, "pop"), (2, 0.0, "tap"), (2, 0.8, "sparkle")],
    "street_1838": [(0, 0.2, "pop"), (1, 0.35, "pop"), (2, 0.1, "boing")],
    "kodak": [(0, 0.3, "pop"), (1, 0.3, "tap"), (1, 0.45, "tap"), (1, 0.6, "tap")],
    "digital_1975": [(0, 0.3, "pop"), (1, 0.05, "pop"), (1, 0.55, "pop")],
    "photo_today": [(0, 0.5, "sparkle")],
    "outro_globe": [(0, 0.0, "sparkle"), (1, 0.0, "pop")],
}
