"""Deterministic objective task manifests and family containment."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from coupled_compute.records.types import TaskRecord


def load_task_manifest(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("tasks"), list):
        raise ValueError("task manifest requires a tasks array")
    identifiers = [row.get("task_id") for row in payload["tasks"] if isinstance(row, dict)]
    if len(identifiers) != len(payload["tasks"]) or any(not isinstance(item, str) or not item for item in identifiers):
        raise ValueError("every task requires a nonempty task_id")
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("duplicate task IDs in manifest")
    return payload


def tasks_from_manifest(payload: Mapping[str, Any]) -> list[TaskRecord]:
    dataset_id = str(payload["dataset_id"])
    dataset_revision = str(payload["dataset_revision"])
    tasks = []
    for row in sorted(payload["tasks"], key=lambda item: item["task_id"]):
        tasks.append(
            TaskRecord(
                task_id=str(row["task_id"]),
                dataset_id=dataset_id,
                dataset_revision=dataset_revision,
                task_family=str(row["task_family"]),
                problem=str(row["problem"]),
                gold_answer=None if row.get("gold_answer") is None else str(row["gold_answer"]),
                reference_solution=None if row.get("reference_solution") is None else str(row["reference_solution"]),
                metadata=dict(row.get("metadata", {})),
            )
        )
    return tasks


def assert_family_containment(assignments: Mapping[str, list[TaskRecord]]) -> None:
    owner: dict[str, str] = {}
    for split, tasks in assignments.items():
        for task in tasks:
            existing = owner.setdefault(task.task_family, split)
            if existing != split:
                raise ValueError(
                    f"task family {task.task_family!r} crosses {existing!r} and {split!r}"
                )
