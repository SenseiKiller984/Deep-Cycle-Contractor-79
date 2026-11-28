"""Build a standalone executable with PyInstaller.

    python scripts/build.py

Produces dist/DeepCycle-Contractor79.exe on Windows and dist/DeepCycle-Contractor79
on Linux. Build on each OS you want to ship for (PyInstaller does not cross-compile).
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "DeepCycle-Contractor79"


def main():
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("PyInstaller is not installed. Run:  python -m pip install -r requirements-dev.txt")
        return 1
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile",
        "--name", NAME,
        "--collect-submodules", "deepcycle",
        "--distpath", os.path.join(ROOT, "dist"),
        "--workpath", os.path.join(ROOT, "build"),
        "--specpath", os.path.join(ROOT, "build"),
    ]
    if sys.platform.startswith("win"):
        cmd.append("--windowed")  # no console window behind the game
    cmd.append(os.path.join(ROOT, "main.py"))
    print(" ".join(cmd))
    result = subprocess.call(cmd, cwd=ROOT)
    if result == 0:
        exe = NAME + (".exe" if sys.platform.startswith("win") else "")
        print(f"\nBuilt: {os.path.join(ROOT, 'dist', exe)}")
    return result


if __name__ == "__main__":
    sys.exit(main())
