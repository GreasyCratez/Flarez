"""Flarez engine measurements. python tests/test.py [name ...]   (no name = all)."""
import sys
import time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import PROGRAMS, SR, Syn, lib, loud, rms, spec, IX   # noqa: E402

FAILS = []


def check(ok, text):
    print(('ok   ' if ok else 'FAIL ') + text)
    if not ok:
        FAILS.append(text)


def program(name, **kw):
    k = [n for n, _ in PROGRAMS].index(name)
    s = Syn(program=k, **kw)
    s.run(0.05)
    return s


def only(*chans, **kw):
    d = {'lvl_' + c: 0 for c, _ in spec.CHANS}
    d.update({'lvl_' + c: 80 for c in chans})
    d.update(blend=0, frql=100, frqr=100, res_=0) if False else d.update(blend=0, frql=100, frqr=100, resl=0, resr=0, drift=0)
    d.update(kw)
    return d


def spectrum(x):
    w = np.hanning(len(x))
    return np.abs(np.fft.rfft(x * w)), np.fft.rfftfreq(len(x), 1 / SR)


def peak_hz(x, lo=20, hi=20000):
    m, f = spectrum(x)
    sel = (f >= lo) & (f <= hi)
    i = np.argmax(np.where(sel, m, 0))
    a, b, c = np.log(m[i - 1:i + 2] + 1e-12)
    return f[i] + (f[1] - f[0]) * 0.5 * (a - c) / (a - 2 * b + c)


def t_silent():
    worst = 0
    for k, (name, _) in enumerate(PROGRAMS):
        s = Syn(program=k)
        l, r = s.run(1.0)
        worst = max(worst, np.abs(l).max(), np.abs(r).max())
    check(worst == 0, 'every program silent before the first key (peak %g)' % worst)
    s = Syn()
    s.run(2.0)
    s.set(hold2='On')
    l, _ = s.run(2.0)
    check(rms(l) > -40, 'a disc tap (one Hold) wakes it: %.1f dB' % rms(l))


def t_tune():
    want = [(16.35, 98.0), (61.7, 196.0), (146.8, 493.9), (329.6, 1046.5), (784.0, 2349.3)]
    for s_, (lo, hi) in enumerate(want):
        got = []
        for v in (0, 100):
            d = {'tn1_%d' % (s_ + 1): v, 'drift': 0, 'hold1': 'On', 'lamt1': 0}
            s = Syn(**d)
            s.on(60)
            s.run(0.6)
            got.append(s.peek(5, 0, s_))
        check(abs(got[0] / lo - 1) < .005 and abs(got[1] / hi - 1) < .005, 'saw %d tune %.1f .. %.1f Hz (want %.1f .. %.1f)' % (s_ + 1, *got, lo, hi))
    hz = []
    for v in (0, 50, 100):
        s = Syn(volt1=v, drift=0, hold1='On', tn1_3=50, lamt1=0)
        s.on(60)
        s.run(0.6)
        hz.append(s.peek(5, 0, 2))
    st = 12 * np.log2(np.array(hz) / hz[0])
    check(abs(st[1] + 12) < .1 and abs(st[2] + 24) < .1, 'Volt 0/50/100 moves all saws by %.1f / %.1f / %.1f semitones' % tuple(st))
    a = Syn(**only('d1', volt1=50, hold1='On'))
    b = Syn(**only('d1', volt1=100, hold1='On'))
    for s in (a, b):
        s.on(60)
    x, y = a.run(4)[0][SR:], b.run(4)[0][SR:]
    check(np.isfinite(y).all() and np.abs(y).max() < 1, 'Volt full (saws push each other) bounded, peak %.2f' % np.abs(y).max())
    s = Syn(snap='Minor', root='A', tn1_1=47, hold1='On', drift=0, lamt1=0)
    s.on(60)
    s.run(0.5)
    m = 69 + 12 * np.log2(s.peek(5, 0, 0) / 440)
    check(abs(m - round(m)) < .02 and (int(round(m)) - 9) % 12 in (0, 2, 3, 5, 7, 8, 10), 'Snap Minor in A lands on note %.2f' % m)


