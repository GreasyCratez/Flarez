"""ctypes access to the engine; builds tests/shim.cpp into build/tmp/shim.dll when the sources are newer."""
import ctypes as C
import os
import subprocess
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT.parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.dont_write_bytecode = True
import spec                     # noqa: E402
from programs import PROGRAMS   # noqa: E402

SR = 44100
TMP = ROOT / 'build' / 'tmp'
TMP.mkdir(parents=True, exist_ok=True)
DLL = TMP / 'shim.dll'
SRCS = [ROOT / 'tests' / 'shim.cpp', ROOT / 'src' / 'fz_engine.h', ROOT / 'src' / 'fz_params.h']


def build():
    if DLL.exists() and DLL.stat().st_mtime > max(p.stat().st_mtime for p in SRCS):
        return
    zig = SDK / '.sdk-tools' / 'zigenv' / 'Lib' / 'site-packages' / 'ziglang' / 'zig.exe'
    cmd = [str(zig)]
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR='F:/zigcache', ZIG_LOCAL_CACHE_DIR=str(TMP / 'zc'), TMP=str(TMP), TEMP=str(TMP))
    subprocess.run(cmd + ['c++', '-O2', '-shared', '-std=c++17', '-I', str(SDK / 'framework'), str(SRCS[0]), '-o', str(DLL)], check=True, env=env)


build()
lib = C.CDLL(str(DLL))
lib.fz_new.restype = C.c_void_p
lib.fz_new.argtypes = [C.c_double]
for n, a in (('fz_del', []), ('fz_set', [C.c_int, C.c_float]), ('fz_get', [C.c_int]), ('fz_program', [C.c_int]), ('fz_reset', []),
             ('fz_on', [C.c_int, C.c_float]), ('fz_off', [C.c_int]), ('fz_stop', []), ('fz_plate', [C.c_int, C.c_int]),
             ('fz_clock', [C.c_float, C.c_int, C.c_double]), ('fz_run', [C.c_void_p, C.c_void_p, C.c_int]), ('fz_peek', [C.c_int, C.c_int, C.c_int])):
    getattr(lib, n).argtypes = [C.c_void_p] + a
lib.fz_peek.restype = C.c_float
lib.fz_get.restype = C.c_float
IX = {p: i for i, p in enumerate(spec.IDS)}


class Syn:
    def __init__(self, sr=SR, program=None, **kw):
        self.sr = sr
        self.h = lib.fz_new(sr)
        if program is not None:
            lib.fz_program(self.h, program)
        self.set(**kw)
        lib.fz_reset(self.h)

    def __del__(self):
        lib.fz_del(self.h)

    def set(self, **kw):
        for k, v in kw.items():
            lib.fz_set(self.h, IX[k], spec.value(k, v))

    def get(self, k):
        return lib.fz_get(self.h, IX[k])

    def on(self, *notes, vel=0.8):
        for n in notes:
            lib.fz_on(self.h, n, vel)

    def off(self, *notes):
        for n in notes:
            lib.fz_off(self.h, n)

    def stop(self):
        lib.fz_stop(self.h)

    def peek(self, what, a=0, b=0):
        return lib.fz_peek(self.h, what, a, b)

    def run(self, seconds, block=128):
        n = int(seconds * self.sr)
        l = np.zeros(n, np.float32)
        r = np.zeros(n, np.float32)
        for i in range(0, n, block):
            m = min(block, n - i)
            lib.fz_run(self.h, l[i:].ctypes.data, r[i:].ctypes.data, m)
        return l.astype(float), r.astype(float)


def loud(x, sr=SR):
    """Loudest 400 ms, dBFS."""
    w = int(0.4 * sr)
    c = np.concatenate([[0], np.cumsum(x * x)])
    if len(x) <= w:
        return 10 * np.log10(np.mean(x * x) + 1e-12)
    return 10 * np.log10(np.max(c[w:] - c[:-w]) / w + 1e-12)


def rms(x):
    return 10 * np.log10(np.mean(x * x) + 1e-12)
