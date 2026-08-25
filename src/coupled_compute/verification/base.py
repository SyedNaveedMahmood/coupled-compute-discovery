"""Verifier interfaces that cannot receive objective labels or gold answers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.immutable import FrozenMap, freeze_json


@dataclass(frozen=True)
class VerifierInput:
    task_id: str
    problem: str
    candidate_id: str
    candidate_text: str


@dataclass(frozen=True)
class VerifierOutput:
    prompt_text: str
    scores: Mapping[str, float]
    verdict: str | None
    failure_state: str
    cost: ComputeCost
    metadata: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        object.__setattr__(self, "scores", freeze_json(self.scores))
        object.__setattr__(self, "metadata", freeze_json(self.metadata))


class Verifier(ABC):
    protocol: str
    verifier_id: str
    verifier_revision: str
    score_orientation: str
    prompt_hash: str

    @abstractmethod
    def measure(self, item: VerifierInput, *, seed: int) -> VerifierOutput:
        raise NotImplementedError

    def close(self) -> None:
        """Release model resources; mock verifiers have nothing to release."""
