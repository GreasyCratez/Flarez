"""The Sounds tile and Track Edit icon: the front of the machine, the name big over the touch plates; the icon is the loop of fire."""
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
os.environ.setdefault('STUDY', 'Flarez')
for p in (ROOT.parents[1] / 'tools', TOOLS / 'kit', TOOLS / 'Flarez'):
    sys.path.insert(0, str(p))
import art  # noqa: E402
from skin_art import track_edit_icon  # noqa: E402

folder = ROOT / 'browser_images'
folder.mkdir(exist_ok=True)
CREAM = (236, 227, 210)
S = 4
tile = Image.new('RGB', (270 * S, 110 * S), CREAM)
d = ImageDraw.Draw(tile)
unit, gap = 6.3, 1.25
width = unit * (6 * 5.4 + 5 * gap)
art.word(d, (270 - width) / 2, 32, 'FLAREZ', unit, 7.6, art.INK, S, gap, art.RED)
for k, c in enumerate(((0, 110, 150), (0, 110, 150), (52, 140, 60), (232, 114, 22), (232, 114, 22), (232, 114, 22), (52, 140, 60), (196, 40, 30), (196, 40, 30))):
    x, y = 27 + 27 * k, 15
    d.ellipse(((x - 9) * S, (y - 9) * S, (x + 9) * S, (y + 9) * S), fill=(24, 23, 22))
    d.ellipse(((x - 6) * S, (y - 6) * S, (x + 6) * S, (y + 6) * S), fill=c)
    d.line((x * S, y * S, (x + 3.4) * S, (y - 4) * S), fill=(252, 250, 244), width=int(1.8 * S))
d.rectangle((0, 70 * S, 270 * S, 110 * S), fill=(40, 40, 42))
for k in range(12):
    x, y = (13 if k < 6 else 270 - 13 - 6 * 19 + 3) + 19 * (k % 6), 74 + (6, 3, 0, 3, 6, 9)[k if k < 6 else 11 - k]
    d.rectangle((x * S, y * S, (x + 16) * S, 120 * S), outline=(244, 240, 232), width=int(1.6 * S))
    for r in range(12):
        d.rectangle(((x + 3) * S, (y + 3 + 3 * r) * S, (x + 13) * S, (y + 4.4 + 3 * r) * S), fill=(186, 182, 172))
d.ellipse((127 * S, 76 * S, 143 * S, 92 * S), fill=(206, 40, 32), outline=(200, 200, 200), width=S)
tile.resize((270, 110), Image.LANCZOS).save(folder / 'soundsmode.png')

icon = Image.new('RGB', (220 * S, 220 * S), (206, 58, 30))
d = ImageDraw.Draw(icon)
d.ellipse((-40 * S, 172 * S, 260 * S, 472 * S), fill=art.INK)          # the star's horizon
d.arc((34 * S, 22 * S, 186 * S, 214 * S), 140, 40, fill=CREAM, width=11 * S)   # the loop of fire round the arrow
_, info = track_edit_icon(icon.resize((220, 220), Image.LANCZOS), folder / 'trackedit.png')
print('tile and icon', info)
