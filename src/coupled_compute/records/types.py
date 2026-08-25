"""Recursively immutable, design-neutral research record families."""

from __future__ import annotations

from dataclasses import dataclass, fields
import math
from typing import Any, ClassVar, Mapping

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.immutable import FrozenMap, freeze_json, thaw_json


GRADE_STATES = frozenset({"CORRECT", "INCORRECT", "PARSE_ERROR", "GOLD_UNPARSEABLE", "GRADER_ERROR"})
VERIFICATION_STATES = frozenset({"OK", "PARSE_ERROR", "BACKEND_ERROR", "REFUSED"})


def _freeze_field(instance: object, name: str) -> None:
    object.__setattr__(instance, name, freeze_json(getattr(instance, name)))


def _nonempty(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


@dataclass(frozen=True)
class TaskRecord:
    record_type: ClassVar[str] = "task"

    task_id: str
    dataset_id: str
    dataset_revision: str
    task_family: str
    problem: str
    gold_answer: str | None
    reference_solution: str | None = None
    metadata: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for name in ("task_id", "dataset_id", "dataset_revision", "task_family", "problem"):
            _nonempty(name, getattr(self, name))
        _freeze_field(self, "metadata")

    @property
    def record_id(self) -> str:
        return self.task_id


@dataclass(frozen=True)
class GenerationRecord:
    record_type: ClassVar[str] = "generation"

    candidate_id: str
    bank_id: str
    source_experiment_id: str
    task_id: str
    program: str
    template_id: str
    generator_id: str
    generator_revision: str
    seed: int
    prompt_hash: str
    raw_output: str
    termination_reason: str
    cost: ComputeCost
    stage_metadata: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for name in (
            "candidate_id", "bank_id", "source_experiment_id", "task_id", "program",
            "template_id", "generator_id", "generator_revision", "prompt_hash",
            "termination_reason",
        ):
            _nonempty(name, getattr(self, name))
        if isinstance(self.seed, bool) or not isinstance(self.seed, int) or self.seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        if not isinstance(self.cost, ComputeCost):
            raise TypeError("cost must be ComputeCost")
        _freeze_field(self, "stage_metadata")

    @property
    def record_id(self) -> str:
        return self.candidate_id


@dataclass(frozen=True)
class UtilityRecord:
    record_type: ClassVar[str] = "utility"

    utility_id: str
    candidate_id: str
    task_id: str
    grader_id: str
    grader_version: str
    normalization_version: str
    grade_state: str
    utility: int | None
    normalized_prediction: str | None
    normalized_gold: str | None
    candidate_parse_failure: bool
    instrument_failure: bool
    details: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for name in ("utility_id", "candidate_id", "task_id", "grader_id", "grader_version", "normalization_version"):
            _nonempty(name, getattr(self, name))
        if self.grade_state not in GRADE_STATES:
            raise ValueError(f"unknown grade_state: {self.grade_state}")
        expected = {"CORRECT": 1, "INCORRECT": 0}.get(self.grade_state)
        if expected is not None and self.utility != expected:
            raise ValueError(f"{self.grade_state} requires utility={expected}")
        if expected is None and self.utility is not None:
            raise ValueError(f"{self.grade_state} requires utility=None")
        if self.candidate_parse_failure != (self.grade_state == "PARSE_ERROR"):
            raise ValueError("candidate_parse_failure must identify PARSE_ERROR exactly")
        if self.instrument_failure != (self.grade_state in {"GOLD_UNPARSEABLE", "GRADER_ERROR"}):
            raise ValueError("instrument_failure must identify reference/grader failures exactly")
        _freeze_field(self, "details")

    @property
    def record_id(self) -> str:
        return self.utility_id


@dataclass(frozen=True)
class VerificationRecord:
    record_type: ClassVar[str] = "verification"

    verification_id: str
    experiment_id: str
    condition_id: str
    candidate_id: str
    task_id: str
    protocol: str
    verifier_id: str
    verifier_revision: str
    prompt_hash: str
    score_orientation: str
    scores: Mapping[str, float]
    verdict: str | None
    failure_state: str
    cost: ComputeCost
    metadata: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for name in (
            "verification_id", "experiment_id", "condition_id", "candidate_id", "task_id",
            "protocol", "verifier_id", "verifier_revision", "prompt_hash", "score_orientation",
        ):
            _nonempty(name, getattr(self, name))
        if self.failure_state not in VERIFICATION_STATES:
            raise ValueError(f"unknown failure_state: {self.failure_state}")
        for key, value in self.scores.items():
            _nonempty("score channel", key)
            if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError(f"score {key!r} must be finite")
        if self.failure_state == "OK" and not self.scores:
            raise ValueError("successful verification requires at least one score")
        if self.failure_state != "OK" and self.scores:
            raise ValueError("failed verification must not invent scores")
        if not isinstance(self.cost, ComputeCost):
            raise TypeError("cost must be ComputeCost")
        _freeze_field(self, "scores")
        _freeze_field(self, "metadata")

    @property
    def record_id(self) -> str:
        return self.verification_id


@dataclass(frozen=True)
class SelectionRecord:
    record_type: ClassVar[str] = "selection"

    selection_id: str
    experiment_id: str
    condition_id: str
    task_id: str
    pool_id: str
    pool_candidate_ids: tuple[str, ...]
    selector_id: str
    selected_candidate_id: str
    score_evidence: Mapping[str, float]
    debug_only: bool = False
    metadata: Mapping[str, Any] = FrozenMap()

    def __post_init__(self) -> None:
        for name in ("selection_id", "experiment_id", "condition_id", "task_id", "pool_id", "selector_id", "selected_candidate_id"):
            _nonempty(name, getattr(self, name))
        object.__setattr__(self, "pool_candidate_ids", tuple(self.pool_candidate_ids))
        if not self.pool_candidate_ids or len(set(self.pool_candidate_ids)) != len(self.pool_candidate_ids):
            raise ValueError("pool_candidate_ids must be nonempty and unique")
        if self.selected_candidate_id not in self.pool_candidate_ids:
            raise ValueError("selected candidate is outside the pool")
        for candidate_id, score in self.score_evidence.items():
            if candidate_id not in self.pool_candidate_ids or not math.isfinite(float(score)):
                raise ValueError("score_evidence must contain finite scores for pool candidates only")
        _freeze_field(self, "score_evidence")
        _freeze_field(self, "metadata")

    @property
    def record_id(self) -> str:
        return self.selection_id


@dataclass(frozen=True)
class AnalysisRecord:
    record_type: ClassVar[str] = "analysis"

    analysis_id: str
    experiment_id: str
    condition_id: str
    level: str
    task_ids: tuple[str, ...]
    quantities: Mapping[str, Any]
    uncertainty: Mapping[str, Any]
    morphology: Mapping[str, Any]
    cost: Mapping[str, Any]
    notes: str

    def __post_init__(self) -> None:
        for name in ("analysis_id", "experiment_id", "condition_id", "level", "notes"):
            _nonempty(name, getattr(self, name))
        object.__setattr__(self, "task_ids", tuple(self.task_ids))
        if not self.task_ids or len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("task_ids must be nonempty and unique")
        for name in ("quantities", "uncertainty", "morphology", "cost"):
            _freeze_field(self, name)

    @property
    def record_id(self) -> str:
        return self.analysis_id


RECORD_TYPES = (
    TaskRecord,
    GenerationRecord,
    UtilityRecord,
    VerificationRecord,
    SelectionRecord,
    AnalysisRecord,
)


def record_to_dict(record: object) -> dict[str, Any]:
    if not isinstance(record, RECORD_TYPES):
        raise TypeError(f"Unsupported record type: {type(record).__name__}")
    payload: dict[str, Any] = {"record_type": record.record_type}
    for field in fields(record):
        value = getattr(record, field.name)
        if isinstance(value, ComputeCost):
            payload[field.name] = value.to_dict()
        else:
            payload[field.name] = thaw_json(value)
    return payload


def record_from_dict(payload: Mapping[str, Any]) -> object:
    """Reconstruct and revalidate an immutable record from JSON data."""

    classes = {record_type.record_type: record_type for record_type in RECORD_TYPES}
    record_name = payload.get("record_type")
    try:
        record_class = classes[str(record_name)]
    except KeyError as exc:
        raise ValueError(f"Unknown record_type: {record_name!r}") from exc
    values = {key: value for key, value in payload.items() if key != "record_type"}
    if record_class in (GenerationRecord, VerificationRecord):
        cost = values.get("cost")
        if not isinstance(cost, Mapping):
            raise ValueError("record cost must be an object")
        values["cost"] = ComputeCost(**dict(cost))
    return record_class(**values)
