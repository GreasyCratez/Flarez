"""Flarez's own drawings: the wordmark and corona loop, red arrows, the cream panel, the striped touch plates, the saw
lamps and the effect captions. The small switches, the stick and the white discs are rendered by kit/bake.py."""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import geom as G

HERE = Path(__file__).parent
IDS = json.loads((HERE / "ids.json").read_text())
INK, CREAM, RED = G.L.INK, G.L.CREAM, G.L.RED
FONTS = HERE.parent / "kit" / "fonts"
SHOW = {}
PROGRAM_MODE = [["volt1", "volt2", "volt4", "volt5"], ["frql", "resl", "blend", "vol"], ["lvl_d1", "lvl_d2", "lvl_d4", "lvl_d5"],
                ["lvl_n3", "lvl_n6", "lvl_va", "lvl_vb"]]
HOLD = ["hold1", "hold2", "nhold3", "hold4", "hold5", "nhold6"]
FXNAMES = [("Shimmer", "octave up", "size", "tone"), ("Octave Echo", "feedback", "time", "reverb"),
           ("Reverse Echo", "feedback", "length", "reverb"), ("Mod Echo", "feedback", "time", "depth"),
           ("Ring", "frequency", "movement", "reverb"), ("Crush", "rate", "bits", "tone"),
           ("Phase", "depth", "rate", "feedback"), ("Resonance", "ring time", "pitch", "reverb")]
# the live text never needs a caption for these
STRIP = (340, 56)


def index(params):
    assert len(IDS) == len(params)
    return {p: i for i, p in enumerate(IDS)}


def SKIP(pid):
    return False


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), int(round(size)))


def emblem(d, cx, cy, r, s=1, limb=INK, loop=RED):
    """a flare: a star's horizon with a tall leaning arch of fire standing on it"""
    big, oy = r * 1.9, cy + r * 2.25
    half = math.degrees(math.asin(r / big))
    edge = [(cx + big * math.cos(math.radians(a)), oy + big * math.sin(math.radians(a))) for a in (-90 - half + i * half / 15 for i in range(31))]
    d.polygon([(x * s, y * s) for x, y in edge + [(cx + r, cy + r), (cx - r, cy + r)]], fill=limb)

    def arch(x0, x1, c0, c1, width, colour):
        foot = lambda x: (cx + x * r, oy - math.sqrt(big * big - (x * r) ** 2) + r * .06)
        p = [foot(x0), (cx + c0[0] * r, cy + c0[1] * r), (cx + c1[0] * r, cy + c1[1] * r), foot(x1)]
        pts = [tuple(((1 - t) ** 3 * p[0][k] + 3 * (1 - t) ** 2 * t * p[1][k] + 3 * (1 - t) * t * t * p[2][k] + t ** 3 * p[3][k]) * s for k in (0, 1))
               for t in (i / 48 for i in range(49))]
        d.line(pts, fill=colour, width=max(1, int(r * width * s)), joint="curve")

    arch(-.5, .34, (-1.15, -1.0), (1.45, -1.45), .17, loop)
    arch(-.22, .12, (-.45, -.35), (.75, -.6), .13, (232, 118, 24) if loop == RED else loop)


LETTERS = {  # our own wide capitals, 5.4 x 4, each a list of strokes; every inner corner is rounded
    "F": [[(0, 4), (0, 0), (5, 0)], [(0, 2.05), (4.4, 2.05)]],
    "L": [[(0, 0), (0, 4), (4.8, 4)]],
    "A": [[(0, 4), (0, 0), (5.2, 0), (5.2, 4)], [(0, 2.5), (5.2, 2.5)]],
    "R": [[(0, 4), (0, 0), (5.2, 0), (5.2, 2.5), (0, 2.5)], [(3.2, 2.5), (5.3, 4)]],
    "E": [[(5, 0), (0, 0), (0, 4), (5, 4)], [(0, 2), (4.6, 2)]],
    "Z": [[(0, 0), (5.2, 0), (0, 4), (5.4, 4)]],
}


def rounded(pts, r):
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = [(a[k] - b[k]) for k in (0, 1)]
        v = [(c[k] - b[k]) for k in (0, 1)]
        lu, lv = math.hypot(*u), math.hypot(*v)
        q = min(r, lu / 2, lv / 2)
        p0, p1 = [b[k] + u[k] / lu * q for k in (0, 1)], [b[k] + v[k] / lv * q for k in (0, 1)]
        out += [tuple((1 - t) ** 2 * p0[k] + 2 * (1 - t) * t * b[k] + t * t * p1[k] for k in (0, 1)) for t in (i / 10 for i in range(11))]
    return out + [pts[-1]]


