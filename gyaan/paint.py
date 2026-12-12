"""Drawing helpers on top of Cairo: flat colours, bold ink outlines, soft shadows,
easing curves, and text (via Pillow, so Hindi/Devanagari is shaped correctly)."""
import math
import os

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FONTS = os.path.join(ASSETS, "fonts")

INK = "#1e1b2e"
PALETTE = {
    "cream": "#fff4e0", "ink": INK, "saffron": "#ff9f1c", "orange": "#f3722c", "teal": "#2ec4b6",
    "coral": "#ff6b6b", "purple": "#6c5ce7", "gold": "#ffd166", "sky": "#8ecae6", "navy": "#23395b",
    "green": "#57cc99", "white": "#ffffff", "paper": "#f6e7c1", "brown": "#8d5a3b", "skin1": "#f1c27d",
    "skin2": "#e0ac69", "skin3": "#c68642", "skin4": "#8d5524",
}


def rgb(c, a=1.0):
    if isinstance(c, (tuple, list)):
        return (c[0], c[1], c[2], c[3] if len(c) > 3 else a)
    c = PALETTE.get(c, c).lstrip("#")
    return (int(c[0:2], 16) / 255, int(c[2:4], 16) / 255, int(c[4:6], 16) / 255, a)


def mix(c1, c2, u):
    a, b = rgb(c1), rgb(c2)
    return tuple(a[i] * (1 - u) + b[i] * u for i in range(4))


def shade(c, k):
    r, g, b, a = rgb(c)
    return (r * k, g * k, b * k, a)


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_back(x, s=1.7):
    x = clamp(x)
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def pop(t, start, dur=0.35):
    """0 before start, overshoot pop to 1."""
    return ease_back((t - start) / dur) if t > start else 0.0


