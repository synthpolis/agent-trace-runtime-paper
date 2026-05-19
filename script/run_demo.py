#!/usr/bin/env python3
"""Generate synthetic traces, replay policies, and build dashboard data."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args: list[str]) -> None:
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)


def main() -> None:
    run(["script/generate_synthetic_traces.py"])
    run(["script/run_replay.py"])
    run(["script/build_dashboard.py"])


if __name__ == "__main__":
    main()
