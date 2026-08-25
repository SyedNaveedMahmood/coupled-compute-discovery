"""Immutable identity binding a run to spec, code, environment, and hardware."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from coupled_compute.hashing import canonical_hash
from coupled_compute.immutable import FrozenMap, freeze_json, thaw_json


@dataclass(frozen=True)
class RunIdentity:
    experiment_id: str
    spec_hash: str
    git_commit: str
    created_at_utc: str
    environment: Mapping[str, Any]
    hardware: Mapping[str, Any]

    def __post_init__(self) -> None:
        for name in ("experiment_id", "spec_hash", "git_commit", "created_at_utc"):
            if not getattr(self, name):
                raise ValueError(f"{name} must be nonempty")
        object.__setattr__(self, "environment", freeze_json(self.environment))
        object.__setattr__(self, "hardware", freeze_json(self.hardware))

    def to_dict(self) -> dict[str, Any]:
        content = {
            "experiment_id": self.experiment_id,
            "spec_hash": self.spec_hash,
            "git_commit": self.git_commit,
            "created_at_utc": self.created_at_utc,
            "environment": thaw_json(self.environment),
            "hardware": thaw_json(self.hardware),
        }
        return {**content, "run_identity_hash": canonical_hash({"identity_version": "run_identity_v1", **content})}