# ------------------------------------------------------------------ painter
class Painter:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.ctx = cairo.Context(self.surface)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ink_w = 6.0
        self._text_cache = {}

    # -- frame
    def clear(self, color="cream"):
        c = self.ctx
        c.save()
        c.identity_matrix()
        c.set_source_rgba(*rgb(color))
        c.paint()
        c.restore()

    def to_array(self):
        self.surface.flush()
        buf = np.ndarray((self.H, self.W, 4), np.uint8, self.surface.get_data())
        return buf[..., [2, 1, 0]].copy()      # BGRA -> RGB

    # -- primitives (fill + ink outline)
    def _finish(self, fill, ink=True, lw=None, alpha=1.0, preserve=False):
        c = self.ctx
        if fill is not None:
            c.set_source_rgba(*rgb(fill, alpha) if isinstance(fill, str) else fill)
            if ink:
                c.fill_preserve()
            else:
                c.fill_preserve() if preserve else c.fill()
                if not preserve:
                    return
        if ink:
            c.set_source_rgba(*rgb(INK, alpha))
            c.set_line_width(lw or self.ink_w)
            c.stroke()
        elif fill is None:
            c.new_path()

    def rect(self, x, y, w, h, fill, r=0, ink=True, lw=None, alpha=1.0):
        c = self.ctx
        if r <= 0:
            c.rectangle(x, y, w, h)
        else:
            r = min(r, w / 2, h / 2)
            c.new_sub_path()
            c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
            c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
            c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
            c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
            c.close_path()
        self._finish(fill, ink, lw, alpha)

    def circle(self, x, y, r, fill, ink=True, lw=None, alpha=1.0):
        self.ctx.new_sub_path()
        self.ctx.arc(x, y, max(1e-4, r), 0, 2 * math.pi)
        self._finish(fill, ink, lw, alpha)

    def ellipse(self, x, y, rx, ry, fill, ink=True, lw=None, alpha=1.0, rot=0.0):
        c = self.ctx
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(max(1e-4, rx), max(1e-4, ry))
        c.new_sub_path()
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        self._finish(fill, ink, lw, alpha)

    def poly(self, pts, fill, ink=True, lw=None, alpha=1.0, closed=True, smooth=False):
        c = self.ctx
        if not pts:
            return
        if smooth and len(pts) > 2:
            self._smooth_path(pts, closed)
        else:
            c.move_to(*pts[0])
            for p in pts[1:]:
                c.line_to(*p)
            if closed:
                c.close_path()
        self._finish(fill, ink, lw, alpha)

    def _smooth_path(self, pts, closed):
        """Catmull-Rom through points."""
        c = self.ctx
        P = list(pts)
        n = len(P)
        c.move_to(*P[0])
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            p0 = P[(i - 1) % n] if (closed or i > 0) else P[i]
            p1, p2 = P[i], P[(i + 1) % n]
            p3 = P[(i + 2) % n] if (closed or i + 2 < n) else p2
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            c.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
        if closed:
            c.close_path()

    def line(self, pts, color=INK, lw=6, alpha=1.0, dash=None):
        c = self.ctx
        c.move_to(*pts[0])
        for p in pts[1:]:
            c.line_to(*p)
        c.set_source_rgba(*rgb(color, alpha))
        c.set_line_width(lw)
        if dash:
            c.set_dash(dash)
        c.stroke()
        c.set_dash([])

    def capsule(self, x0, y0, x1, y1, r, fill, ink=True, lw=None):
        """Rounded limb between two points."""
        c = self.ctx
        if ink:
            c.set_source_rgba(*rgb(INK))
            c.set_line_width(2 * r + 2 * (lw or self.ink_w) * 0.5 * 2)
            c.move_to(x0, y0)
            c.line_to(x1, y1)
            c.stroke()
        c.set_source_rgba(*rgb(fill))
        c.set_line_width(2 * r)
        c.move_to(x0, y0)
        c.line_to(x1, y1)
        c.stroke()

    def shadow(self, x, y, rx, ry=None, alpha=0.18):
        self.ellipse(x, y, rx, ry or rx * 0.22, (0, 0, 0, alpha), ink=False)

    def glow(self, x, y, r, color, alpha=0.5):
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        cr = rgb(color)
        g.add_color_stop_rgba(0, cr[0], cr[1], cr[2], alpha)
        g.add_color_stop_rgba(1, cr[0], cr[1], cr[2], 0)
        self.ctx.set_source(g)
        self.ctx.arc(x, y, r, 0, 2 * math.pi)
        self.ctx.fill()

    def vgrad(self, x, y, w, h, top, bottom):
        g = cairo.LinearGradient(0, y, 0, y + h)
        a, b = rgb(top), rgb(bottom)
        g.add_color_stop_rgba(0, *a)
        g.add_color_stop_rgba(1, *b)
        self.ctx.set_source(g)
        self.ctx.rectangle(x, y, w, h)
        self.ctx.fill()

    # -- text (Pillow -> cairo surface, cached)
    def text_surface(self, text, size, color=INK, font="baloo", weight="ExtraBold", outline=0, outline_color=INK,
                     maxw=None, align="center"):
        key = (text, int(size), str(color), font, weight, outline, str(outline_color), maxw, align)
        if key in self._text_cache:
            return self._text_cache[key]
        im = render_text(text, size, color, font, weight, outline, outline_color, maxw, align)
        arr = np.asarray(im).astype(np.float32) / 255.0
        a = arr[..., 3:4]
        prem = np.concatenate([arr[..., 2:3] * a, arr[..., 1:2] * a, arr[..., 0:1] * a, a], axis=2)
        data = (prem * 255).astype(np.uint8)
        h, w = data.shape[:2]
        stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
        buf = np.zeros((h, stride // 4, 4), np.uint8)
        buf[:, :w] = data
        surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, w, h, stride)
        self._text_cache[key] = (surf, w, h, buf)
        if len(self._text_cache) > 600:
            self._text_cache.pop(next(iter(self._text_cache)))
        return self._text_cache[key]

    def text(self, text, x, y, size, color=INK, anchor="mm", scale=1.0, alpha=1.0, rot=0.0, **kw):
        if not text or alpha <= 0.01 or scale <= 0.01:
            return 0, 0
        surf, w, h, _ = self.text_surface(text, size, color, **kw)
        c = self.ctx
        c.save()
        c.translate(x, y)
        if rot:
            c.rotate(rot)
        c.scale(scale, scale)
        ox = {"l": 0, "m": -w / 2, "r": -w}[anchor[0]]
        oy = {"t": 0, "m": -h / 2, "b": -h}[anchor[1]]
        c.set_source_surface(surf, ox, oy)
        c.paint_with_alpha(alpha)
        c.restore()
        return w * scale, h * scale


_FONT_CACHE = {}


def get_font(font, size, weight="ExtraBold"):
    key = (font, int(size), weight)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    files = {"baloo": "Baloo2.ttf", "inter": "Inter.ttf", "anton": "Anton-Regular.ttf", "deva": "NotoSansDevanagari.ttf"}
    path = os.path.join(FONTS, files.get(font, "Baloo2.ttf"))
    try:
        f = ImageFont.truetype(path, int(size), layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        f = ImageFont.truetype(path, int(size))
    if font in ("baloo", "inter", "deva"):
        try:
            f.set_variation_by_name(weight.encode() if isinstance(weight, str) else weight)
        except Exception:
            try:
                f.set_variation_by_name(b"Bold")
            except Exception:
                pass
    _FONT_CACHE[key] = f
    return f


def wrap_words(draw, text, font, maxw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if not cur or draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_text(text, size, color=INK, font="baloo", weight="ExtraBold", outline=0, outline_color=INK,
                maxw=None, align="center"):
    f = get_font(font, size, weight)
    tmp = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    lines = wrap_words(tmp, text, f, maxw) if maxw else text.split("\n")
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * 1.02)
    widths = [int(tmp.textlength(l, font=f)) for l in lines] or [1]
    pad = outline + 6
    W = max(widths) + 2 * pad
    H = lh * len(lines) + 2 * pad
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = tuple(int(v * 255) for v in rgb(color)[:3]) + (255,)
    oc = tuple(int(v * 255) for v in rgb(outline_color)[:3]) + (255,)
    for i, l in enumerate(lines):
        x = pad + {"center": (max(widths) - widths[i]) / 2, "left": 0, "right": max(widths) - widths[i]}[align]
        d.text((x, pad + i * lh), l, font=f, fill=fill, stroke_width=outline, stroke_fill=oc)
    return im
