"""Flarez parameters (order is permanent) and the generator of src/fz_params.h.  python tools/spec.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
params = {}
SOURCES = ['Room', 'LFO A', 'LFO B', 'Stick X', 'Stick Y', 'Sequencer', 'Noise 3', 'Noise 6']
PROGS = ['Shimmer', 'Octave Echo', 'Reverse Echo', 'Mod Echo', 'Ring', 'Crush', 'Phase', 'Resonance']
OFFON = ['Off', 'On']
BANKS, BOXES, OSCS = (1, 2, 4, 5), (3, 6), ('a', 'b')
CHANS = [('d1', 'Drone 1'), ('d2', 'Drone 2'), ('n3', 'Noise 3'), ('va', 'Osc A'), ('vb', 'Osc B'), ('d4', 'Drone 4'), ('d5', 'Drone 5'), ('n6', 'Noise 6')]


def num(pid, name, d, lo=0, hi=100, unit='%', digits=0, fmt='', auto=True):
    params[pid] = dict(name=name, default=d, lo=lo, hi=hi, unit='' if fmt else unit, digits=digits, kind='float', choices=[], fmt=fmt, automate=auto)


def ch(pid, name, choices, d=0, auto=True):
    params[pid] = dict(name=name, default=d, lo=0, hi=len(choices) - 1, unit='', digits=0, kind='choice', choices=list(choices), fmt='', automate=auto)


num('vol', 'Master', 70)
# default tunings as MIDI notes, one chord per bank
_LO, _HI = [12, 35, 50, 64, 79], [43, 55, 71, 84, 98]
TUNE_DEF = {k: [round((n - lo) * 100 / (hi - lo), 2) for n, lo, hi in zip(notes, _LO, _HI)] for k, notes in
            {1: [36, 43, 55, 67, 79], 2: [31, 48, 60, 72, 84], 4: [24, 36, 52, 64, 79], 5: [43, 55, 67, 76, 91]}.items()}
for k in BANKS:
    for i in range(1, 6):
        ch('md%d_%d' % (k, i), 'D%d Saw %d' % (k, i), ['Mute', 'Saw', 'Light'], 1)
    for i in range(1, 6):
        num('tn%d_%d' % (k, i), 'D%d Tune %d' % (k, i), TUNE_DEF[k][i - 1], fmt='tune%d' % i)
    num('volt%d' % k, 'D%d Volt' % k, 0)
    num('att%d' % k, 'D%d Attack' % k, 35, fmt='att')
    num('rel%d' % k, 'D%d Release' % k, 55, fmt='rel')
    ch('hold%d' % k, 'D%d Hold' % k, OFFON)
    num('lamt%d' % k, 'D%d Light Amt' % k, 20)
    ch('src%d' % k, 'D%d Light Src' % k, SOURCES, 0)
num('drift', 'Drift', 25)
for k in BOXES:
    num('nrate%d' % k, 'N%d Rate' % k, 45, fmt='nrate')
    ch('nx10%d' % k, 'N%d Rate x10' % k, ['x1', 'x10'])
    num('ndep%d' % k, 'N%d Depth' % k, 50)
    num('ndiv%d' % k, 'N%d Divider' % k, 25, fmt='div')
    num('npit%d' % k, 'N%d Pitch' % k, 55, fmt='npit')
    ch('nrng%d' % k, 'N%d Range' % k, ['Low', 'High'], 1)
    num('nnz%d' % k, 'N%d Noise' % k, 0)
    ch('nfm%d' % k, 'N%d FM' % k, OFFON, 0)
    ch('nam%d' % k, 'N%d AM' % k, OFFON, 1)
    num('natt%d' % k, 'N%d Attack' % k, 30, fmt='att')
    num('nrel%d' % k, 'N%d Release' % k, 50, fmt='rel')
    ch('nhold%d' % k, 'N%d Hold' % k, OFFON)
for o in OSCS:
    u = o.upper()
    ch('wave' + o, u + ' Wave', ['Sine', 'Triangle', 'Saw', 'Pulse', 'Skew', 'Sine Tri'], 2 if o == 'a' else 3)
    ch('oct' + o, u + ' Octave', ['-2', '-1', '0', '+1', '+2', '+3'], 2)
    num('tune' + o, u + ' Tune', 0, -6, 6, 'st', 2)
    num('sub' + o, u + ' Sub', 0)
    num('pw' + o, u + ' Width', 50)
    num('pwm' + o, u + ' PWM', 0)
    num('atk' + o, u + ' Attack', 15, fmt='aatt')
    num('dec' + o, u + ' Decay', 50, fmt='rel')
    num('sus' + o, u + ' Sustain', 70)
    num('rls' + o, u + ' Release', 40, fmt='rel')
    ch('hld' + o, u + ' Hold', OFFON)
    ch('loop' + o, u + ' Loop', OFFON)
num('fm', 'FM A to B', 0)
num('glide', 'Glide', 0, fmt='glide')
PAN = dict(d1=-60, d2=-20, n3=40, va=-10, vb=10, d4=20, d5=60, n6=-40)
LVL = dict(d1=70, d2=60, n3=45, va=70, vb=55, d4=60, d5=50, n6=45)
for c, n in CHANS:
    num('pan_' + c, n + ' Pan', PAN[c], -100, 100, '', 0, 'pan')
    num('lvl_' + c, n + ' Level', LVL[c])
for s, n, src in (('l', 'L', 1), ('r', 'R', 2)):
    num('frq' + s, 'Filter ' + n, 82 if s == 'l' else 84, fmt='cut')
    num('res' + s, 'Res ' + n, 20)
    ch('typ' + s, 'Type ' + n, ['LP', 'BP'])
    num('mod' + s, 'Mod ' + n, 0, -100, 100)
    ch('msc' + s, 'Mod Src ' + n, SOURCES, src)
ch('link', 'Link', OFFON, 1)
num('dist', 'Dist', 0)
num('gain', 'Gain', 30)
ch('pgl', 'Program L', PROGS, 0)
ch('pgr', 'Program R', PROGS, 3)
num('fxx', 'FX X', 40)
num('fxy', 'FX Y', 55)
num('fxz', 'FX Z', 40)
for a, d in (('x', 1), ('y', 2), ('z', 0)):
    ch(a + 'src', 'Source ' + a.upper(), SOURCES, d)
for a in 'xyz':
    num(a + 'amt', 'Amount ' + a.upper(), 0, -100, 100)
num('blend', 'Blend', 40)
for s in ('a', 'b'):
    u = s.upper()
    num('lwav' + s, 'LFO %s Wave' % u, 100, fmt='lwave')
    num('lrat' + s, 'LFO %s Rate' % u, 35 if s == 'a' else 55, fmt='lrate')
    ch('lmul' + s, 'LFO %s Speed' % u, ['x1', 'x6', 'x10'])
num('stkx', 'Stick X', 50)
num('stky', 'Stick Y', 50)
ch('stages', 'Stages', ['3', '4', '5'], 2)
num('srate', 'Seq Rate', 45, fmt='srate')
ch('ssync', 'Seq Sync', ['Free', '1/2', '1/4', '1/8', '1/8T', '1/16'])
for i, v in enumerate([20, 60, 35, 85, 50], 1):
    num('s%d' % i, 'Step %d' % i, v)
for i in range(1, 6):
    ch('g%d' % i, 'Gate %d' % i, OFFON, 1)
ch('seqto', 'Gate To', ['None', 'Drone 1', 'Drone 2', 'Drone 4', 'Drone 5', 'Noise 3', 'Noise 6', 'Osc A', 'Osc B', 'All Drones'])
ch('snap', 'Snap', ['Off', 'Chromatic', 'Major', 'Minor', 'Minor Pent'])
ch('root', 'Root', ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])
ch('latch', 'Pad Latch', OFFON, 1)
ch('plates', 'Plates', ['Keys', 'Free'])
for i in range(1, 13):
    num('pt%d' % i, 'Plate %d' % i, 0, -12, 12, 'st', 2)
for i in range(1, 13):
    ch('plate%d' % i, 'Play %d' % i, ['-', 'Play'], auto=False)
ch('stop', 'Stop', ['-', 'Stop'], auto=False)
IDS = list(params)


def value(pid, v):
    p = params[pid]
    if isinstance(v, str):
        return float(p['choices'].index(v))
    return float(v)


def q(s):
    return '"%s"' % s


def write():
    from programs import PROGRAMS
    gfile = ROOT / 'tools' / 'gains.json'
    gains = json.loads(gfile.read_text()) if gfile.exists() else {}
    out = ['// Generated by tools/spec.py. Do not edit. Parameter order is permanent after release.', '#pragma once', '',
           'enum Param { %s, kNumParams };' % ', '.join('p_' + i for i in IDS), '',
           'struct ParamDef { const char* id; const char* name; const char* unit; float lo, hi, def; int digits, kind, numChoices; const char* const* choices; bool automate; const char* fmt; };']
    for pid, p in params.items():
        if p['choices']:
            out.append('static const char* const kCh_%s[] = {%s};' % (pid, ', '.join(map(q, p['choices']))))
    out.append('static const ParamDef kParams[kNumParams] = {')
    for pid, p in params.items():
        c = p['choices']
        out.append('    {%s, %s, %s, %sf, %sf, %sf, %d, %d, %d, %s, %s, %s},' % (
            q(pid), q(p['name']), q(p['unit']), float(p['lo']), float(p['hi']), float(p['default']), p['digits'], 2 if c else 0, len(c),
            'kCh_' + pid if c else 'nullptr', 'true' if p['automate'] else 'false', q(p['fmt'])))
    out.append('};')
    names, rows = [], []
    for name, changes in PROGRAMS:
        d = {i: float(params[i]['default']) for i in IDS}
        for k, v in changes.items():
            d[k] = value(k, v)
            assert params[k]['lo'] <= d[k] <= params[k]['hi'], (name, k, v)
        for k, v in gains.get(name, {}).items():
            d[k] = float(v)
        names.append(name)
        rows.append('    {%s},' % ', '.join('%gf' % d[i] if '.' in ('%g' % d[i]) else '%g.f' % d[i] for i in IDS))
    out += ['static constexpr int kNumPrograms = %d;' % len(names), 'static const char* const kProgramNames[kNumPrograms] = {%s};' % ', '.join(map(q, names)),
            'static const float kPrograms[kNumPrograms][kNumParams] = {'] + rows + ['};', '']
    (ROOT / 'src' / 'fz_params.h').write_text('\n'.join(out), newline='\n')
    print('params %d, programs %d' % (len(IDS), len(names)))


if __name__ == '__main__':
    write()
