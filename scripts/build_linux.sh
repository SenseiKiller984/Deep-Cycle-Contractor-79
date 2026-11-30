#!/usr/bin/env bash
# Build a standalone dist/DeepCycle-Contractor79 binary for Linux.
set -e
cd "$(dirname "$0")/.."
python3 -m pip install -r requirements-dev.txt
python3 scripts/build.py
