from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from coupled_compute.cost.accounting import ComputeCost, aggregate_costs
from coupled_compute.generation.bank import bank_identity, candidate_jobs, execute_job
from coupled_compute.generation.direct import DirectProgram
from coupled_compute.generation.mock import ArithmeticMockBackend
from coupled_compute.hashing import file_sha256
from coupled_compute.records.types import TaskRecord
from coupled_compute.selection.selectors import ArgmaxSelector, DebugUtilitySelector, RandomSelector
from coupled_compute.verification.base import VerifierInput
from coupled_compute.verification.invariance import counterbalanced_semantic_margin, factorial_contrasts
from coupled_compute.verification.leakage import (
    PROTECTED_INPUT_FIELDS,
    assert_blinded_input_contract,
    assert_blinded_template,
    render_blinded_template,
)


ROOT = Path(__file__).resolve().parents[1]


def _tasks() -> list[TaskRecord]:
    return [
        TaskRecord("b", "fixture", "sha256:" + "1" * 64, "fb", "Compute 2 + 3.", "5"),
        TaskRecord("a", "fixture", "sha256:" + "1" * 64, "fa", "Compute 1 + 1.", "2"),
    ]


def _program() -> DirectProgram:
    template = (ROOT / "prompts" / "engineering" / "direct_v1.txt").read_text(encoding="utf-8")
    return DirectProgram(template, template_id="direct_v1")


def _bank(**overrides: object) -> str:
    values = {
        "task_manifest_hash": "a" * 64,
        "generator_id": "generator",
        "generator_revision": "sha256:" + "1" * 64,
        "generator_config": {"temperature": 0.7},
        "programs": {"direct": _program()},
        "forks_per_program": {"direct": 2},
        "max_new_tokens": {"direct": 64},
        "base_seed": 10,
        "seed_namespace": "generation",
    }
    values.update(overrides)
    return bank_identity(**values)  # type: ignore[arg-type]


def test_bank_identity_is_verifier_independent_and_generator_sensitive() -> None:
    signature = set(inspect.signature(bank_identity).parameters)
    assert not any("verifier" in name or "selector" in name or "utility" in name for name in signature)
    verifier_a = {"id": "a"}
    first = _bank()
    verifier_a["id"] = "b"
    assert _bank() == first
    assert _bank(generator_config={"temperature": 0.8}) != first
    assert _bank(task_manifest_hash="b" * 64) != first


def test_candidate_jobs_are_deterministic_order_independent_and_seed_isolated() -> None:
    kwargs = {
        "bank_id": _bank(), "programs": {"direct": _program()},
        "forks_per_program": {"direct": 2}, "max_new_tokens": {"direct": 64},
        "base_seed": 10, "seed_namespace": "generation",
    }
    first = candidate_jobs(tasks=_tasks(), **kwargs)
    second = candidate_jobs(tasks=list(reversed(_tasks())), **kwargs)
    assert first == second
    assert len({job.candidate_id for job in first}) == 4
    assert len({job.seed for job in first}) == 4
    changed_namespace = candidate_jobs(tasks=_tasks(), **{**kwargs, "seed_namespace": "verification"})
    assert [job.seed for job in changed_namespace] != [job.seed for job in first]


def test_execute_job_records_every_raw_output_and_no_verifier_fields() -> None:
    program = _program()
    job = candidate_jobs(
        tasks=_tasks()[:1], bank_id=_bank(), programs={"direct": program},
        forks_per_program={"direct": 1}, max_new_tokens={"direct": 64},
        base_seed=10, seed_namespace="generation",
    )[0]
    record = execute_job(
        job, source_experiment_id="ENG", task=_tasks()[1] if job.task_id == "a" else _tasks()[0],
        program=program, backend=ArithmeticMockBackend(), generator_id="mock",
        generator_revision="sha256:" + "1" * 64,
    )
    assert record.raw_output
    assert record.cost.model_calls == 1
    field_names = set(record.__dataclass_fields__)
    assert not any(name.startswith("verifier") or name in {"score", "verdict", "utility"} for name in field_names)


def test_blinded_verifier_contract_and_leakage_falsifiers() -> None:
    assert_blinded_input_contract()
    fields = set(VerifierInput.__dataclass_fields__)
    assert not fields & PROTECTED_INPUT_FIELDS
    template = "Problem:\n{problem}\nCandidate:\n{candidate}\nJudge correctness."
    item = VerifierInput("task", "Compute 1 + 1.", "candidate", r"Final: \boxed{2}")
    rendered = render_blinded_template(template, item)
    assert item.problem in rendered and item.candidate_text in rendered
    with pytest.raises(ValueError, match="exactly"):
        assert_blinded_template(template + "\n{gold_answer}")
    with pytest.raises(ValueError, match="leakage"):
        assert_blinded_template("Gold answer: hidden\nProblem: {problem}\nCandidate: {candidate}")


