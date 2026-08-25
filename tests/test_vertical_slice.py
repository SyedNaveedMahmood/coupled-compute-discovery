from __future__ import annotations

from pathlib import Path

from coupled_compute.config.spec import load_experiment_spec
from coupled_compute.data.manifest import assert_family_containment, load_task_manifest, tasks_from_manifest
from coupled_compute.generation.bank import bank_identity, candidate_jobs, execute_job
from coupled_compute.generation.direct import DirectProgram
from coupled_compute.generation.mock import ArithmeticMockBackend
from coupled_compute.grading.objective import MathGraderV3
from coupled_compute.hashing import canonical_hash, file_sha256
from coupled_compute.pipeline.smoke import execute
from coupled_compute.pipeline.vertical_slice import run_vertical_slice
from coupled_compute.records.bank import RecordBank
from coupled_compute.selection.selectors import ArgmaxSelector
from coupled_compute.verification.mock import HashMockVerifier


ROOT = Path(__file__).resolve().parents[1]


def _tree_hash(path: Path) -> str:
    return canonical_hash(
        {
            item.relative_to(path).as_posix(): file_sha256(item)
            for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file())
        }
    )


def test_mock_vertical_slice_has_exact_raw_coverage_and_exact_resume(tmp_path: Path) -> None:
    run_directory = tmp_path / "run"
    first = execute(ROOT / "configs" / "example_experiment.yaml", run_directory)
    assert first["engineering_only"] is True
    assert first["record_counts"] == {
        "tasks": 3, "generations": 6, "utilities": 6,
        "verifications": 6, "selections": 3, "analyses": 4,
    }
    assert first["cost"]["model_calls"] == 12
    assert first["cost"]["gpu_seconds"] == 0.0
    before = _tree_hash(run_directory)
    second = execute(ROOT / "configs" / "example_experiment.yaml", run_directory)
    assert second == first
    assert _tree_hash(run_directory) == before

    bank = RecordBank(run_directory, schema_path=ROOT / "schemas" / "records.schema.json")
    for family, count in first["record_counts"].items():
        assert len(bank.read_payloads(family)) == count
    assert all(row["record_type"] == "generation" for row in bank.read_payloads("generations"))
    assert all("gold_answer" not in row and "utility" not in row for row in bank.read_payloads("verifications"))
    assert all(row["instrument_failure"] is False for row in bank.read_payloads("utilities"))


class CountingBackend(ArithmeticMockBackend):
    def __init__(self) -> None:
        self.calls = 0

    def generate(self, prompt: str, *, seed: int, max_new_tokens: int):
        self.calls += 1
        return super().generate(prompt, seed=seed, max_new_tokens=max_new_tokens)


def test_partial_resume_generates_only_missing_candidates(tmp_path: Path) -> None:
    spec = load_experiment_spec(ROOT / "configs" / "example_experiment.yaml")
    payload = spec.to_dict()
    manifest = load_task_manifest(spec.resolve_path(payload["task_manifest"]["path"]))
    tasks = tasks_from_manifest(manifest)
    generation_config = payload["generation_programs"][0]
    program = DirectProgram(
        spec.resolve_path(generation_config["prompt_path"]).read_text(encoding="utf-8"),
        template_id=generation_config["template_id"],
    )
    programs = {"direct": program}
    forks = {"direct": 2}
    limits = {"direct": 64}
    resources = payload["resources"]
    candidate_bank_id = bank_identity(
        task_manifest_hash=payload["task_manifest"]["sha256"],
        generator_id=resources["generator"]["resource_id"],
        generator_revision=resources["generator"]["revision"],
        generator_config={"backend": "arithmetic_mock_v1"},
        programs=programs,
        forks_per_program=forks,
        max_new_tokens=limits,
        base_seed=payload["seeds"]["base"],
        seed_namespace="generation",
    )
    jobs = candidate_jobs(
        tasks=tasks, bank_id=candidate_bank_id, programs=programs,
        forks_per_program=forks, max_new_tokens=limits,
        base_seed=payload["seeds"]["base"], seed_namespace="generation",
    )
    bank = RecordBank(tmp_path / "partial", schema_path=ROOT / "schemas" / "records.schema.json")
    bank.append("tasks", tasks)
    preload_backend = ArithmeticMockBackend()
    first_record = execute_job(
        jobs[0], source_experiment_id=spec.experiment_id,
        task={task.task_id: task for task in tasks}[jobs[0].task_id],
        program=program, backend=preload_backend,
        generator_id=resources["generator"]["resource_id"],
        generator_revision=resources["generator"]["revision"],
    )
    bank.append("generations", [first_record])
    counting = CountingBackend()
    verifier_config = payload["verifier_protocols"][0]
    result = run_vertical_slice(
        experiment_id=spec.experiment_id,
        condition_id=payload["conditions"][0]["condition_id"],
        task_manifest_hash=payload["task_manifest"]["sha256"],
        tasks=tasks, programs=programs, forks_per_program=forks,
        max_new_tokens=limits, generation_backend=counting,
        generator_id=resources["generator"]["resource_id"],
        generator_revision=resources["generator"]["revision"],
        generator_config={"backend": "arithmetic_mock_v1"},
        grader=MathGraderV3(),
        verifier=HashMockVerifier(spec.resolve_path(verifier_config["prompt_path"]).read_text(encoding="utf-8")),
        selector=ArgmaxSelector(), base_seed=payload["seeds"]["base"],
        generation_seed_namespace="generation", verification_seed_namespace="verification",
        selection_seed_namespace="selection", bootstrap_seed_namespace="bootstrap", bank=bank,
    )
    assert counting.calls == 5
    assert result["record_counts"]["generations"] == 6


def test_task_family_containment_detects_split_leakage() -> None:
    tasks = tasks_from_manifest(load_task_manifest(ROOT / "configs" / "manifests" / "example_tasks.json"))
    assert_family_containment({"probe": tasks[:2], "heldout": tasks[2:]})
    repeated_family = type(tasks[2])(
        task_id="new", dataset_id=tasks[2].dataset_id,
        dataset_revision=tasks[2].dataset_revision, task_family=tasks[0].task_family,
        problem="Compute 0 + 0.", gold_answer="0",
    )
    try:
        assert_family_containment({"probe": tasks[:1], "heldout": [repeated_family]})
    except ValueError as exc:
        assert "crosses" in str(exc)
    else:
        raise AssertionError("family leakage was not rejected")
