"""Execute the three-task mock ENGINEERING smoke; never a discovery run."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from coupled_compute.config.identity import RunIdentity
from coupled_compute.config.spec import load_experiment_spec
from coupled_compute.data.manifest import load_task_manifest, tasks_from_manifest
from coupled_compute.environment import capture_environment, capture_gpu, source_tree_hash
from coupled_compute.generation.direct import DirectProgram
from coupled_compute.generation.mock import ArithmeticMockBackend
from coupled_compute.grading.objective import MathGraderV3
from coupled_compute.pipeline.vertical_slice import run_vertical_slice
from coupled_compute.records.bank import RecordBank
from coupled_compute.records.io import write_immutable_json
from coupled_compute.selection.selectors import ArgmaxSelector
from coupled_compute.verification.mock import HashMockVerifier


def _git_commit(root: Path) -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True, encoding="utf-8"
    ).strip()


def execute(spec_path: str | Path, run_directory: str | Path | None = None) -> dict[str, object]:
    spec = load_experiment_spec(spec_path)
    if spec.mode != "ENGINEERING":
        raise ValueError("smoke runner accepts ENGINEERING specs only")
    payload = spec.to_dict()
    if len(payload["conditions"]) != 1 or len(payload["generation_programs"]) != 1 or len(payload["verifier_protocols"]) != 1:
        raise ValueError("first smoke requires exactly one condition/program/verifier")
    generation_config = payload["generation_programs"][0]
    verifier_config = payload["verifier_protocols"][0]
    if generation_config["program_id"] != "direct" or payload["selectors"] != ["argmax_v1"]:
        raise ValueError("first smoke licenses only Direct plus argmax mock plumbing")
    root = spec.repository_root
    manifest = load_task_manifest(spec.resolve_path(payload["task_manifest"]["path"]))
    tasks = tasks_from_manifest(manifest)
    if len(tasks) > payload["budgets"]["max_tasks"]:
        raise ValueError("task budget exceeded")
    direct_template = spec.resolve_path(generation_config["prompt_path"]).read_text(encoding="utf-8")
    verifier_template = spec.resolve_path(verifier_config["prompt_path"]).read_text(encoding="utf-8")
    programs = {
        "direct": DirectProgram(direct_template, template_id=generation_config["template_id"])
    }
    selected_run_directory = (
        Path(run_directory)
        if run_directory is not None
        else root / "runs" / f"{spec.experiment_id}_{spec.spec_hash[:12]}"
    )
    bank = RecordBank(selected_run_directory, schema_path=root / "schemas" / "records.schema.json")

    current_environment = capture_environment()
    current_environment["source_tree_hash"] = source_tree_hash(root)
    identity_path = selected_run_directory / "run_identity.json"
    if identity_path.exists():
        existing_identity = json.loads(identity_path.read_text(encoding="utf-8"))
        if existing_identity.get("spec_hash") != spec.spec_hash:
            raise ValueError("resume run identity has a different spec hash")
        if existing_identity.get("environment", {}).get("source_tree_hash") != current_environment["source_tree_hash"]:
            raise ValueError("resume run identity has a different source-tree hash")
    else:
        identity = RunIdentity(
            experiment_id=spec.experiment_id,
            spec_hash=spec.spec_hash,
            git_commit=_git_commit(root),
            created_at_utc=datetime.now(timezone.utc).isoformat(),
            environment=current_environment,
            hardware=capture_gpu(),
        )
        write_immutable_json(identity_path, identity.to_dict())

    resources = payload["resources"]
    result = run_vertical_slice(
        experiment_id=spec.experiment_id,
        condition_id=payload["conditions"][0]["condition_id"],
        task_manifest_hash=payload["task_manifest"]["sha256"],
        tasks=tasks,
        programs=programs,
        forks_per_program={"direct": generation_config["forks_per_task"]},
        max_new_tokens={"direct": generation_config["max_new_tokens"]},
        generation_backend=ArithmeticMockBackend(),
        generator_id=resources["generator"]["resource_id"],
        generator_revision=resources["generator"]["revision"],
        generator_config={"backend": "arithmetic_mock_v1"},
        grader=MathGraderV3(),
        verifier=HashMockVerifier(verifier_template),
        selector=ArgmaxSelector(),
        base_seed=payload["seeds"]["base"],
        generation_seed_namespace="generation",
        verification_seed_namespace="verification",
        selection_seed_namespace="selection",
        bootstrap_seed_namespace="bootstrap",
        bank=bank,
    )
    if result["record_counts"] != payload["expected_counts"]:
        raise ValueError(f"smoke record-count mismatch: {result['record_counts']}")
    if result["cost"]["model_calls"] > payload["budgets"]["max_model_calls"]:
        raise ValueError("model-call budget exceeded")
    if (result["cost"]["gpu_seconds"] or 0.0) > payload["budgets"]["max_gpu_seconds"]:
        raise ValueError("GPU-second budget exceeded")
    write_immutable_json(selected_run_directory / "engineering_summary.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", default="configs/example_experiment.yaml")
    parser.add_argument("--run-directory", default=None)
    arguments = parser.parse_args()
    print(json.dumps(execute(arguments.spec, arguments.run_directory), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