@pytest.mark.parametrize(
    ("effects", "expected"),
    [
        ({"semantic": 2.0}, {"semantic": 2.0, "position": 0.0, "label": 0.0, "position_label": 0.0}),
        ({"position": 5.0}, {"semantic": 0.0, "position": 5.0, "label": 0.0, "position_label": 0.0}),
        ({"label": -4.0}, {"semantic": 0.0, "position": 0.0, "label": -4.0, "position_label": 0.0}),
        ({"position_label": 3.0}, {"semantic": 0.0, "position": 0.0, "label": 0.0, "position_label": 3.0}),
        ({"semantic": 1.0, "position": 7.0, "label": -2.0, "position_label": 0.5}, {"semantic": 1.0, "position": 7.0, "label": -2.0, "position_label": 0.5}),
    ],
)
def test_position_label_factorial_falsifiers(effects: dict[str, float], expected: dict[str, float]) -> None:
    cells = {}
    for position in (1, -1):
        for label in (1, -1):
            cells[(position, label)] = (
                effects.get("semantic", 0.0)
                + position * effects.get("position", 0.0)
                + label * effects.get("label", 0.0)
                + position * label * effects.get("position_label", 0.0)
            )
    assert factorial_contrasts(cells) == pytest.approx(expected)


def test_counterbalancing_cancels_constant_position_bias() -> None:
    semantic, position_bias = 1.5, 10.0
    raw_a_first = semantic + position_bias
    raw_b_first = -semantic + position_bias
    assert counterbalanced_semantic_margin(raw_a_first, raw_b_first) == pytest.approx(semantic)


def test_selectors_are_permutation_invariant_and_utilities_are_debug_only() -> None:
    pool = ["c", "a", "b"]
    scores = {"a": 0.2, "b": 0.9, "c": 0.1}
    argmax = ArgmaxSelector()
    assert argmax.select(pool, scores, seed=1).candidate_id == "b"
    assert argmax.select(list(reversed(pool)), scores, seed=999).candidate_id == "b"
    random_selector = RandomSelector()
    assert random_selector.select(pool, {}, seed=8).candidate_id == random_selector.select(list(reversed(pool)), {}, seed=8).candidate_id
    with pytest.raises(ValueError, match="debug"):
        DebugUtilitySelector(choose_correct=True, allow_debug=False)
    oracle = DebugUtilitySelector(choose_correct=True, allow_debug=True)
    anti = DebugUtilitySelector(choose_correct=False, allow_debug=True)
    utilities = {"a": 0, "b": 1, "c": 0}
    assert oracle.select(pool, utilities).candidate_id == "b"
    assert anti.select(pool, utilities).candidate_id == "a"


def test_duplicate_candidates_and_missing_scores_are_rejected() -> None:
    with pytest.raises(ValueError, match="unique"):
        ArgmaxSelector().select(["a", "a"], {"a": 1.0}, seed=0)
    with pytest.raises(ValueError, match="coverage"):
        ArgmaxSelector().select(["a", "b"], {"a": 1.0}, seed=0)


def test_cost_accounting_preserves_unavailable_metrics_and_peak() -> None:
    first = ComputeCost(10, 5, 1, None, 2.0, None, None)
    second = ComputeCost(20, 4, 2, 3.0, 1.0, 0.5, 100)
    total = aggregate_costs([first, second])
    assert total == {
        "prompt_tokens": 30, "output_tokens": 9, "total_tokens": 39,
        "model_calls": 3, "gpu_seconds": 3.0, "wall_seconds": 3.0,
        "model_load_seconds": 0.5, "peak_vram_bytes": 100,
    }
    unavailable = aggregate_costs([ComputeCost()])
    assert unavailable["gpu_seconds"] is None and unavailable["peak_vram_bytes"] is None
    with pytest.raises(ValueError):
        ComputeCost(prompt_tokens=-1)


def test_declared_prompt_hash_matches_file() -> None:
    assert file_sha256(ROOT / "prompts" / "engineering" / "direct_v1.txt") == "79129f46d785fcd5e2ed5affaeee53b61c3e6b1b026d48b3e2c445533359776a"
