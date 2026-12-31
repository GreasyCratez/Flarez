"""The panel: paint -> bake (Blender) -> skin, then into ../skins/.
python tools/build_panel.py [--draft] [--no-bake] [--page NAME]     (kit/ is our copy of the panel kit, with coloured caps)"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe')
TMP = ROOT / 'build' / 'tmp'
TMP.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, STUDY='Flarez', PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1', MPC_SDK=str(ROOT.parents[1]),
           PYTHONPATH=str(TOOLS), TMP=str(TMP), TEMP=str(TMP))


def run(*args, **kw):
    r = subprocess.run([str(a) for a in args], cwd=TOOLS, env=env, **kw)
    if r.returncode:
        sys.exit((r.stdout or '')[-3000:] + (r.stderr or '')[-3000:] + 'failed: %s' % args[1])


run(sys.executable, 'params.py')
run(sys.executable, 'kit/paint.py')
if '--no-bake' not in sys.argv:
    pages = []
    for i, a in enumerate(sys.argv):
        if a == '--page':
            pages += ['--page', sys.argv[i + 1]]
    run(BLENDER, '-b', '--python-exit-code', '1', '-P', 'kit/bake.py', '--', *(pages or ['--all']), *(['--draft'] if '--draft' in sys.argv else []),
        capture_output=True, text=True, errors='replace')
if '--no-skin' not in sys.argv:
    run(sys.executable, 'kit/skin.py')
    out = ROOT / 'skins'
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(TOOLS / 'Flarez' / 'skins', out)