def everything(**kw):
    d = dict(fm=100, dist=100, gain=100, resl=100, resr=100, fxx=100, fxy=30, fxz=100, blend=100, vol=100, drift=100,
             nfm3='On', nfm6='On', ndep3=100, ndep6=100, nnz3=100, nnz6=60, loopa='On', hldb='On', lmula='x10', lratb=100, modl=100, modr=-100)
    for k in spec.BANKS:
        d.update({'volt%d' % k: 100, 'hold%d' % k: 'On', 'lamt%d' % k: 100, 'src%d' % k: 'LFO A'})
        d.update({'md%d_%d' % (k, i): 'Light' for i in range(1, 6)})
    d.update(nhold3='On', nhold6='On', seqto='Drone 1', ssync='1/16', xamt=100, yamt=-100, zamt=100)
    d.update({'lvl_' + c: 100 for c, _ in spec.CHANS})
    d.update(kw)
    return d


def t_bounded():
    worst = 0
    for pl, pr in (('Shimmer', 'Octave Echo'), ('Resonance', 'Reverse Echo'), ('Mod Echo', 'Phase'), ('Ring', 'Crush'), ('Shimmer', 'Shimmer'), ('Phase', 'Resonance')):
        s = Syn(**everything(pgl=pl, pgr=pr))
        s.on(96, 108, 24)
        for _ in range(6):
            l, r = s.run(10.0 if pl == 'Shimmer' else 3.0)
            assert np.isfinite(l).all() and np.isfinite(r).all()
            worst = max(worst, np.abs(l).max(), np.abs(r).max())
    check(worst < 1.0, 'everything at full, all effect pairs, up to 60 s: finite, peak %.3f' % worst)


