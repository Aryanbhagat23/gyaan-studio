"""Cartoon characters (front view, cut-out style) drawn with Cairo.

Coordinates are in character units: feet at y=0, top of head near y=-2.
A character is drawn with draw(p, x, y, height_px, pose) where pose holds:
  t, talk (0..1 mouth opening), blink, look (-1..1), expr, arms (dict), bob, flip.
"""
import math

from .paint import INK, rgb, shade

COSTUMES = {
    # modern host: teen girl, ponytail, round glasses, saffron hoodie, jeans
    "host": dict(skin="#e0ac69", hair="#231815", hair_style="ponytail", top="#ff9f1c", top2="#f3722c",
                 pants="#3d5a80", shoes="#ffffff", glasses=True, hoodie=True, brows="#231815"),
    "host_m": dict(skin="#c68642", hair="#1b1410", hair_style="short", top="#2ec4b6", top2="#239a8f",
                   pants="#2b2d42", shoes="#ffffff", hoodie=True, brows="#1b1410"),
    # ancient Indian villager: dhoti + vest
    "villager": dict(skin="#b87333", hair="#1b1410", hair_style="short", top="#a0522d", top2="#8b4513",
                     pants="#f4ead5", dhoti=True, shoes=None, bare_arms=True, brows="#1b1410"),
    # Brahmagupta (stylised scholar): grey beard, white robe, saffron shawl
    "scholar_india": dict(skin="#c68642", hair="#d9d9d9", hair_style="bald_side", beard="#e6e6e6", top="#f8f4ea",
                          top2="#e7dfcc", robe=True, shawl="#ff9f1c", tilak=True, shoes=None, brows="#e6e6e6"),
    # al-Khwarizmi (stylised): turban, beard, teal robe
    "scholar_baghdad": dict(skin="#d9a066", hair="#1b1410", hair_style="short", beard="#2b1d14", turban="#f5f0e6",
                            top="#2a9d8f", top2="#21867a", robe=True, shawl="#e9c46a", shoes=None, brows="#2b1d14"),
    # Fibonacci (stylised): red cap, red tunic
    "scholar_italy": dict(skin="#f1c27d", hair="#6b4226", hair_style="short", cap="#c1121f", top="#c1121f",
                          top2="#9b0e19", pants="#5c4033", tunic=True, shoes="#3b2a1a", brows="#6b4226"),
    "kid": dict(skin="#e0ac69", hair="#1b1410", hair_style="short", top="#57cc99", top2="#3fa37a", pants="#3d5a80",
                shoes="#ffffff", brows="#1b1410"),
    # 1820s French inventor (Niepce, stylised): dark green coat, white cravat, grey hair
    "inventor_1800s": dict(skin="#f1c27d", hair="#9e9e9e", hair_style="short", top="#2d4a3e", top2="#233a30",
                           pants="#3b3024", shoes="#1b1410", cravat="#ffffff", brows="#7a7a7a"),
    # 1830s Parisian gentleman (Daguerre, stylised): moustache, dark coat, top hat
    "gentleman_1800s": dict(skin="#f1c27d", hair="#3b2a1a", hair_style="short", top="#1f2a44", top2="#17203a",
                            pants="#2b2b2b", shoes="#1b1410", moustache="#3b2a1a", tophat="#1b1b1b", cravat="#e8e0cf",
                            brows="#3b2a1a"),
    # 1880s lady with a long dress and small hat
    "lady_1800s": dict(skin="#f1c27d", hair="#5c3a21", hair_style="long", top="#7b2d5b", top2="#5f2347", robe=True,
                       hat="#7b2d5b", shoes=None, brows="#5c3a21"),
    # 1970s engineer (Sasson, stylised): glasses, brown jacket, tie, big hair
    "engineer_1970s": dict(skin="#f1c27d", hair="#6b4226", hair_style="short", top="#8b5e3c", top2="#6e4a2f",
                           pants="#4a3b2a", shoes="#2b1d14", glasses=True, tie="#c1121f", moustache="#6b4226",
                           brows="#6b4226"),
    # shoe-shine boy, 1830s
    "worker_1800s": dict(skin="#e0ac69", hair="#3b2a1a", hair_style="short", top="#8d6e63", top2="#6d4c41",
                         pants="#4e342e", shoes="#2b1d14", cap="#5d4037", brows="#3b2a1a"),
}


