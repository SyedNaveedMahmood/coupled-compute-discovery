"""One append-only bank per immutable research record family."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from coupled_compute.records.io import append_unique_jsonl, read_jsonl
from coupled_compute.records.schema import validate_record_payload
from coupled_compute.records.types import record_from_dict, record_to_dict


FAMILIES = frozenset({"tasks", "generations", "utilities", "verifications", "selections", "analyses"})
EXPECTED_TYPES = {
    "tasks": "task",
    "generations": "generation",
    "utilities": "utility",
    "verifications": "verification",
    "selections": "selection",
    "analyses": "analysis",
}


class RecordBank:
    def __init__(self, run_directory: str | Path, *, schema_path: str | Path) -> None:
        self.run_directory = Path(run_directory)
        self.schema_path = Path(schema_path)

    def path(self, family: str) -> Path:
        if family not in FAMILIES:
            raise ValueError(f"unknown record family: {family}")
        parent = "analysis" if family == "analyses" else "raw"
        return self.run_directory / parent / f"{family}.jsonl"

    def append(self, family: str, records: Iterable[object]) -> int:
        written = 0
        for record in records:
            payload = record_to_dict(record)
            if payload["record_type"] != EXPECTED_TYPES.get(family):
                raise ValueError(f"{payload['record_type']} record cannot enter {family} bank")
            payload["record_id"] = record.record_id  # type: ignore[attr-defined]
            validate_record_payload(payload, self.schema_path)
            written += int(append_unique_jsonl(self.path(family), payload, id_field="record_id"))
        return written

    def read_payloads(self, family: str) -> list[dict[str, Any]]:
        rows = read_jsonl(self.path(family))
        for row in rows:
            validate_record_payload(row, self.schema_path)
        return rows

    def read(self, family: str) -> list[object]:
        return [record_from_dict({key: value for key, value in row.items() if key != "record_id"}) for row in self.read_payloads(family)]

    def assert_exact_coverage(self, family: str, expected_ids: Iterable[str]) -> None:
        expected = set(expected_ids)
        observed = {str(row["record_id"]) for row in self.read_payloads(family)}
        missing = sorted(expected - observed)
        extra = sorted(observed - expected)
        if missing or extra:
            raise ValueError(f"{family} raw coverage mismatch: missing={missing}, extra={extra}")
