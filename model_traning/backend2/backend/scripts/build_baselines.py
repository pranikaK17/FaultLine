# backend/scripts/build_baselines.py
# CLI wrapper — run from the repo root as:
#   python backend/scripts/build_baselines.py

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from training.build_baselines import run

if __name__ == "__main__":
    run()