def _arm_pts(sx, sy, a1, a2, l1=0.34, l2=0.31, side=1):
    """Shoulder at (sx, sy). a1: shoulder angle (deg, 0 = down, + = out/up), a2: elbow bend (deg)."""
    r1 = math.radians(a1) * side
    ex = sx + math.sin(r1) * l1
    ey = sy + math.cos(r1) * l1
    r2 = r1 + math.radians(a2) * side
    hx = ex + math.sin(r2) * l2
    hy = ey + math.cos(r2) * l2
    return (ex, ey), (hx, hy)


def draw(p, x, y, height_px, pose=None, costume="host", hold=None):
    """Draw a character with feet at (x, y). Returns the right-hand position in screen pixels."""
    pose = pose or {}
    C = COSTUMES[costume] if isinstance(costume, str) else costume
    t = pose.get("t", 0.0)
    S = height_px / 2.05
    c = p.ctx
    c.save()
    c.translate(x, y)
    c.scale(S * (-1 if pose.get("flip") else 1), S)
    old_lw = p.ink_w
    p.ink_w = 5.0 / S * 1.15
    lw = p.ink_w
    breathe = math.sin(t * 2.1) * 0.012 + pose.get("bob", 0.0)
    skin = C["skin"]
    # ---- shadow
    p.ellipse(0, 0, 0.42, 0.07, (0, 0, 0, 0.16), ink=False)
    # ---- legs / robe
    if C.get("robe"):
        p.poly([(-0.3, -1.22), (0.3, -1.22), (0.42, -0.06), (-0.42, -0.06)], C["top"], lw=lw)
        p.poly([(-0.42, -0.06), (0.42, -0.06), (0.38, -0.2), (-0.38, -0.2)], C["top2"], ink=False)
        for sx in (-1, 1):
            p.ellipse(sx * 0.15, -0.04, 0.12, 0.05, skin, lw=lw)
    else:
        for sx in (-1, 1):
            if C.get("dhoti"):
                p.poly([(sx * 0.02, -0.66), (sx * 0.24, -0.66), (sx * 0.22, -0.14), (sx * 0.04, -0.14)], C["pants"], lw=lw)
                p.capsule(sx * 0.13, -0.16, sx * 0.13, -0.05, 0.05, skin, lw=lw)
            else:
                p.capsule(sx * 0.12, -0.62, sx * 0.13, -0.1, 0.095, C["pants"], lw=lw)
            if C.get("shoes"):
                p.ellipse(sx * 0.15, -0.05, 0.13, 0.065, C["shoes"], lw=lw)
            elif not C.get("dhoti"):
                p.ellipse(sx * 0.15, -0.05, 0.11, 0.05, skin, lw=lw)
            else:
                p.ellipse(sx * 0.15, -0.04, 0.1, 0.045, skin, lw=lw)
    # ---- arms (behind torso for the back half: drawn after torso so they read clearly)
    arms = pose.get("arms", {})
    la = arms.get("l", (12, 10))
    ra = arms.get("r", (12, 10))
    if pose.get("talk_gesture", 0) > 0:
        g = pose["talk_gesture"]
        ra = (ra[0] + g * (35 + 18 * math.sin(t * 3.1)), ra[1] + g * (60 + 20 * math.sin(t * 2.3)))
    c.save()
    c.translate(0, breathe)
    # ---- torso
    top = C["top"]
    if C.get("tunic"):
        p.poly([(-0.27, -1.3), (0.27, -1.3), (0.36, -0.52), (-0.36, -0.52)], top, lw=lw)
        p.rect(-0.33, -0.66, 0.66, 0.06, "#3b2a1a", r=0.02, ink=False)
    elif not C.get("robe"):
        p.rect(-0.27, -1.31, 0.54, 0.74, top, r=0.14, lw=lw)
        if C.get("hoodie"):
            p.rect(-0.16, -0.86, 0.32, 0.14, C["top2"], r=0.05, lw=lw * 0.7)        # pocket
            p.line([(-0.06, -1.24), (-0.07, -1.05)], INK, lw * 0.6)
            p.line([(0.06, -1.24), (0.07, -1.05)], INK, lw * 0.6)
        if C.get("dhoti"):
            p.rect(-0.27, -0.7, 0.54, 0.1, "#f4ead5", r=0.03, lw=lw * 0.7)
    else:
        p.rect(-0.27, -1.31, 0.54, 0.4, top, r=0.14, ink=False)
    if C.get("shawl"):
        p.poly([(-0.27, -1.28), (-0.05, -1.3), (0.3, -0.8), (0.24, -0.62), (0.06, -0.78)], C["shawl"], lw=lw)
    if C.get("cravat"):
        p.poly([(-0.1, -1.31), (0.1, -1.31), (0.06, -1.12), (0.0, -1.06), (-0.06, -1.12)], C["cravat"], lw=lw * 0.8)
    if C.get("tie"):
        p.poly([(-0.035, -1.3), (0.035, -1.3), (0.05, -0.92), (0.0, -0.86), (-0.05, -0.92)], C["tie"], lw=lw * 0.7)
    # ---- arms
    hand_r = None
    for side, (a1, a2) in ((-1, la), (1, ra)):
        sx, sy = side * 0.26, -1.2
        (ex, ey), (hx, hy) = _arm_pts(sx, sy, a1, a2, side=side)
        sleeve = skin if C.get("bare_arms") else top
        p.capsule(sx, sy, ex, ey, 0.072, sleeve, lw=lw)
        p.capsule(ex, ey, hx, hy, 0.064, skin if C.get("bare_arms") else (C.get("top2") or top), lw=lw)
        p.circle(hx, hy, 0.072, skin, lw=lw)
        if side == 1:
            hand_r = (hx, hy)
    if hold:
        _draw_held(p, hold, hand_r, lw, t)
    # ---- neck + head
    tilt = pose.get("tilt", 0.0) + math.sin(t * 1.3) * 0.02
    c.save()
    c.translate(0, -1.33)
    c.rotate(tilt)
    p.rect(-0.07, -0.08, 0.14, 0.12, skin, r=0.04, lw=lw)
    c.translate(0, -0.3)
    _head(p, C, pose, lw, t)
    c.restore()
    c.restore()
    p.ink_w = old_lw
    # hand position in screen pixels
    hx, hy = hand_r
    sign = -1 if pose.get("flip") else 1
    c.restore()
    return (x + sign * hx * S, y + (hy + breathe) * S)


