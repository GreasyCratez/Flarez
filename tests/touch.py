"""Builds and runs tests/touch.cpp.  python tests/touch.py"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT.parents[1]
TMP = ROOT / 'build' / 'tmp'
TMP.mkdir(parents=True, exist_ok=True)
zig = SDK / '.sdk-tools' / 'zigenv' / 'Lib' / 'site-packages' / 'ziglang' / 'zig.exe'
env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR='F:/zigcache', ZIG_LOCAL_CACHE_DIR=str(TMP / 'zc'), TMP=str(TMP), TEMP=str(TMP))
exe = TMP / 'touch.exe'
subprocess.run([str(zig), 'c++', '-O2', '-std=c++17', '-I', str(SDK / 'framework'), str(ROOT / 'tests' / 'touch.cpp'), '-o', str(exe)], check=True, env=env)
sys.exit(subprocess.run([str(exe)]).returncode)