def word(d, x, y, text, unit, weight, colour, s=1, gap=1.5, last=None):
    for n, ch in enumerate(text):
        c = last if last and n == len(text) - 1 else colour
        for stroke in LETTERS[ch]:
            pts = [((x + px * unit) * s, (y + py * unit) * s) for px, py in (stroke if ch == "Z" else rounded(stroke, 1.1))]
            d.line(pts, fill=c, width=int(weight * s), joint="curve")
        x += (5.4 + gap) * unit
    return x - gap * unit


def wordmark(d, x, y, s):
    return word(d, x, y - 13, "FLAREZ", 6.6, 6.4, INK, s, 1.35, RED)


def title(d, right, y, name, s):
    """the page's name, set like the machine's second title: wide capitals over a rule"""
    f = font("Jura-VF.ttf", 30 * s)
    f.set_variation_by_name("Bold")
    track = 4.5 * s
    w = sum(f.getlength(c) for c in name) + track * (len(name) - 1)
    x = right * s - w
    for c in name:
        d.text((x, (y + 1) * s), c, font=f, fill=INK, anchor="lm", stroke_width=int(.5 * s), stroke_fill=INK)
        x += f.getlength(c) + track


def jack_print(d, x, y, s):
    """the dotted ring printed round a patch point"""
    for k in range(20):
        a = k * math.tau / 20
        px, py = x + 20 * math.cos(a), y + 20 * math.sin(a)
        d.ellipse([(px - 1) * s, (py - 1) * s, (px + 1) * s, (py + 1) * s], fill=INK)


def key_face(d, k, w, h, s, on, text):
    """the print on a touch plate, a drone button or the red Stop knob"""
    kind = k["kind"]
    ink = G.L.key_colours(k, on)[1]
    if kind == "plate":
        white = (255, 226, 190) if on else (244, 240, 232)
        d.rectangle([0, 0, w * s, h * s], fill=(120, 44, 10) if on else (44, 43, 44))
        y = 7
        while y < h - 6:
            d.rectangle([7 * s, y * s, (w - 7) * s, (y + 3) * s], fill=(255, 160, 64) if on else (196, 192, 182))
            y += 6
        d.rectangle([1 * s, 1 * s, (w - 1) * s - 1, (h - 1) * s - 1], outline=white, width=int(3.6 * s))
    elif kind == "drone":
        d.rectangle([(w / 2 - 1.5) * s, 4 * s, (w / 2 + 1.5) * s, 11 * s], fill=ink)
        text(d, w / 2, h / 2 + 3, k["text"], 32, ink, "m", 0, "bold")
    else:
        text(d, w / 2, h / 2, k["text"], 24, ink, "m", 0)


def arrow(d, x, y, s):
    pass


def flow(d, x, y, s):
    d.line([x * s, y * s, (x + 18) * s, y * s], fill=RED, width=int(2.4 * s))
    d.line([(x + 12) * s, (y - 5) * s, (x + 19) * s, y * s, (x + 12) * s, (y + 5) * s], fill=RED, width=int(2.4 * s))


def ground(s, n):
    """matte cream, with a little paper grain"""
    import numpy as np
    rng = np.random.default_rng(11 + n)
    w, h = G.W * s, G.H * s
    base = np.array(G.L.MATERIALS["panel"], float)
    a = (base[None, None, :] + rng.normal(0, 1.6, (h, w, 1))).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a).convert("RGBA")
    return im


def key_icon(d, pid, x, y, s, ink):
    pass


_SPRITES = None


