"""Level every program: a held key (C3) and a held pad (1) within 1 dB of each other and of AIM. Writes tools/gains.json
(Master, and the mixer levels it had to move). Run, then tools/spec.py again."""
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
from lib import PROGRAMS, Syn, lib, loud, spec   # noqa: E402

AIM = -15.0
MIXER = ['lvl_' + c for c, _ in spec.CHANS]


def measure(set_, note):
    s = Syn(**set_)
    s.run(0.1)
    s.on(note, vel=0.8)
    l, r = s.run(10.0)
    return 10 * np.log10((10 ** (loud(l) / 10) + 10 ** (loud(r) / 10)) / 2), max(np.abs(l).max(), np.abs(r).max()), l, r


CHORD = (36, 43, 48, 52)   # what briefs/requests-2026-12-25-tools/choice_level.exe holds
CHORD_MID = -14.2


def chord(set_):
    """loudness and peak of the four-note chord: 48 kHz, velocity 100, transport running at 120"""
    s = Syn(sr=48000, **set_)
    lib.fz_clock(s.h, 120.0, 1, 0.0)
    s.run(0.5)
    s.on(*CHORD, vel=100 / 127)
    l, r = s.run(8.0)
    e = (l * l + r * r) / 2
    w = int(0.4 * 48000)
    c = np.concatenate([[0], np.cumsum(e)])
    return 10 * np.log10(np.max(c[w:] - c[:-w]) / w), max(np.abs(l).max(), np.abs(r).max())


def main():
    gains = {}
    worst = []
    for name, changes in PROGRAMS:
        g = {k: spec.params[k]['default'] for k in MIXER}
        g.update({k: v for k, v in changes.items() if k in MIXER})
        g['vol'] = 70.0
        held = any(changes.get('hold%d' % k) == 'On' for k in spec.BANKS)
        for it in range(7):
            st = dict(changes, **g)
            K, pk, _, _ = measure(st, 60)
            P, pp, _, _ = measure(st, 36)
            if abs(K - P) < 0.8 and abs((K + P) / 2 - AIM) < 0.5:
                break
            d = K - P
            if abs(d) >= 0.6:
                if d > 0:
                    for k in ('lvl_va', 'lvl_vb', 'lvl_n3', 'lvl_n6') if held else ('lvl_va', 'lvl_vb'):
                        if k.startswith('lvl_v'):
                            g[k] = float(np.clip(g[k] * 10 ** (-d / 36), 3, 100))
                elif held:
                    for k in ('lvl_va', 'lvl_vb'):
                        g[k] = float(np.clip(g[k] * 10 ** (-d / 30), 3, 100))
                else:
                    g['lvl_d1'] = float(np.clip(g['lvl_d1'] * 10 ** (d / 40), 8, 100))
            err = AIM - (K + P) / 2
            vol = g['vol'] * 10 ** (err / 40)
            if vol > 100:
                for k in MIXER:
                    g[k] = float(min(100, g[k] * vol / 100))
                vol = 100
            g['vol'] = float(max(5, vol))
        # a small trim towards the middle of the chord levels, too small to move a single key or pad out of line
        C, pc = chord(dict(changes, **g))
        trim = float(np.clip(0.4 * (CHORD_MID - C), -0.45, 0.45))
        if g['vol'] * 10 ** (trim / 40) <= 100:
            g['vol'] *= 10 ** (trim / 40)
            K, P, C = K + trim, P + trim, C + trim
        gains[name] = {k: round(float(v), 1) for k, v in g.items()}
        worst.append((K, P, C))
        print('%-18s key %6.1f  pad %6.1f  chord %6.1f  peak %.2f  vol %.0f' % (name, K, P, C, max(pk, pp, pc), g['vol']), flush=True)
    (ROOT / 'tools' / 'gains.json').write_text(json.dumps(gains, indent=1) + '\n', newline='\n')
    a = np.array(worst)
    print('key spread %.1f dB, pad spread %.1f dB, chord spread %.1f dB' % tuple(np.ptp(a[:, i]) for i in range(3)))


if __name__ == '__main__':
    main()
