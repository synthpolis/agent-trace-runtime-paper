"""Trace IO helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable


def append_ndjson(path: str | Path, record: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")


def read_ndjson(path: str | Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def write_json(path: str | Path, payload: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def iter_public_records(records: Iterable[dict[str, Any]]) -> Iterable[dict[str, Any]]:
    """Yield only records that are safe for dashboard/report publication."""
    blocked = {"raw_prompt", "raw_response", "messages", "content", "command_output"}
    for record in records:
        clean = {key: value for key, value in record.items() if key not in blocked}
        clean["raw_content_logged"] = False
        yield clean