def sprite(name, shadow=True):
    """a piece rendered by kit/bake.py on clear film; its shadow is added here"""
    global _SPRITES
    if _SPRITES is None:
        _SPRITES = Image.open(G.CHASSIS / "sprites.png").convert("RGBA")
    x, y, size = G.SPRITES[name]
    im = _SPRITES.crop((x - size // 2, y - size // 2, x + size // 2, y + size // 2))
    if not shadow:
        return im
    out = Image.new("RGBA", im.size)
    dark = Image.new("RGBA", im.size, (20, 12, 6, 0))
    dark.putalpha(im.getchannel("A").point(lambda v: int(v * .5)))
    out.alpha_composite(dark.filter(ImageFilter.GaussianBlur(2)), (2, 3))
    out.alpha_composite(im)
    return out


def button_face(on, cap):
    return sprite("button_on" if on else "button_off")


def toggle(on, cap):
    return sprite("lever_2" if on else "lever_0")


def three(n, cap, saws):
    return sprite("lever_%d" % n)


def lamp(mode, w=30, h=64):
    q = 3
    im = Image.new("RGBA", (30 * q, 64 * q))
    d = ImageDraw.Draw(im)
    fill = [(58, 24, 22), (236, 34, 26), (255, 176, 60)][mode]
    d.rounded_rectangle([4 * q, 4 * q, 26 * q, 60 * q], 3 * q, fill=fill)
    if mode:
        d.rounded_rectangle([9 * q, 8 * q, 14 * q, 56 * q], 2 * q, fill=tuple(min(255, v + 70) for v in fill))
    return im.resize((w, h), Image.LANCZOS)


def strip(frames):
    w, h = frames[0].size
    im = Image.new("RGBA", (w, h * len(frames)))
    for n, f in enumerate(frames):
        im.paste(f, (0, n * h))
    return im


def caption(side, k):
    """one line of the cartridge slot: what is loaded, and what X, Y and Z do to it"""
    q = 3
    w, h = 890, 33
    im = Image.new("RGBA", (w * q, h * q))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * q - 1, h * q - 1], 5 * q, fill=(24, 22, 20))
    bold, semi = font("TitilliumWeb-Bold.ttf", 22 * q), font("BarlowSemiCondensed-SemiBold.ttf", 25 * q)
    name, x, y, z = FXNAMES[k]
    d.text((16 * q, h * q / 2), side, font=bold, fill=(255, 150, 120), anchor="lm")
    d.text((100 * q, h * q / 2), name.upper(), font=bold, fill=CREAM, anchor="lm")
    for i, (letter, what) in enumerate(zip("XYZ", (x, y, z))):
        left = (350 + 182 * i) * q
        d.text((left, h * q / 2), letter, font=bold, fill=(255, 190, 124), anchor="lm")
        d.text((left + 28 * q, h * q / 2), what, font=semi, fill=CREAM, anchor="lm")
    return im.resize((w, h), Image.LANCZOS)


def live(page, K):
    d = ImageDraw.Draw(K.bg)
    x0, y0, x1, y1 = G.STICK
    K.pad("stkx", "stky", x0, y0, x1 - x0, y1 - y0, sprite("stick"))
    a, b, c, e = G.SCREEN
    K.text("snap", a + 2, b, c - a - 4, e - b, 25, (236, 240, 255), "horizontallyCentred")
    if page.id == "SKY":
        for c in page.columns[0][3]:
            v = int(c.pid[-1])
            K.picture("disc %d" % v, K.asset("disc_small.png", lambda: strip([sprite("disc_s0"), sprite("disc_s1")])), 2, "hold%d" % v, c.box[2] + 2, c.box[1] + 3)
        for c in page.columns[2][3]:                    # the five saws of each voice, as on the machine: red sounds, dark is muted
            v, x, y = int(c.pid[-1]), c.box[2] + 2, c.box[1] + 13
            d.rounded_rectangle([x, y, x + 80, y + 44], 4, fill=(18, 17, 17))
            for i in range(5):
                K.picture("saw %d %d" % (v, i + 1), K.asset("lamp_small.png", lambda: strip([lamp(n, 12, 36) for n in range(3)])), 3,
                          "md%d_%d" % (v, i + 1), x + 6 + 14 * i, y + 4)
    elif "voice" in page.d:
        v = page.d["voice"]
        big = lambda n: sprite("disc_b%d" % n)
        K.button("hold%d" % v, 1071, 74, big(0), big(1), shared="disc_big")
        f = font("BarlowSemiCondensed-SemiBold.ttf", 22)
        d.rounded_rectangle([1044, 210, 1228, 258], 5, fill=(18, 17, 17))
        for i in range(5):
            x = 1053 + 34 * i
            K.picture("lamp %d" % (i + 1), K.asset("lamp.png", lambda: strip([lamp(n, 30, 42) for n in range(3)])), 3, "md%d_%d" % (v, i + 1), x, 213)
            d.text((x + 15, 272), str(i + 1), font=f, fill=INK, anchor="mm")
        d.text((1136, 302), "red: saw  amber: light", font=font("BarlowSemiCondensed-Medium.ttf", 22), fill=INK, anchor="mm")
        d.text((1136, 329), "Pad %d plays it" % v, font=font("BarlowSemiCondensed-Medium.ttf", 22), fill=INK, anchor="mm")
    elif page.id == "SPACE":
        for n, (side, pid) in enumerate((("LEFT", "pgl"), ("RIGHT", "pgr"))):
            K.picture("caption " + pid, K.asset("caption_%s.png" % pid, lambda: strip([caption(side, k) for k in range(8)])), 8, pid, 348, 281 + 35 * n)
