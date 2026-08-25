"""Two-task local-only GPU ENGINEERING smoke; never a scientific run."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess

from coupled_compute.config.identity import RunIdentity
from coupled_compute.config.spec import load_experiment_spec
from coupled_compute.data.manifest import load_task_manifest, tasks_from_manifest
from coupled_compute.environment import capture_environment, capture_gpu, source_tree_hash
from coupled_compute.generation.direct import DirectProgram
from coupled_compute.generation.hf_backend import TransformersGenerationBackend
from coupled_compute.grading.objective import MathGraderV3
from coupled_compute.pipeline.vertical_slice import run_vertical_slice
from coupled_compute.records.bank import RecordBank
from coupled_compute.records.io import write_immutable_json
from coupled_compute.selection.selectors import ArgmaxSelector
from coupled_compute.verification.generative import GenerativeVerdictVerifier


def _git_commit(root: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def execute(spec_path: str | Path, run_directory: str | Path | None = None) -> dict[str, object]:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    spec = load_experiment_spec(spec_path)
    if spec.mode != "ENGINEERING":
        raise ValueError("GPU smoke runner accepts ENGINEERING specs only")
    payload = spec.to_dict()
    if len(payload["conditions"]) != 1 or len(payload["generation_programs"]) != 1 or len(payload["verifier_protocols"]) != 1:
        raise ValueError("GPU smoke requires one condition/program/verifier")
    hardware = capture_gpu()
    if not hardware.get("cuda_available"):
        raise RuntimeError("CUDA is unavailable; no GPU smoke executed")
    root = spec.repository_root
    tasks = tasks_from_manifest(load_task_manifest(spec.resolve_path(payload["task_manifest"]["path"])))
    if len(tasks) > 2 or len(tasks) > payload["budgets"]["max_tasks"]:
        raise ValueError("GPU smoke is limited to at most two tasks by this spec")
    generation_config = payload["generation_programs"][0]
    verifier_config = payload["verifier_protocols"][0]
    if generation_config["program_id"] != "direct" or verifier_config["protocol_id"] != "generative_pointwise_verdict_v1":
        raise ValueError("unlicensed GPU smoke adapter")
    resources = payload["resources"]
    generator_settings = {
        "do_sample": generation_config["do_sample"],
        "temperature": generation_config["temperature"],
        "top_p": generation_config["top_p"],
        "top_k": generation_config["top_k"],
        "enable_thinking": generation_config["enable_thinking"],
        "dtype": "bfloat16",
        "local_files_only": True,
        "rng_method": "torch_manual_seed_and_cuda_manual_seed_all_v1",
    }
    generation_backend = TransformersGenerationBackend(
        model_id=resources["generator"]["resource_id"],
        revision=resources["generator"]["revision"],
        backend_id="transformers_generation_v2",
        do_sample=generation_config["do_sample"],
        temperature=generation_config["temperature"],
        top_p=generation_config["top_p"],
        top_k=generation_config["top_k"],
        enable_thinking=generation_config["enable_thinking"],
    )
    verifier_backend = TransformersGenerationBackend(
        model_id=resources["verifier"]["resource_id"],
        revision=resources["verifier"]["revision"],
        backend_id="transformers_generative_verifier_v2",
        do_sample=False,
        enable_thinking=verifier_config.get("enable_thinking"),
    )
    direct = DirectProgram(
        spec.resolve_path(generation_config["prompt_path"]).read_text(encoding="utf-8"),
        template_id=generation_config["template_id"],
    )
    verifier = GenerativeVerdictVerifier(
        verifier_backend,
        spec.resolve_path(verifier_config["prompt_path"]).read_text(encoding="utf-8"),
        max_new_tokens=verifier_config["max_new_tokens"],
    )
    selected_run_directory = (
        Path(run_directory)
        if run_directory is not None
        else root / "runs" / f"{spec.experiment_id}_{spec.spec_hash[:12]}"
    )
    environment = capture_environment()
    environment["source_tree_hash"] = source_tree_hash(root)
    identity_path = selected_run_directory / "run_identity.json"
    if identity_path.exists():
        existing_identity = json.loads(identity_path.read_text(encoding="utf-8"))
        if existing_identity.get("spec_hash") != spec.spec_hash:
            raise ValueError("resume GPU run identity has a different spec hash")
        if existing_identity.get("environment", {}).get("source_tree_hash") != environment["source_tree_hash"]:
            raise ValueError("resume GPU run identity has a different source-tree hash")
    else:
        identity = RunIdentity(
            experiment_id=spec.experiment_id,
            spec_hash=spec.spec_hash,
            git_commit=_git_commit(root),
            created_at_utc=datetime.now(timezone.utc).isoformat(),
            environment=environment,
            hardware=hardware,
        )
        write_immutable_json(identity_path, identity.to_dict())
    bank = RecordBank(selected_run_directory, schema_path=root / "schemas" / "records.schema.json")
    result = run_vertical_slice(
        experiment_id=spec.experiment_id,
        condition_id=payload["conditions"][0]["condition_id"],
        task_manifest_hash=payload["task_manifest"]["sha256"],
        tasks=tasks,
        programs={"direct": direct},
        forks_per_program={"direct": generation_config["forks_per_task"]},
        max_new_tokens={"direct": generation_config["max_new_tokens"]},
        generation_backend=generation_backend,
        generator_id=resources["generator"]["resource_id"],
        generator_revision=resources["generator"]["revision"],
        generator_config=generator_settings,
        grader=MathGraderV3(),
        verifier=verifier,
        selector=ArgmaxSelector(),
        base_seed=payload["seeds"]["base"],
        generation_seed_namespace="generation",
        verification_seed_namespace="verification",
        selection_seed_namespace="selection",
        bootstrap_seed_namespace="bootstrap",
        bank=bank,
    )
    if result["record_counts"] != payload["expected_counts"]:
        raise ValueError(f"GPU smoke record-count mismatch: {result['record_counts']}")
    if result["cost"]["model_calls"] > payload["budgets"]["max_model_calls"]:
        raise ValueError("GPU smoke model-call budget exceeded")
    if (result["cost"]["gpu_seconds"] or 0.0) > payload["budgets"]["max_gpu_seconds"]:
        raise ValueError("GPU smoke GPU-second budget exceeded")
    result["scientific_interpretation"] = "PROHIBITED_ENGINEERING_ONLY"
    write_immutable_json(selected_run_directory / "engineering_summary.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", default="configs/eng_gpu_smoke_001.yaml")
    parser.add_argument("--run-directory", default=None)
    arguments = parser.parse_args()
    print(json.dumps(execute(arguments.spec, arguments.run_directory), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
