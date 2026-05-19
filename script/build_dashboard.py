#!/usr/bin/env python3
"""Embed report JSON into the static dashboard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default=str(ROOT / "reports" / "demo_report.json"))
    parser.add_argument("--out", default=str(ROOT / "dashboard" / "report-data.js"))
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "window.ATR_REPORT = "
        + json.dumps(report, indent=2, sort_keys=True)
        + ";\n",
        encoding="utf-8",
    )
    print(f"wrote dashboard data to {out}")


if __name__ == "__main__":
    main()
