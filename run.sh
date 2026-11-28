#!/usr/bin/env bash
# Launch Deep-Cycle: Contractor 79 on Linux.
# First run creates a private virtual environment in .venv and installs pygame-ce.
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
if [ ! -x .venv/bin/python ]; then
    echo "Creating virtual environment (.venv)..."
    "$PY" -m venv .venv || {
        echo "Could not create a virtualenv. On Debian/Ubuntu: sudo apt install python3-venv"
        exit 1
    }
fi
if [ ! -f .venv/.deps-ok ] || [ requirements.txt -nt .venv/.deps-ok ]; then
    .venv/bin/python -m pip install --upgrade pip >/dev/null
    .venv/bin/python -m pip install -r requirements.txt
    touch .venv/.deps-ok
fi
exec .venv/bin/python main.py "$@"
