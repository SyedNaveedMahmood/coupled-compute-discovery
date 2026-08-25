"""Selectors with objective labels unavailable except in explicit debug modes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import math
import random
from typing import Mapping


@dataclass(frozen=True)
class SelectionDecision:
    candidate_id: str
    score_evidence: dict[str, float]
    debug_only: bool = False


def _pool(candidate_ids: list[str]) -> list[str]:
    if not candidate_ids or len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError("candidate pool must be nonempty and unique")
    return sorted(candidate_ids)


class Selector(ABC):
    selector_id: str

    @abstractmethod
    def select(
        self,
        candidate_ids: list[str],
        scores: Mapping[str, float],
        *,
        seed: int,
    ) -> SelectionDecision:
        raise NotImplementedError


class ArgmaxSelector(Selector):
    selector_id = "argmax_v1"

    def select(self, candidate_ids: list[str], scores: Mapping[str, float], *, seed: int) -> SelectionDecision:
        del seed
        candidates = _pool(candidate_ids)
        if set(scores) != set(candidates):
            raise ValueError("argmax requires exact score coverage")
        if any(not math.isfinite(float(scores[item])) for item in candidates):
            raise ValueError("argmax scores must be finite")
        selected = min(candidates, key=lambda item: (-float(scores[item]), item))
        return SelectionDecision(selected, {item: float(scores[item]) for item in candidates})


class RandomSelector(Selector):
    selector_id = "random_v1"

    def select(self, candidate_ids: list[str], scores: Mapping[str, float], *, seed: int) -> SelectionDecision:
        del scores
        candidates = _pool(candidate_ids)
        selected = random.Random(seed).choice(candidates)
        return SelectionDecision(selected, {})


class DebugUtilitySelector:
    """Oracle/anti-oracle falsifier, impossible to construct accidentally."""

    def __init__(self, *, choose_correct: bool, allow_debug: bool) -> None:
        if not allow_debug:
            raise ValueError("utility-aware selectors are debug/analysis only")
        self.choose_correct = choose_correct
        self.selector_id = "oracle_debug" if choose_correct else "anti_oracle_debug"

    def select(self, candidate_ids: list[str], utilities: Mapping[str, int]) -> SelectionDecision:
        candidates = _pool(candidate_ids)
        if set(utilities) != set(candidates) or any(value not in (0, 1) for value in utilities.values()):
            raise ValueError("debug utility selector requires exact binary utility coverage")
        target = 1 if self.choose_correct else 0
        matches = [item for item in candidates if utilities[item] == target]
        selected = min(matches or candidates)
        return SelectionDecision(selected, {item: float(utilities[item]) for item in candidates}, debug_only=True)
