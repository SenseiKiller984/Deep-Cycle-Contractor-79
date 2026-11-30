"""End-to-end headless playthrough (drives the real game loop with synthetic input)."""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_scripted_playthrough(tmp_path):
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", DEEPCYCLE_DATA_DIR=str(tmp_path))
    proc = subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), "--smoke-test"], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=900)
    print(proc.stdout[-3000:])
    print(proc.stderr[-3000:])
    assert proc.returncode == 0
    assert "checks passed" in proc.stdout
