"""Objective grader interface with explicit candidate vs instrument failures."""

from __future__ import annotations

from abc import ABC, abstractmethod

from coupled_compute.grading.math_v3 import (
    GRADER_VERSION_V3,
    NORMALIZATION_VERSION_V3,
    equivalent_v3,
    extract_answer_v3,
    normalize_expression_v3,
)
from coupled_compute.hashing import canonical_hash
from coupled_compute.records.types import GenerationRecord, TaskRecord, UtilityRecord


class ObjectiveGrader(ABC):
    grader_id: str
    grader_version: str
    normalization_version: str

    @abstractmethod
    def grade(self, task: TaskRecord, candidate: GenerationRecord) -> UtilityRecord:
        raise NotImplementedError


class MathGraderV3(ObjectiveGrader):
    """Active adapter around the historical v3 normalizer/equivalence engine."""

    grader_id = "objective_math"
    grader_version = GRADER_VERSION_V3
    normalization_version = NORMALIZATION_VERSION_V3

    def grade(self, task: TaskRecord, candidate: GenerationRecord) -> UtilityRecord:
        if task.task_id != candidate.task_id:
            raise ValueError("task/candidate containment mismatch")
        utility_id = canonical_hash(
            {
                "identity_version": "utility_v1",
                "candidate_id": candidate.candidate_id,
                "task_id": task.task_id,
                "grader_id": self.grader_id,
                "grader_version": self.grader_version,
                "normalization_version": self.normalization_version,
            }
        )
        try:
            if task.gold_answer is None:
                raise ValueError("missing gold answer")
            normalized_gold = normalize_expression_v3(task.gold_answer)
        except Exception as exc:
            return self._record(
                utility_id, task, candidate, "GOLD_UNPARSEABLE", None, None, None,
                details={"error_type": type(exc).__name__},
            )
        extraction = extract_answer_v3(candidate.raw_output)
        if extraction.status != "OK":
            return self._record(
                utility_id, task, candidate, "PARSE_ERROR", None,
                extraction.normalized, normalized_gold,
                details={"raw_extraction": extraction.raw},
            )
        try:
            correct = equivalent_v3(extraction.normalized or "", normalized_gold)
        except Exception as exc:
            return self._record(
                utility_id, task, candidate, "GRADER_ERROR", None,
                extraction.normalized, normalized_gold,
                details={"error_type": type(exc).__name__},
            )
        state = "CORRECT" if correct else "INCORRECT"
        return self._record(
            utility_id, task, candidate, state, int(correct),
            extraction.normalized, normalized_gold,
        )

    def _record(
        self,
        utility_id: str,
        task: TaskRecord,
        candidate: GenerationRecord,
        state: str,
        utility: int | None,
        prediction: str | None,
        gold: str | None,
        *,
        details: dict[str, object] | None = None,
    ) -> UtilityRecord:
        return UtilityRecord(
            utility_id=utility_id,
            candidate_id=candidate.candidate_id,
            task_id=task.task_id,
            grader_id=self.grader_id,
            grader_version=self.grader_version,
            normalization_version=self.normalization_version,
            grade_state=state,
            utility=utility,
            normalized_prediction=prediction,
            normalized_gold=gold,
            candidate_parse_failure=state == "PARSE_ERROR",
            instrument_failure=state in {"GOLD_UNPARSEABLE", "GRADER_ERROR"},
            details=details or {},
        )
