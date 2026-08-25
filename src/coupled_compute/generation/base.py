"""Interfaces for generation backends and semantic programs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.immutable import FrozenMap, freeze_json


@dataclass(frozen=True)
class GenerationOutput:
    text: str
    termination_reason: str
    cost: ComputeCost
    metadata: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        if not self.termination_reason:
            raise ValueError("termination_reason must be nonempty")
        object.__setattr__(self, "metadata", freeze_json(self.metadata))


class GenerationBackend(ABC):
    backend_id: str = "abstract"

    @abstractmethod
    def generate(self, prompt: str, *, seed: int, max_new_tokens: int) -> GenerationOutput:
        raise NotImplementedError

    def close(self) -> None:
        """Release model resources; mock backends have nothing to release."""



class GenerationProgram(ABC):
    program_id: str
    template_id: str
    template_hash: str

    @abstractmethod
    def render(self, problem: str) -> str:
        raise NotImplementedError

    def execute(
        self,
        backend: GenerationBackend,
        *,
        problem: str,
        seed: int,
        max_new_tokens: int,
    ) -> tuple[str, GenerationOutput]:
        prompt = self.render(problem)
        return prompt, backend.generate(prompt, seed=seed, max_new_tokens=max_new_tokens)
