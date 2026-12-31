"""geom.py - where everything sits (1280 x 628), worked out from <Plugin>/layout.py. Set STUDY=Morsez or Moorz.
Painter, Blender bake and skin all read this file. No packages needed, so Blender's Python can import it."""
import importlib.util
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = os.environ["STUDY"]
DIR = ROOT / NAME
_s = importlib.util.spec_from_file_location("layout", DIR / "layout.py")
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)

W, H, PPU, TILT, PANEL_Z, CHEEK = 1280, 628, 100.0, 15.0, 0.42, 24
CT = math.cos(math.radians(TILT))
KNOB, CAP, SWEEP = (0.25, 0.31), 0.56, 270.0
HEADER_Y, COL_TOP, COL_BOT, TAB_H = 25, 48, 353, 22
ROW0, PITCH, CELL_H, WIN_H = 70, 70, 69, 30
# the bottom of the machine, the same on every page: joystick, touch plates, six drone buttons
STICK = (30, 386, 212, 614)
BOARD = (218, 360, 1082, 622)
MID = 650
SCREEN = (MID - 52, 458, MID + 52, 492)
EMBLEM = (MID, 568, 29)
PLATE_W, PLATE_H, PLATE_STEP = 56, 196, 63


def strip_keys():
    keys = {}
    for k in range(12):
        x = 226 + PLATE_STEP * k if k < 6 else 1074 - PLATE_W - PLATE_STEP * (11 - k)
        y = 369 + (30, 14, 0, 14, 30, 46)[k if k < 6 else 11 - k]
        # side: the touch area reaches into the gap, so a finger between two plates still plays one
        keys["plate%d" % (k + 1)] = dict(box=(x, y, x + PLATE_W, y + PLATE_H), text="", kind="plate", side=3)
    for k, pid in enumerate(("hold1", "hold2", "nhold3", "hold4", "hold5", "nhold6")):
        x, y = 1093 + 81 * (k // 3), 387 + 79 * (k % 3)
        keys[pid] = dict(box=(x, y, x + 73, y + 70), text=str(k + 1), kind="drone")
    keys["stop"] = dict(box=(MID - 37, 374, MID + 37, 448), text="STOP", kind="stop")
    return keys
CHASSIS = DIR / "chassis"


class Cell:
    def __init__(self, pid, label, box, narrow, colour, size):
        self.pid, self.label, self.box, self.colour, self.size = pid, label, box, colour, size
        x0, y0, x1, y1 = box
        self.knob = (x0 + 42, y0 + 36)
        self.name = (x0 + 86, y0 + 20)
        self.window = (x0 + 77, y0 + 33, x1 - 2, y0 + 33 + WIN_H)     # where the live value is printed


class Page:
    """columns: [(title, colour, frame, [Cell or key name])]; every column is one Q-Link group"""
    def __init__(self, d):
        self.d, self.id = d, d["id"]
        x, w = d.get("x", 32), d.get("w", 298)
        self.columns, self.cells = [], []
        self.keys, self.jacks = strip_keys(), list(d.get("jacks", []))
        self.glasses, self.frames, self.notes = d.get("glasses", []), d.get("frames", []), d.get("notes", [])
        for c, (title, colour, items) in enumerate(d["cols"]):
            fx = x + (w + 8) * c
            col = []
            for r, it in enumerate(items):
                pid, label = it[0], it[1]
                o = it[2] if len(it) > 2 else {}
                y = ROW0 + PITCH * r
                if "key" in o:                          # a switch in a knob's place, still on its Q-Link
                    self.keys[pid] = dict(o["key"], box=(fx + 16, y + 26, fx + w - 16, y + 98), text=label)
                    col.append(pid)
                    continue
                zero = o.get("zero")                   # a small key right of the read-out
                right = fx + w - 4 - o.get("room", 0)
                if o.get("jack"):
                    self.jacks.append((fx + w - 34, y + 36))
                y = int(y)
                cell = Cell(pid, label, (fx + 4, y, right, y + CELL_H), w < 240, o.get("c", colour), o.get("size", 28))
                if zero:
                    self.keys[zero] = dict(box=(fx + w - 65, y + 51, fx + w - 13, y + 103), text="0", size=25)
                cell.jack = bool(o.get("jack"))
                self.cells.append(cell)
                col.append(cell)
            if d.get("fill", True):                     # an empty row holds three patch points, as on the machine
                for r in range(len(items), 4):
                    self.jacks += [(fx + w / 2 + (j - 1) * 62, int(ROW0 + PITCH * r) + 35) for j in range(3)]
            self.columns.append((title, colour, (fx, COL_TOP, fx + w, COL_BOT), col))


# pieces rendered on clear film, cut out by art.sprite(): centre x, centre y, size
SPRITES = dict(button_off=(80, 80, 66), button_on=(200, 80, 66), lever_0=(320, 80, 66), lever_1=(440, 80, 66), lever_2=(560, 80, 66),
               stick=(720, 90, 112), disc_s0=(860, 80, 66), disc_s1=(980, 80, 66), disc_b0=(140, 280, 130), disc_b1=(380, 280, 130))

PAGES = [Page(d) for d in L.PAGES]
