"""paint.py - the print on the panel and on the key caps (3x), into <Plugin>/chassis/.   STUDY=Morsez python kit/paint.py"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geom as G  # noqa: E402
import header_mark  # noqa: E402
sys.path.insert(0, str(G.DIR))
import art  # noqa: E402

T, S = G.L.THEME, 3


def font(size, kind="semi"):
    if kind == "jura":
        f = ImageFont.truetype(str(HERE / "fonts/Jura-VF.ttf"), int(round(size * S)))
        f.set_variation_by_name("Bold")
        return f
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(str(HERE / "fonts" / name), int(round(size * S)))


def width(s, size, track=0.0, kind="semi"):
    f = font(size, kind)
    return sum(f.getlength(c) for c in s) / S + track * (len(s) - 1)


def text(d, x, y, s, size, fill, anchor="l", track=0.0, kind="semi"):
    f = font(size, kind)
    w = width(s, size, track, kind)
    cx = x - {"l": 0, "m": w / 2.0, "r": w}[anchor]
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="lm")
        cx += f.getlength(c) / S + track
    return w


def frame(im, box, title, colour, colour_flow=False):
    """a thin rounded box with its name in a black tab, centred on the top edge"""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([v * S for v in box], radius=9 * S, outline=T["line"], width=int(1.7 * S))
    w = width(title, 20, 1.6) + 30
    cx = (x0 + x1) / 2.0
    d.rounded_rectangle([(cx - w / 2) * S, y0 * S, (cx + w / 2) * S, (y0 + G.TAB_H) * S], radius=6 * S, fill=T["ink"])
    d.rectangle([(cx - w / 2) * S, y0 * S, (cx + w / 2) * S, (y0 + 8) * S], fill=T["ink"])
    text(d, cx, y0 + G.TAB_H / 2.0 - 0.5, title, 20, T["tabtext"], "m", 1.6)
    if colour_flow:
        art.flow(d, cx + w / 2 + 10, y0 + G.TAB_H / 2.0 + 1, S)


def scale(d, x, y, bipolar, steps):
    r = G.KNOB[0] * G.PPU
    few = 2 <= steps <= 12
    n = steps if few else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2.0 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or few
        centre = bipolar and n % 2 == 1 and i == n // 2
        p = [((x + q * math.sin(a)) * S, (y - q * math.cos(a)) * S) for q in (r + 5, r + (11 if centre else 9.5 if major else 7.5))]
        d.line(p, fill=T["ink"] if major else T["soft"], width=int((3.2 if centre else 2.2 if major else 1.5) * S))


def header(im, d, page):
    x = art.wordmark(d, 60, G.HEADER_Y, S) + 22
    text(d, x, G.HEADER_Y + 6, page.d["sub"], 22, T["soft"], "l", 0.3, "medium")
    header_mark.stamp(im, S, G.HEADER_Y, T["ink"])
    w = 0
    art.title(d, G.W - 62, G.HEADER_Y, page.id, S)


def board(d):
    """the bottom of the machine: joystick, black keyboard, drone buttons"""
    x0, y0, x1, y1 = G.STICK
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    text(d, cx, 369, "JOYSTICK", 20, T["ink"], "m", 1.4)
    text(d, 1167, 369, "DRONE VOICES", 20, T["ink"], "m", 1.0)
    for a in range(8):
        rx, ry = (82, 104) if a % 2 == 0 else (92, 116)
        px, py = cx + rx * math.sin(a * math.pi / 4), cy - ry * math.cos(a * math.pi / 4)
        if a % 2:
            d.ellipse([(px - 3.4) * S, (py - 3.4) * S, (px + 3.4) * S, (py + 3.4) * S], fill=T["ink"])
        else:
            q = [(px + s_ * math.sin(a * math.pi / 4 + t), py - s_ * math.cos(a * math.pi / 4 + t)) for s_, t in ((8, 0), (8, 2.2), (8, -2.2))]
            d.polygon([(u * S, v * S) for u, v in q], fill=T["ink"])
    d.rounded_rectangle([v * S for v in G.BOARD], 5 * S, fill=(40, 40, 42))
    for k in ("plate3", "plate10"):
        bx = G.PAGES[0].keys[k]["box"]
        m, t = (bx[0] + bx[2]) / 2.0, bx[3] + 9
        p = [(m, t), (m + 21, t + 34), (m - 21, t + 34)]
        d.line([(u * S, v * S) for u, v in p + p[:2]], fill=(244, 240, 232), width=int(3 * S), joint="curve")
    art.emblem(d, *G.EMBLEM, S, limb=(244, 240, 232))
    d.rounded_rectangle([v * S for v in G.SCREEN], 3 * S, fill=(44, 58, 196), outline=(14, 14, 18), width=2 * S)
    text(d, G.MID, 508, "SNAP", 20, (244, 240, 232), "m", 1.4)


def paint(page, ground, params, ids):
    im = ground.copy()
    header(im, ImageDraw.Draw(im), page)
    board(ImageDraw.Draw(im))
    for title, colour, box, _ in page.columns:
        frame(im, box, title, colour, page.id.split()[0] in ("NOISE", "OSC", "FILTER"))
    for box, title, colour in page.frames:
        frame(im, box, title, colour)
    d = ImageDraw.Draw(im)
    for c in page.cells:
        p = params[ids[c.pid]]
        if c.pid not in G.L.SWITCHES:
            scale(d, *c.knob, c.pid in G.L.BIPOLAR, len(p["choices"]))
        size, track = 22, 1.4
        room = c.box[2] - c.name[0] - (50 if c.jack else 2)
        while width(c.label, size, track) > room:
            size, track = size - 0.5, max(0.2, track - 0.3)
        assert size >= 20, (page.id, c.label)
        text(d, *c.name, c.label, size, T["ink"], "l", track)
    for x, y in page.jacks:
        art.jack_print(d, x, y, S)
    for x, y, lines in page.notes:
        for line in lines:
            strong = line.startswith("*")
            text(d, x, y, line.lstrip("*"), 22, T["ink"] if strong else T["soft"], "l", 1.0 if strong else 0.2, "semi" if strong else "medium")
            y += 30 if line else 14
    im.convert("RGB").save(G.CHASSIS / ("print_%s.png" % page.id.lower().replace(" ", "")))


def key_file(page, pid, on):
    return "key_%s_%s%s.png" % (page.id.lower().replace(" ", ""), pid.lower().replace(" ", ""), "_on" if on else "")


def key_print(page, pid, k, on):
    x0, y0, x1, y1 = k["box"]
    w, h = x1 - x0, y1 - y0
    base, ink = G.L.key_colours(k, on)
    im = Image.new("RGB", (w * S, h * S), base)
    d = ImageDraw.Draw(im)
    art.key_face(d, k, w, h, S, on, text)
    im.save(G.CHASSIS / key_file(page, pid, on))


if __name__ == "__main__":
    import json
    G.CHASSIS.mkdir(exist_ok=True)
    params = json.loads((G.DIR / "params.json").read_text(encoding="utf8"))["params"]
    ids = art.index(params)
    for n, page in enumerate(G.PAGES):
        paint(page, art.ground(S, n), params, ids)
        for pid, k in page.keys.items():
            for on in (False, True):
                key_print(page, pid, k, on)
    print("print:", G.NAME, len(G.PAGES), "pages")