def _head(p, C, pose, lw, t):
    skin = C["skin"]
    hs = C.get("hair_style", "short")
    hair = C.get("hair", INK)
    # back hair
    if hs == "ponytail":
        p.ellipse(0.0, -0.05, 0.36, 0.38, hair, lw=lw)
        sw = math.sin(t * 2.0) * 0.05
        p.ellipse(0.34 + sw, 0.05, 0.12, 0.24, hair, lw=lw, rot=-0.4)
    elif hs == "long":
        p.rect(-0.37, -0.2, 0.74, 0.6, hair, r=0.2, lw=lw)
    # ears
    for sx in (-1, 1):
        p.ellipse(sx * 0.3, 0.02, 0.07, 0.09, skin, lw=lw)
    # face
    p.ellipse(0, 0, 0.31, 0.33, skin, lw=lw)
    # beard
    if C.get("beard"):
        p.poly([(-0.29, 0.02), (-0.24, 0.24), (-0.1, 0.4), (0.0, 0.44), (0.1, 0.4), (0.24, 0.24), (0.29, 0.02),
                (0.18, 0.14), (0.0, 0.17), (-0.18, 0.14)], C["beard"], lw=lw, smooth=True)
    # front hair / headwear
    if C.get("turban"):
        p.ellipse(0, -0.24, 0.36, 0.2, C["turban"], lw=lw)
        p.ellipse(0, -0.33, 0.3, 0.16, C["turban"], lw=lw)
        p.line([(-0.28, -0.26), (0.26, -0.36)], shade(C["turban"], 0.8), lw * 0.8)
    elif C.get("cap"):
        p.ellipse(0.02, -0.26, 0.36, 0.17, C["cap"], lw=lw)
        p.ellipse(0.2, -0.36, 0.2, 0.13, C["cap"], lw=lw)
        p.rect(-0.33, -0.22, 0.66, 0.08, shade(C["cap"], 0.75), r=0.04, lw=lw * 0.7)
    elif hs == "bald_side":
        for sx in (-1, 1):
            p.ellipse(sx * 0.27, -0.06, 0.07, 0.14, hair, lw=lw)
    elif hs in ("short", "ponytail", "long"):
        p.poly([(-0.31, -0.02), (-0.3, -0.22), (-0.16, -0.33), (0.05, -0.35), (0.24, -0.29), (0.32, -0.12),
                (0.31, 0.0), (0.2, -0.14), (0.02, -0.18), (-0.14, -0.12)], hair, lw=lw, smooth=True)
    if C.get("tophat"):
        p.rect(-0.36, -0.3, 0.72, 0.07, C["tophat"], r=0.03, lw=lw)
        p.rect(-0.24, -0.72, 0.48, 0.44, C["tophat"], r=0.04, lw=lw)
        p.rect(-0.24, -0.38, 0.48, 0.06, "#7a1f2b", ink=False)
    if C.get("hat"):
        p.ellipse(0.0, -0.3, 0.36, 0.08, C["hat"], lw=lw)
        p.ellipse(0.02, -0.38, 0.2, 0.12, C["hat"], lw=lw)
        p.circle(0.18, -0.42, 0.05, "#ffd166", lw=lw * 0.7)
    if C.get("tilak"):
        p.rect(-0.018, -0.2, 0.036, 0.1, "#e63946", r=0.018, ink=False)
    # eyes
    look = pose.get("look", 0.0)
    blink = pose.get("blink", False)
    expr = pose.get("expr", "smile")
    for sx in (-1, 1):
        ex, ey = sx * 0.11, -0.02
        if blink:
            p.line([(ex - 0.06, ey), (ex + 0.06, ey)], INK, lw * 1.1)
        else:
            big = 1.15 if expr == "wow" else 1.0
            p.ellipse(ex, ey, 0.068 * big, 0.085 * big, "#ffffff", lw=lw * 0.8)
            p.circle(ex + look * 0.025, ey + 0.01, 0.038, INK, ink=False)
            p.circle(ex + look * 0.025 + 0.013, ey - 0.006, 0.013, "#ffffff", ink=False)
        # brows
        by = ey - 0.13 - (0.03 if expr == "wow" else 0)
        tilt = {"think": 0.05 * sx, "sad": -0.04 * sx, "angry": -0.06 * sx}.get(expr, 0.0)
        p.line([(ex - 0.06, by + tilt), (ex + 0.06, by - tilt)], C.get("brows", INK), lw * 1.3)
        if C.get("glasses"):
            p.circle(ex, ey, 0.105, None, lw=lw * 0.8)
    if C.get("glasses"):
        p.line([(-0.005, -0.03), (0.005, -0.03)], INK, lw * 0.8)
    # nose
    p.line([(0.0, 0.03), (0.025, 0.08), (0.0, 0.09)], shade(skin, 0.7), lw * 0.7)
    if C.get("moustache"):
        for sx in (-1, 1):
            p.ellipse(sx * 0.06, 0.125, 0.07, 0.03, C["moustache"], lw=lw * 0.6, rot=sx * 0.25)
    # cheeks
    for sx in (-1, 1):
        p.ellipse(sx * 0.18, 0.1, 0.05, 0.03, (1.0, 0.45, 0.45, 0.35), ink=False)
    # mouth
    m = pose.get("talk", 0.0)
    my = 0.17
    if C.get("beard"):
        my = 0.15
    if m > 0.08:
        h = 0.03 + 0.08 * m
        p.ellipse(0, my + h * 0.3, 0.07 + 0.02 * m, h, "#7a1f2b", lw=lw * 0.8)
        p.ellipse(0, my + h * 0.75, 0.04, h * 0.35, "#e76f7a", ink=False)
    elif expr == "wow":
        p.ellipse(0, my + 0.02, 0.04, 0.05, "#7a1f2b", lw=lw * 0.8)
    else:
        c = p.ctx
        c.new_path()
        c.arc(0, my - 0.05, 0.08, math.radians(30), math.radians(150))
        c.set_source_rgba(*rgb(INK))
        c.set_line_width(lw * 0.9)
        c.stroke()


def _draw_held(p, what, hand, lw, t):
    hx, hy = hand
    if what == "phone":
        p.rect(hx - 0.09, hy - 0.26, 0.18, 0.3, "#2b2d42", r=0.03, lw=lw)
        p.rect(hx - 0.07, hy - 0.23, 0.14, 0.22, "#8ecae6", r=0.02, ink=False)
    elif what == "scroll":
        p.rect(hx - 0.03, hy - 0.32, 0.36, 0.3, "#f6e7c1", r=0.02, lw=lw)
        for k in range(4):
            p.line([(hx + 0.03, hy - 0.26 + k * 0.06), (hx + 0.27, hy - 0.26 + k * 0.06)], "#8d5a3b", lw * 0.5)
    elif what == "stone":
        p.ellipse(hx, hy - 0.06, 0.08, 0.06, "#9a8c98", lw=lw)
    elif what == "quill":
        p.line([(hx, hy), (hx + 0.12, hy - 0.32)], "#5c4033", lw * 0.8)
        p.ellipse(hx + 0.12, hy - 0.3, 0.04, 0.12, "#ffffff", lw=lw * 0.7, rot=0.35)
