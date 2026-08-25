"""Conflict-detecting append-only JSONL and immutable artifact I/O."""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any

from coupled_compute.hashing import canonical_hash, canonical_json


class RecordConflictError(RuntimeError):
    pass


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    target = Path(path)
    if not target.exists():
        return []
    records: list[dict[str, Any]] = []
    identifiers: set[str] = set()
    with target.open("r", encoding="utf-8", newline="") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                raise ValueError(f"Blank line in append-only JSONL at {target}:{line_number}")
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Corrupt JSONL at {target}:{line_number}: {exc}") from exc
            if not isinstance(payload, dict):
                raise ValueError(f"Non-object JSONL row at {target}:{line_number}")
            record_id = payload.get("record_id") or payload.get("event_id")
            if isinstance(record_id, str):
                if record_id in identifiers:
                    raise RecordConflictError(f"Duplicate immutable ID {record_id!r} in {target}")
                identifiers.add(record_id)
            records.append(payload)
    return records


def append_unique_jsonl(
    path: str | Path,
    payload: dict[str, Any],
    *,
    id_field: str,
) -> bool:
    """Append once; identical resume is a no-op and conflicting reuse fails."""

    if not isinstance(payload.get(id_field), str) or not payload[id_field]:
        raise ValueError(f"payload requires a non-empty {id_field}")
    target = Path(path)
    existing = read_jsonl(target)
    for row in existing:
        if row.get(id_field) != payload[id_field]:
            continue
        if canonical_hash(row) == canonical_hash(payload):
            return False
        raise RecordConflictError(f"Conflicting {id_field} {payload[id_field]!r} in {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    encoded = canonical_json(payload) + "\n"
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def write_immutable_json(path: str | Path, payload: dict[str, Any]) -> bool:
    """Create once or verify exact logical identity; never overwrite."""

    target = Path(path)
    if target.exists():
        existing = json.loads(target.read_text(encoding="utf-8"))
        if canonical_hash(existing) == canonical_hash(payload):
            return False
        raise RecordConflictError(f"Refusing to overwrite immutable artifact {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True
