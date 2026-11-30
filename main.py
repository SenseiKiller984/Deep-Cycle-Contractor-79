"""Launcher for Deep-Cycle: Contractor 79 (works on Windows and Linux).

    python main.py               play
    python main.py --windowed    force windowed mode
    python main.py --smoke-test  headless scripted playthrough (CI)
"""

from deepcycle.app import main

if __name__ == "__main__":
    main()
