"""Writes tools/Flarez/params.json and ids.json for the panel kit, from spec.py (values shown as on the MPC)."""
import json
import math
from pathlib import Path
import spec

HERE = Path(__file__).resolve().parent / 'Flarez'
NOTES = 'C C# D D# E F F# G G# A A# B'.split()


def law(v, lo, hi):
    return lo * (hi / lo) ** (v / 100)


def secs(s):
    return '%.0f ms' % (s * 1000) if s < .9995 else ('%.1f s' if s < 9.95 else '%.0f s') % s


def hz(h):
    return '%.2f Hz' % h if h < 9.95 else '%.0f Hz' % h if h < 999.5 else '%.1f kHz' % (h / 1000)


def note(m):
    k = math.floor(m + .5)
    c = math.floor((m - k) * 100 + .5)
    return '%s%d%s' % (NOTES[k % 12], k // 12 - 2, ' %+d' % c if c else '')


def shown(p):
    v, f = p['default'], p['fmt']
    if p['choices']:
        return p['choices'][int(v)]
    if f.startswith('tune'):
        i = int(f[4]) - 1
        lo, hi = [12, 35, 50, 64, 79][i], [43, 55, 71, 84, 98][i]
        return note(lo + (hi - lo) * v / 100)
    if f == 'npit': return note(12 + v * .88)
    if f == 'att': return secs(law(v, .002, 20))
    if f == 'aatt': return secs(law(v, .001, 10))
    if f == 'rel': return secs(law(v, .005, 30))
    if f == 'glide': return 'Off' if v <= 0 else secs(law(v, .005, 2))
    if f == 'nrate': return hz(law(v, .05, 30))
    if f == 'lrate': return hz(law(v, .02, 20))
    if f == 'srate': return hz(law(v, .1, 20))
    if f == 'cut': return hz(law(v, 30, 18000))
    if f == 'div': return '/%d' % (2 + int(v * .14 + .5))
    if f == 'lwave': return 'Triangle' if v >= 100 else 'Square' if v <= 0 else 'Tri %d%%' % v
    if f == 'pan': return 'C' if not v else '%s %d' % ('L' if v < 0 else 'R', abs(v))
    return ('%.*f %s' % (p['digits'], v, p['unit'])).strip()


def write():
    out = []
    for i, (pid, p) in enumerate(spec.params.items()):
        out.append(dict(index=i, name=p['name'], display=shown(p), default=(p['default'] - p['lo']) / (p['hi'] - p['lo']),
                        kind='choice' if p['choices'] else 'float', choices=p['choices']))
    (HERE / 'params.json').write_text(json.dumps(dict(params=out), indent=1) + '\n', newline='\n')
    (HERE / 'ids.json').write_text(json.dumps(spec.IDS) + '\n', newline='\n')


if __name__ == '__main__':
    write()
