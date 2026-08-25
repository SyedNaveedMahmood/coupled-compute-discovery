"""Append-only experiment-event ledger and derived Markdown view."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from coupled_compute.hashing import canonical_hash
from coupled_compute.immutable import FrozenMap, freeze_json, thaw_json
from coupled_compute.records.io import append_unique_jsonl, read_jsonl


MODES = frozenset({"ENGINEERING", "DISCOVERY", "MECHANISM", "REPLICATION", "CONFIRMATION"})
STATUSES = frozenset({"PLANNED", "RUNNING", "COMPLETE", "INVALID", "FAILED", "STOPPED", "SUPERSEDED"})


@dataclass(frozen=True)
class LedgerEvent:
    experiment_id: str
    created_at_utc: str
    mode: str
    status: str
    spec_hash: str
    question_ids: tuple[str, ...]
    summary: str
    compute: Mapping[str, Any]
    git_commit: str
    details: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for name in ("experiment_id", "created_at_utc", "spec_hash", "summary", "git_commit"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} must be a non-empty string")
        if self.mode not in MODES:
            raise ValueError(f"unknown mode: {self.mode}")
        if self.status not in STATUSES:
            raise ValueError(f"unknown ledger status: {self.status}")
        object.__setattr__(self, "question_ids", tuple(self.question_ids))
        if not self.question_ids:
            raise ValueError("question_ids must be nonempty")
        object.__setattr__(self, "compute", freeze_json(self.compute))
        object.__setattr__(self, "details", freeze_json(self.details))

    def to_dict(self) -> dict[str, Any]:
        content = {
            "experiment_id": self.experiment_id,
            "created_at_utc": self.created_at_utc,
            "mode": self.mode,
            "status": self.status,
            "spec_hash": self.spec_hash,
            "question_ids": list(self.question_ids),
            "summary": self.summary,
            "compute": thaw_json(self.compute),
            "git_commit": self.git_commit,
            "details": thaw_json(self.details),
        }
        return {"event_id": canonical_hash({"record_type": "ledger_event", **content}), **content}


def append_ledger_event(path: str | Path, event: LedgerEvent) -> bool:
    return append_unique_jsonl(path, event.to_dict(), id_field="event_id")


def read_ledger(path: str | Path) -> list[dict[str, Any]]:
    """Read all history, including the repository's legacy initialization row."""

    rows = read_jsonl(path)
    for index, row in enumerate(rows):
        if "event_id" not in row:
            required = {"experiment_id", "date", "mode", "status"}
            if not required.issubset(row):
                raise ValueError(f"Malformed legacy ledger row {index}")
            continue
        required = {"experiment_id", "created_at_utc", "mode", "status", "spec_hash", "question_ids", "summary", "compute", "git_commit", "details"}
        if not required.issubset(row):
            raise ValueError(f"Malformed ledger event row {index}")
        expected = canonical_hash({"record_type": "ledger_event", **{key: row[key] for key in required}})
        if row["event_id"] != expected:
            raise ValueError(f"Ledger event hash mismatch at row {index}")
    return rows


def render_markdown(rows: list[dict[str, Any]]) -> str:
    lines = [
        "# Experiment Ledger",
        "",
        "GENERATED/HUMAN-READABLE VIEW - do not treat this Markdown table as the authoritative machine record.",
        "",
        "The authoritative append-only record is `ledger/experiment_ledger.jsonl`.",
        "",
        "| event | experiment_id | time/date | mode | status | question_ids | summary | compute | commit |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        cells = [
            str(row.get("event_id", "legacy-init"))[:12],
            str(row["experiment_id"]),
            str(row.get("created_at_utc", row.get("date", ""))),
            str(row["mode"]),
            str(row["status"]),
            ", ".join(row.get("question_ids", [])),
            str(row.get("summary", row.get("headline_finding", ""))),
            str(row.get("compute", {})),
            str(row.get("git_commit", row.get("commit", "")))[:12],
        ]
        lines.append("| " + " | ".join(cell.replace("|", "/").replace("\n", " ") for cell in cells) + " |")
    lines.append("")
    return "\n".join(lines)


def regenerate_markdown(ledger_path: str | Path, markdown_path: str | Path) -> None:
    Path(markdown_path).write_text(render_markdown(read_ledger(ledger_path)), encoding="utf-8")
