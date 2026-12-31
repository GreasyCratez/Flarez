"""Factory programs: (name, changes from the defaults). Choice values are written by name.
Every bank keeps a level in the mixer, so pads 1-6 sound in every program."""

_LO = [12, 35, 50, 64, 79]
_HI = [43, 55, 71, 84, 98]
BANKS = (1, 2, 4, 5)


def saws(k, *notes, **kw):
    """Tune bank k to MIDI notes; None mutes that saw."""
    d = {}
    for i, m in enumerate(notes):
        if m is None:
            d['md%d_%d' % (k, i + 1)] = 'Mute'
        else:
            d['tn%d_%d' % (k, i + 1)] = round(min(100.0, max(0.0, (m - _LO[i]) / (_HI[i] - _LO[i]) * 100)), 2)
    for n, v in kw.items():
        d['%s%d' % (n, k)] = v
    return d


def light(k, src, amt, *which):
    d = {'src%d' % k: src, 'lamt%d' % k: amt}
    for i in which:
        d['md%d_%d' % (k, i)] = 'Light'
    return d


def box(k, note, rate, depth, **kw):
    d = {'npit%d' % k: round((note - 12) / 0.88, 2), 'nrate%d' % k: rate, 'ndep%d' % k: depth}
    for n, v in kw.items():
        d['%s%d' % (n, k)] = v
    return d


def M(*parts, **kw):
    d = {}
    for p in parts:
        d.update(p)
    d.update(kw)
    return d


HOLD = lambda *v: {('hold%d' % k if k not in (3, 6) else 'nhold%d' % k): 'On' for k in v}
QUIET_KEYS = dict(wavea='Sine', waveb='Triangle', atka=55, atkb=60, rlsa=65, rlsb=65, lvl_va=40, lvl_vb=30)
LEAD = dict(lvl_d1=35, lvl_d2=30, lvl_d4=30, lvl_d5=25, lvl_va=80, lvl_vb=65, atka=10, atkb=10, rlsa=45, rlsb=45)
MINOR = M(saws(1, 24, 36, 55, 67, None), saws(2, 31, 43, 58, 70, None))