def t_filter():
    base = only('va', wavea='Sine', hlda='On', susa=100, octa='-2', link='Off')
    lv = {}
    for res in (0, 100):
        for fc in (100, 60):
            s = Syn(**dict(base, resl=res, resr=res, frql=fc, frqr=fc))
            s.on(57)   # A at Octave -2: 55 Hz
            lv[res, fc] = rms(s.run(3)[0][SR:])
    check(abs(lv[100, 60] - lv[0, 60]) < 2.0, 'full resonance keeps the bass: 55 Hz %.1f dB at Res 0, %.1f at Res 100 (cutoff %.0f Hz)' % (lv[0, 60], lv[100, 60], 30 * 600 ** .6))
    out = {}
    for typ in ('LP', 'BP'):
        for n in (52, 96, 120):
            s = Syn(**dict(base, typl=typ, typr=typ, frql=50, frqr=50, octa='0'))
            s.on(n)
            out[typ, n] = rms(s.run(1.5)[0][SR // 2:]) - rms(Syn_ref(base, n))
    print('     cutoff 735 Hz, gain at 165 Hz / 2.1 kHz / 8.4 kHz: LP %.1f %.1f %.1f, BP %.1f %.1f %.1f dB' % tuple(out[t, n] for t in ('LP', 'BP') for n in (52, 96, 120)))
    check(out['LP', 52] > -2 and out['LP', 96] < -14 and out['LP', 120] < out['LP', 96] - 15 and out['BP', 52] < -6, 'LP and BP curves')


def Syn_ref(base, n):
    s = Syn(**dict(base, frql=100, frqr=100, octa='0'))
    s.on(n)
    return s.run(1.5)[0][SR // 2:]


def t_env():
    s = Syn(**only('d1', att1=50, rel1=50))
    lib.fz_on(s.h, 36, 0.8)
    want_a = 0.002 * 10000 ** .5
    t = 0
    while s.peek(2, 0) < 0.98 and t < 5:
        s.run(0.005)
        t += 0.005
    check(0.6 * want_a < t < 1.6 * want_a, 'drone attack %.2f s (knob says %.2f s)' % (t, want_a))
    lib.fz_on(s.h, 36, 0.8)   # latch: second tap lets go
    want_r = 0.005 * 6000 ** .5
    t = 0
    while s.peek(2, 0) > 0.01 and t < 10:
        s.run(0.005)
        t += 0.005
    check(0.6 * want_r < t < 1.6 * want_r, 'drone release to -40 dB %.2f s (knob says %.2f s)' % (t, want_r))
    s = Syn(loopa='On', atka=40, dec_=0) if False else Syn(loopa='On', atka=40, rlsa=30)
    s.on(60)
    s.off(60)
    v = []
    for _ in range(600):
        s.run(0.005)
        v.append(s.peek(4, 0))
    v = np.array(v)
    ups = int(((v[1:] > .5) & (v[:-1] <= .5)).sum())
    check(ups >= 3 and v.max() > .95, 'Loop: the envelope runs by itself, %d cycles in 3 s' % ups)
    s = Syn(**only('va', atka=30, deca=40, susa=50, rlsa=40))
    s.on(60)
    s.run(3)
    check(abs(s.peek(4, 0) - .5) < .02, 'ADSR sustain 50 %% holds at %.2f' % s.peek(4, 0))
    s.off(60)
    s.run(4)
    check(s.peek(4, 0) == 0, 'release reaches zero')


def t_seq():
    for bpm in (80, 120, 160):
        for playing in (0, 1):
            s = Syn(ssync='1/8', stages='4', s1=0, s2=33, s3=66, s4=100)
            lib.fz_clock(s.h, bpm, playing, 0.0)
            s.on(60)
            step, edges, t = s.peek(7), [], 0
            for i in range(int(4 * SR / 64)):
                s.run(64 / SR, 64)
                t += 64
                if s.peek(7) != step:
                    step = s.peek(7)
                    edges.append(t)
            got = np.diff(edges).mean() / SR
            want = 30 / bpm
            worst = np.abs(np.diff(edges) / SR - want).max()
            check(abs(got - want) < .001 and worst < .003, '1/8 at %d bpm %s: step %.4f s (want %.4f, worst error %.1f ms)' % (bpm, 'transport' if playing else 'stopped', got, want, 1000 * worst))


def click_ratio(s, change, seconds=0.6):
    """largest second difference around a change, against the steady sound before and after"""
    a = np.array(s.run(0.4))
    change()
    b = np.array(s.run(seconds))
    c = np.array(s.run(0.4))
    d2 = lambda x: np.abs(np.diff(x, 2, axis=1)).max()
    return d2(np.concatenate([a[:, -2:], b], 1)) / (max(d2(a), d2(c), d2(b[:, -SR // 5:])) + 1e-9), d2(b)


def t_click():
    base = only('va', 'vb', 'd1', wavea='Sine', waveb='Sine', hlda='On', hldb='On', susa=100, susb=100, md1_2='Mute', md1_3='Mute', md1_4='Mute',
                md1_5='Mute', tn1_1=20, hold1='On', blend=30, pgl='Mod Echo', frql=85, frqr=85, link='Off')
    bad, n, worst = [], 0, (0, '')
    skip = {'stop'} | {'plate%d' % i for i in range(1, 13)}
    for pid, p in spec.params.items():
        if pid in skip:
            continue
        values = [p['lo'], p['hi']] if not p['choices'] else list(range(len(p['choices'])))
        extra = {}
        if pid.startswith('src') or pid.startswith('lamt'):
            extra = dict(md1_1='Light', lamt1=60)
        if pid.endswith('src') or pid.endswith('amt'):
            extra = dict(xamt=50, yamt=50, zamt=50)
        s = Syn(**dict(base, **extra))
        s.on(60)
        s.run(1.5)
        for v in values[:4] + values[:1]:
            ratio, size = click_ratio(s, lambda: s.set(**{pid: v}), 0.25)
            n += 1
            if ratio > worst[0] and size > 0.01:
                worst = (ratio, '%s=%s' % (pid, v))
            if ratio > 2.5 and size > 0.01:
                bad.append('%s=%s x%.1f (%.3f)' % (pid, v, ratio, size))
    print('     %d control moves, worst ratio %.1f (%s)' % (n, *worst))
    check(not bad, 'no control move clicks' + ('' if not bad else ': %d over: %s' % (len(bad), bad[:14])))


def t_fxchange():
    names = spec.PROGS
    worst = 0
    s = Syn(**only('va', wavea='Sine', hlda='On', susa=100, blend=60, fxx=30, fxz=30))
    s.on(60)
    s.run(1.0)
    for name in names[1:] + names[:1]:
        for side in ('pgl', 'pgr'):
            ratio, size = click_ratio(s, lambda: s.set(**{side: name}), 0.3)
            if size > 0.01:
                worst = max(worst, ratio)
    check(worst < 2.5, 'effect program changes, worst step ratio %.1f' % worst)


def t_choices():
    for label, key, names, base in (
            ('waves', 'wavea', spec.params['wavea']['choices'], only('va', hlda='On', susa=100)),
            ('effect programs', 'pgl', spec.PROGS, only('va', 'vb', hlda='On', hldb='On', susa=100, susb=100, wavea='Saw', blend=45))):
        lv = []
        for name in names:
            s = Syn(**dict(base, **{key: name, 'pgr': name} if key == 'pgl' else {key: name}))
            s.on(60)
            lv.append(loud(s.run(4)[0]))
        print('     %s: %s' % (label, ', '.join('%s %.1f' % (a, b) for a, b in zip(names, lv))))
        check(np.ptp(lv) < 7, '%s within %.1f dB' % (label, np.ptp(lv)))
    seen = []
    for k, name in enumerate(spec.SOURCES):
        s = Syn(src1=name, lamt1=100, md1_3='Light', hold1='On', drift=0, box_=0) if False else Syn(src1=name, lamt1=100, md1_3='Light', hold1='On', drift=0, stkx=80, stky=20)
        s.on(60)
        v = []
        for _ in range(200):
            s.run(0.05)
            v.append(s.peek(1, k))
        seen.append('%s %.2f-%.2f' % (name, min(v), max(v)))
        check(max(v) > 0.05 and -0.01 <= min(v) and max(v) <= 1.01, 'source %s moves in 0..1: %.2f .. %.2f' % (name, min(v), max(v)))


def t_stop():
    for how in ('stop', 'loop'):
        s = program('Solar Choir') if how == 'stop' else program('Long Red Loop')
        s.on(60, 36)
        s.run(3)
        s.stop()
        s.run(0.05)
        l, r = s.run(8)
        check(max(np.abs(l).max(), np.abs(r).max()) == 0, 'all-notes-off ends %s program, tails gone' % ('a held' if how == 'stop' else 'a looping'))
    s = program('Solar Choir')
    s.on(60)
    l, _ = s.run(2)
    check(rms(l) > -40, 'the next key starts it again')


def t_pads():
    s = Syn(**only('d1', 'd2', att1=20, att2=20, rel1=20, rel2=20))
    s.on(36)
    s.off(36)
    s.run(1)
    a = s.peek(2, 0)
    s.on(36)
    s.off(36)
    s.run(2)
    check(a > .99 and s.peek(2, 0) < .01 and s.get('hold1') == 0, 'Latch on: tap on, tap off (and Hold follows)')
    s = Syn(**only('d1', att1=20, rel1=20, latch='Off'))
    s.on(36)
    s.run(1)
    a = s.peek(2, 0)
    s.off(36)
    s.run(2)
    check(a > .99 and s.peek(2, 0) < .01, 'Latch off: momentary')
    s = Syn(hold1='On')
    s.on(36)
    s.run(1)
    check(s.get('hold1') == 1 and s.peek(2, 0) > .9, 'first pad wakes a held drone without letting it go')
    for v, what in enumerate((2, 2, 3, 2, 2, 3)):
        s = Syn()
        s.on(36 + v)
        s.run(1.5)
        idx = [0, 1, 0, 2, 3, 1][v]
        check(s.peek(what, idx) > .5, 'pad %d gates drone %d' % (v + 1, [1, 2, 3, 4, 5, 6][v]))
    notes = list(range(0, 36, 5)) + list(range(42, 128, 3))
    dead = []
    for n in notes:
        s = Syn(**only('va', 'vb', atka=0))
        s.on(n)
        if rms(s.run(0.4)[0]) < -60:
            dead.append(n)
    check(not dead, 'no dead notes outside the drone pads (%d tried) %s' % (len(notes), dead[:6]))
    s = Syn(plates='Free', pt1=5.0)
    s.on(72)
    s.run(0.2)
    check(abs(s.peek(6, 0) - 77) < .01, 'Plates Free: C4 plays %.2f (offset +5)' % s.peek(6, 0))
    s = Syn(glide=60)
    s.on(48)
    s.run(0.3)
    s.off(48)
    s.on(72)
    s.run(0.02)
    mid = s.peek(6, 0)
    s.run(2)
    check(48 < mid < 70 and abs(s.peek(6, 0) - 72) < .1, 'Glide: %.1f then %.1f' % (mid, s.peek(6, 0)))
    s = Syn()
    lib.fz_plate(s.h, 4, 1)
    s.run(0.5)
    a = s.peek(4, 0)
    lib.fz_plate(s.h, 4, 0)
    s.run(8)
    check(a > .5 and s.peek(4, 0) == 0 and s.peek(6, 0) == 64, 'screen plate 5 plays E3 and lets go')


def t_programs():
    from level import chord
    rows, late = [], []
    for k, (name, _) in enumerate(PROGRAMS):
        row = []
        for note in (60, 36):   # one key, one pad
            s = Syn(program=k)
            s.run(0.05)
            s.on(note, vel=100 / 127)
            l, r = s.run(10.0)
            e = 10 * np.log10((10 ** (loud(l) / 10) + 10 ** (loud(r) / 10)) / 2)
            row += [e, max(np.abs(l).max(), np.abs(r).max())]
            if note == 60 and max(loud(l[:2 * SR]), loud(r[:2 * SR])) < -34:
                late.append(name)
        s = Syn(program=k)
        d = {p: s.get(p) for p in spec.IDS}
        row += list(chord(d))
        rows.append(row)
    a = np.array(rows)
    check(not late, '%d programs, all sound within 2 s from a key %s' % (len(PROGRAMS), late))
    check(np.ptp(a[:, 0]) <= 2, 'one held key: programs within %.1f dB' % np.ptp(a[:, 0]))
    check(np.ptp(a[:, 2]) <= 2, 'one held pad: programs within %.1f dB' % np.ptp(a[:, 2]))
    check(np.ptp(a[:, 4]) <= 4, 'held chord C2 G2 C3 E3: programs within %.1f dB (%.1f .. %.1f)' % (np.ptp(a[:, 4]), a[:, 4].min(), a[:, 4].max()))
    check(a[:, [1, 3, 5]].max() <= 0.9, 'no program peaks over 0.9 (worst %.2f)' % a[:, [1, 3, 5]].max())


def t_low():
    for notes in ((24, 24, 24, 24, 24), (24, 36, 36.07, 23.93, 24.1)):
        d = only('d1', hold1='On', drift=100, lamt1=0)
        lo, hi = [12, 35, 50, 64, 79], [43, 55, 71, 84, 98]
        d.update({'tn1_1': (24 - 12) / 31 * 100, 'tn1_2': (36 - 35) / 20 * 100, 'md1_3': 'Mute', 'md1_4': 'Mute', 'md1_5': 'Mute'})
        s = Syn(**d)
        s.on(60)
        s.run(1)
        x = s.run(30)[0]
        f = np.fft.rfft(x)
        f[int(200 * len(x) / SR):] = 0
        b = np.fft.irfft(f, len(x))
        w = [rms(b[i:i + 2 * SR]) for i in range(0, len(b) - 2 * SR + 1, 2 * SR)]
        check(min(w) > max(w) - 9, 'held low bank, 30 s: energy under 200 Hz between %.1f and %.1f dB' % (min(w), max(w)))
        break


def alias_db(x, f0):
    m, f = spectrum(x)
    p = m * m
    harm = np.zeros(len(f), bool)
    for h in range(1, int(SR / 2 / f0) + 1):
        harm |= np.abs(f - h * f0) < 8
    band = (f > 30) & (f < 16000)
    return 10 * np.log10(p[band & ~harm].sum() / p[band].sum() + 1e-15)


def t_alias():
    s = Syn(**only('d5', tn5_5=100, md5_1='Mute', md5_2='Mute', md5_3='Mute', md5_4='Mute', hold5='On', lamt5=0))
    s.on(60)
    s.run(0.5)
    x = s.run(2)[0]
    a = alias_db(x, s.peek(5, 3, 4))
    check(a < -22, 'drone saw at D7: aliases %.1f dB under the signal' % a)
    for name, w, note in (('saw', 'Saw', 96), ('pulse', 'Pulse', 96), ('saw with FM off, C5', 'Saw', 72)):
        s = Syn(**only('va', wavea=w, hlda='On', susa=100, octa='0'))
        s.on(note)
        a = alias_db(s.run(2)[0][SR // 2:], 440 * 2 ** ((note - 69) / 12))
        check(a < -22, 'oscillator %s note %d: aliases %.1f dB under the signal' % (name, note, a))


def t_unison():
    worst = 99
    for w in spec.params['wavea']['choices']:
        d = only('va', 'vb', wavea=w, waveb='Saw', hlda='On', hldb='On', susa=100, susb=100, pan_va=0, pan_vb=0)
        both, one = Syn(**d), Syn(**dict(d, lvl_vb=0))
        for s in (both, one):
            s.on(60)
        gain = rms(both.run(1.5)[0][SR // 2:]) - rms(one.run(1.5)[0][SR // 2:])
        worst = min(worst, gain)
    check(worst > 1.5, 'every wave adds to a saw in unison (smallest gain %.1f dB): no cancelling' % worst)


def t_repeat():
    s = Syn(**everything())
    s.on(48, 67)
    a = s.run(3)[0]
    lib.fz_reset(s.h)
    s.set(**{k: v for k, v in everything().items()})
    s.on(48, 67)
    b = s.run(3)[0]
    check(np.array_equal(a, b), 'same notes after a reset give the same samples')
    for rate in (48000, 96000):
        s = Syn(sr=rate, **everything())
        s.on(48)
        x = s.run(3)[0]
        check(np.isfinite(x).all() and np.abs(x).max() < 1, 'runs at %d Hz, peak %.2f' % (rate, np.abs(x).max()))


def t_cpu():
    worst = 0
    for name, kw in (('one drone bank', {}), ('all open, shimmer + mod echo', everything(pgr='Mod Echo', seqto='None')),
                     ('all open, phase + resonance', everything(pgl='Phase', pgr='Resonance', seqto='None'))):
        best = 9e9
        for _ in range(5):
            s = Syn(**kw)
            s.on(36, 60, 72)
            s.run(0.3)
            t = time.perf_counter()
            s.run(2)
            best = min(best, time.perf_counter() - t)
        worst = max(worst, best / 2)
        print('     %-30s %.2f %% of a core (best of 5, PC busy)' % (name, 50 * best))
    check(worst < .04, 'worst %.2f %% of a PC core (budget 4)' % (100 * worst))


ALL = [t_silent, t_tune, t_bounded, t_filter, t_env, t_seq, t_click, t_fxchange, t_choices, t_stop, t_pads, t_programs, t_low, t_alias, t_unison, t_repeat, t_cpu]
if __name__ == '__main__':
    pick = sys.argv[1:]
    for f in ALL:
        if not pick or f.__name__[2:] in pick:
            f()
    print('FAILS: %d' % len(FAILS))
    sys.exit(1 if FAILS else 0)