PROGRAMS = [
    ('Init', M(HOLD(1), saws(1, 36, 43, 55, 67, 79))),
    # dark beds
    ('Black Meadow', M(MINOR, HOLD(1, 2), QUIET_KEYS, att1=55, att2=60, frql=58, frqr=62, blend=45, drift=35, fxy=65)),
    ('Cellar Choir', M(saws(1, 31, 43, 50, 67, 79), saws(2, 36, 48, 55, 72, None), saws(4, 26, 38, 62, 65, None), HOLD(1, 2, 4), QUIET_KEYS,
                       frql=62, resl=35, frqr=66, resr=35, pgl='Shimmer', fxy=70, fxz=30, blend=50, att1=45, att2=50, att4=55)),
    ('Low Tide Engine', M(saws(1, 23, 35, 50, None, None, volt=12), saws(4, 28, 40, 52, None, None, volt=20), HOLD(1, 4), QUIET_KEYS,
                          light(1, 'LFO A', 4, 2, 3), lrata=12, frql=50, frqr=54, resl=40, dist=35, gain=45, pgr='Resonance', fxx=55, fxy=30, blend=30)),
    ('Slow Eclipse', M(MINOR, saws(5, 33, 45, 57, 76, 88), HOLD(1, 2, 5), QUIET_KEYS, light(5, 'Room', 6, 3, 4, 5), att1=65, att2=68, att5=72,
                       frql=55, frqr=55, modl=35, mscl='LFO A', lrata=8, blend=50, pgl='Shimmer', pgr='Mod Echo', fxx=50, fxy=72)),
    ('Iron Well', M(saws(2, 24, 36, 51, 66, 79, volt=60), saws(4, 29, 41, 56, None, None, volt=55), HOLD(2, 4), QUIET_KEYS,
                    frql=52, resl=55, frqr=49, resr=55, pgl='Resonance', fxx=60, fxy=35, fxz=55, blend=42, dist=30)),
    # bells
    ('Glass Bells', M(saws(4, 60, 55, 71, 79, 86, att=2, rel=62), saws(5, 43, 48, 67, 76, 91, att=3, rel=58), LEAD, wavea='Sine', waveb='Sine Tri',
                      octa='+1', octb='+2', atka=2, atkb=2, deca=52, decb=42, susa=0, susb=0, rlsa=58, rlsb=55, fm=18, pwb=30,
                      pgl='Shimmer', pgr='Octave Echo', fxx=42, fxy=55, fxz=45, blend=45, frql=90, frqr=90, drift=10)),
    ('Temple Copper', M(saws(1, 38, 45, None, None, None, att=4, rel=68), LEAD, wavea='Sine', waveb='Sine', octb='+1', tuneb=0.2, fm=55,
                        atka=2, atkb=2, deca=60, decb=48, susa=0, susb=0, rlsa=62, rlsb=58, pgr='Mod Echo', fxy=60, blend=38, frql=85, frqr=85)),
    ('Frozen Chimes', M(saws(5, 48, 52, 69, 81, 93, att=12, rel=50), saws(4, 52, 55, 64, 76, 88, att=5, rel=50),
                        seqto='Drone 4', g2='Off', g4='Off', srate=58, lvl_d4=65, lvl_d5=40, pgl='Octave Echo', fxx=55, fxy=58, fxz=55, blend=50,
                        wavea='Sine', waveb='Triangle', octa='+1', deca=55, susa=10, atka=3)),
    # sirens and birds
    ('Night Birds', M(box(3, 88, 48, 38, nfm='On', nam='On', ndiv=22), box(6, 81, 38, 30, nfm='On', nam='On', ndiv=45, nx10='x10', natt=20),
                      HOLD(3, 6), QUIET_KEYS, lvl_n3=45, lvl_n6=35, pan_n3=-60, pan_n6=65, pgl='Shimmer', pgr='Mod Echo', fxx=35, fxy=62, blend=48)),
    ('Harbour Siren', M(box(3, 67, 22, 16, nfm='On', nam='Off', nrng='High'), box(6, 60, 25, 20, nfm='On', nam='Off', ndiv=10), saws(1, 24, 36, 55, None, None),
                        HOLD(1, 3, 6), QUIET_KEYS, lvl_n3=42, lvl_n6=36, frql=66, frqr=66, resl=45, pgr='Reverse Echo', fxy=50, blend=35)),
    ('Space Monsters', M(box(3, 45, 62, 70, nfm='On', nam='On', ndiv=55), box(6, 52, 30, 85, nfm='On', ndiv=80, nx10='x10'), HOLD(3, 6), QUIET_KEYS,
                         lvl_n3=55, lvl_n6=45, pgl='Ring', pgr='Phase', fxx=45, fxy=40, fxz=40, frql=70, frqr=72, resl=50, resr=50, dist=25, blend=55)),
    ('Geiger Sparrows', M(box(3, 95, 78, 80, nfm='On', nam='On', ndiv=8), box(6, 72, 62, 75, nam='On', nnz=35), saws(2, 31, 43, 62, None, None), HOLD(2, 3, 6),
                          QUIET_KEYS, lvl_n3=38, lvl_n6=42, pgl='Octave Echo', fxx=38, fxy=45, blend=34, pan_n3=55, pan_n6=-55)),
    # wind and surf
    ('North Wind', M(box(3, 12, 10, 0, nnz=100, nam='Off', natt=50), box(6, 12, 8, 0, nnz=100, nam='Off', natt=55), HOLD(3, 6), QUIET_KEYS,
                     lvl_n3=62, lvl_n6=58, pan_n3=-55, pan_n6=55, frql=48, resl=70, typl='BP', frqr=56, resr=65, typr='BP', link='Off',
                     modl=55, mscl='Room', modr=45, mscr='LFO A', lrata=10, blend=40, pgl='Shimmer', pgr='Mod Echo', fxx=0)),
    ('Grey Surf', M(box(3, 12, 14, 92, nnz=100, nam='On'), box(6, 12, 9, 88, nnz=100, nam='On'), saws(1, 24, 36, 48, None, None, att=60), HOLD(1, 3, 6),
                    QUIET_KEYS, lvl_n3=60, lvl_n6=55, lvl_d1=50, pan_n3=-70, pan_n6=70, frql=58, frqr=60, blend=42, fxy=70)),
    ('Sand Storm', M(box(3, 36, 68, 55, nnz=80, nam='On', nfm='On'), box(6, 24, 20, 40, nnz=100, nam='On'), HOLD(3, 6), QUIET_KEYS, lvl_n3=55, lvl_n6=55,
                     frql=62, resl=55, frqr=58, resr=55, typr='BP', modl=40, mscl='LFO B', modr=40, mscr='Room', link='Off', lratb=22, pgl='Phase',
                     pgr='Resonance', fxx=50, fxy=25, dist=30, blend=40)),
    # slow bass
    ('Floorboard Sub', M(saws(1, 24, 36, None, None, None, att=30, rel=50), HOLD(), LEAD, wavea='Sine', waveb='Triangle', octa='-1', octb='-1', tuneb=0.08,
                         suba=60, atka=30, atkb=35, rlsa=52, rlsb=52, susa=90, susb=80, frql=55, frqr=55, blend=15, glide=40, fm=8)),
    ('Tar Pit', M(saws(2, 26, 38, 50, None, None, volt=25, att=25), LEAD, wavea='Saw', waveb='Pulse', octa='-2', octb='-1', tuneb=-0.1, suba=45, atka=28,
                  susa=85, susb=70, frql=44, frqr=46, resl=50, resr=50, modl=30, mscl='LFO A', lrata=18, dist=40, gain=40, blend=18, glide=45,
                  pwb=35, pwmb=40)),
    ('Whale Floor', M(saws(4, 23, 35, 59, None, None, att=55, rel=70), HOLD(4), LEAD, lvl_d4=55, wavea='Sine Tri', waveb='Sine', octa='-1', pwa=40, fm=22,
                      atka=45, atkb=45, rlsa=68, rlsb=68, glide=75, frql=50, frqr=52, pgl='Shimmer', pgr='Mod Echo', fxx=20, fxy=75, blend=45)),
    ('Basement Reactor', M(saws(1, 28, 40, 52, None, None, volt=70), saws(5, 28, 40, 64, None, None, volt=62), HOLD(1, 5), QUIET_KEYS, frql=55,
                           resl=60, frqr=55, resr=60, modl=45, mscl='Sequencer', modr=45, mscr='Sequencer', srate=38, dist=55, gain=50,
                           pgl='Crush', fxx=30, fxy=25, fxz=55, blend=28)),
    # playable leads
    ('Flare Lead', M(LEAD, wavea='Saw', waveb='Pulse', tuneb=0.12, susa=85, susb=75, frql=72, frqr=74, resl=35, resr=35, pwb=40, pwmb=45, lratb=50,
                     dist=25, pgl='Octave Echo', pgr='Mod Echo', fxx=38, fxy=52, fxz=25, blend=30, glide=20)),
    ('Reed Voice', M(LEAD, wavea='Skew', waveb='Triangle', pwa=30, pwma=35, lratb=52, octb='+1', susa=90, susb=60, atka=25, atkb=28, frql=66, frqr=68,
                     resl=45, resr=45, lvl_vb=45, blend=35, pgl='Mod Echo', fxz=45)),
    ('Sync Howler', M(LEAD, wavea='Saw', waveb='Saw', octb='+1', fm=62, susa=80, susb=80, glide=42, frql=76, frqr=76, dist=40, gain=45,
                      pgr='Reverse Echo', fxx=30, fxy=48, blend=32)),
    ('Paper Flute', M(LEAD, wavea='Triangle', waveb='Sine', octa='+1', octb='+2', lvl_vb=30, atka=30, atkb=38, susa=85, susb=50, glide=25,
                      pgl='Shimmer', pgr='Mod Echo', fxx=25, fxy=60, blend=42, frql=80, frqr=80)),
    ('Octave Fuzz', M(LEAD, wavea='Pulse', waveb='Saw', octa='-1', pwa=28, suba=70, susa=90, susb=70, dist=80, gain=75, frql=64, frqr=66, resl=40,
                      pgl='Phase', fxx=60, fxy=30, fxz=50, blend=28)),
    ('Plate Zither', M(LEAD, plates='Free', pt3=-0.14, pt5=-0.3, pt8=0.02, pt10=-0.31, pt12=-0.12, wavea='Pulse', waveb='Saw', pwa=14, octb='+1',
                       atka=0, atkb=0, deca=58, decb=50, susa=22, susb=15, rlsa=50, rlsb=48, pgl='Resonance', pgr='Octave Echo', fxx=45, fxy=55,
                       fxz=40, blend=35, frql=82, frqr=82)),
    # sequences
    ('Five Lamps', M(saws(1, 36, 43, 55, 63, None, att=6, rel=36), saws(4, 24, 36, None, None, None), HOLD(4), seqto='Drone 1', ssync='1/8',
                     frql=60, frqr=62, resl=55, resr=55, modl=55, mscl='Sequencer', pgl='Octave Echo', pgr='Mod Echo', fxx=35, fxy=58, blend=34,
                     lvl_va=45, lvl_vb=35)),
    ('Clockwork Ash', M(saws(2, 31, 38, 57, 72, None, att=2, rel=30), HOLD(2), box(3, 40, 30, 0, nnz=60, natt=0, nrel=24, nam='Off'), seqto='Noise 3',
                        ssync='1/16', g2='Off', g5='Off', srate=68, lvl_n3=60, pgl='Crush', fxx=25, fxy=30, fxz=70, blend=30, modl=40,
                        mscl='Sequencer', frql=62, frqr=64)),
    ('Orbit Steps', M(saws(1, 29, 41, 53, 65, 81), HOLD(1), light(1, 'Sequencer', 58, 3, 4, 5), ssync='1/4', stages='4', s1=0, s2=58, s3=25, s4=100,
                      pgl='Reverse Echo', fxx=45, fxy=60, blend=40, frql=68, frqr=70)),
    ('Morse Lighthouse', M(box(3, 79, 45, 0, natt=0, nrel=20, nam='Off'), saws(4, 33, 45, 52, None, None), HOLD(4), seqto='Noise 3', ssync='1/8T',
                           stages='3', s1=30, s2=30, s3=75, lvl_n3=40, pgl='Octave Echo', fxx=48, fxy=62, fxz=55, blend=45)),
    ('Gate Garden', M(saws(5, 43, 47, 62, 71, 86, att=4, rel=40), saws(2, 31, 43, None, None, None), HOLD(2), seqto='Drone 5', ssync='1/8',
                      g3='Off', frql=58, frqr=60, resl=60, resr=60, modl=50, mscl='LFO A', lrata=26, pgl='Phase', pgr='Octave Echo', fxx=45,
                      fxy=56, blend=42)),
    # evolving pieces
    ('Sixty Second Dawn', M(saws(1, 24, 36, 55, 67, 83, att=60), saws(2, 31, 43, 59, 71, 86, att=66), saws(4, 36, 48, 62, 76, 91, att=72),
                            HOLD(1, 2, 4), QUIET_KEYS, light(4, 'LFO A', 3, 4, 5), lrata=4, frql=42, frqr=46, modl=75, mscl='LFO A', resl=30,
                            pgl='Shimmer', pgr='Mod Echo', fxx=55, fxy=75, blend=52, att1=45)),
    ('Tidal Clockwork', M(saws(1, 26, 38, 57, 65, None, volt=30), saws(5, 33, 45, 60, 74, 89), HOLD(1, 5), QUIET_KEYS, light(5, 'Noise 6', 14, 4, 5),
                          box(6, 30, 12, 60, nnz=45), nhold6='On', lvl_n6=38, frql=56, frqr=60, modl=40, mscl='LFO A', modr=40, mscr='LFO B', link='Off',
                          lrata=6, lratb=9, pgl='Reverse Echo', pgr='Shimmer', fxx=40, fxy=68, xsrc='Room', xamt=30, blend=48)),
    ('Wandering Stick', M(MINOR, HOLD(1, 2), QUIET_KEYS, light(1, 'Stick X', 2, 3, 4), light(2, 'Stick Y', 2, 3, 4), mscl='Stick X', mscr='Stick Y',
                          modl=50, modr=50, link='Off', frql=40, frqr=42, resl=50, resr=50, xsrc='Stick X', ysrc='Stick Y', xamt=40, yamt=30,
                          pgl='Shimmer', pgr='Phase', blend=46)),
    ('Long Red Loop', M(saws(2, 29, 41, 48, 65, 77), HOLD(2), LEAD, lvl_d2=50, wavea='Sine', waveb='Saw', loopa='On', loopb='On', atka=62, rlsa=66,
                        atkb=70, rlsb=58, deca=60, decb=55, octa='-1', octb='0', frql=55, frqr=58, pgl='Mod Echo', pgr='Shimmer', fxx=62, fxy=78,
                        blend=50)),
    ('Room Weather', M(saws(4, 31, 43, 55, 70, 82), saws(5, 36, 46, 63, 72, 84), box(3, 76, 14, 22, nfm='On', nam='On'), HOLD(3, 4, 5), QUIET_KEYS,
                       light(4, 'Room', 9, 2, 3, 4, 5), light(5, 'Noise 3', 5, 4, 5), lvl_n3=26, drift=60, frql=64, frqr=60, modl=30, mscl='Room',
                       pgl='Shimmer', pgr='Resonance', fxx=35, fxy=55, zsrc='Room', zamt=30, blend=46)),
    ('Solar Choir', M(saws(1, 36, 48, 60, 72, 84), saws(2, 40, 52, 64, 79, 88), saws(4, 31, 43, 55, 67, 91), saws(5, 33, 45, 57, 76, 93),
                      HOLD(1, 2, 4, 5), QUIET_KEYS, att1=48, att2=52, att4=55, att5=58, drift=45, frql=68, frqr=70, pgl='Shimmer', pgr='Mod Echo',
                      fxx=58, fxy=68, fxz=35, blend=55)),
]
