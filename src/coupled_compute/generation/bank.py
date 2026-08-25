"""Content-addressed candidate jobs with no verifier-side identity."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from coupled_compute.generation.base import GenerationBackend, GenerationProgram
from coupled_compute.hashing import canonical_hash, derive_seed, sha256_text
from coupled_compute.records.types import GenerationRecord, TaskRecord


@dataclass(frozen=True)
class CandidateJob:
    candidate_id: str
    bank_id: str
    task_id: str
    program_id: str
    template_id: str
    fork_index: int
    seed: int
    max_new_tokens: int


def bank_identity(
    *,
    task_manifest_hash: str,
    generator_id: str,
    generator_revision: str,
    generator_config: Mapping[str, Any],
    programs: Mapping[str, GenerationProgram],
    forks_per_program: Mapping[str, int],
    max_new_tokens: Mapping[str, int],
    base_seed: int,
    seed_namespace: str,
) -> str:
    """Hash generator-side inputs only; verifier and selector cannot enter."""

    program_identity = {
        name: {
            "program_id": program.program_id,
            "template_id": program.template_id,
            "template_hash": program.template_hash,
            "forks_per_task": int(forks_per_program[name]),
            "max_new_tokens": int(max_new_tokens[name]),
        }
        for name, program in sorted(programs.items())
    }
    return canonical_hash(
        {
            "identity_version": "candidate_bank_v1",
            "task_manifest_hash": task_manifest_hash,
            "generator_id": generator_id,
            "generator_revision": generator_revision,
            "generator_config": dict(generator_config),
            "programs": program_identity,
            "base_seed": base_seed,
            "seed_namespace": seed_namespace,
        }
    )


def candidate_jobs(
    *,
    tasks: list[TaskRecord],
    bank_id: str,
    programs: Mapping[str, GenerationProgram],
    forks_per_program: Mapping[str, int],
    max_new_tokens: Mapping[str, int],
    base_seed: int,
    seed_namespace: str,
) -> list[CandidateJob]:
    if not tasks or not programs:
        raise ValueError("candidate jobs require tasks and programs")
    if len({task.task_id for task in tasks}) != len(tasks):
        raise ValueError("duplicate task IDs")
    jobs: list[CandidateJob] = []
    for task in sorted(tasks, key=lambda item: item.task_id):
        for name, program in sorted(programs.items()):
            forks = int(forks_per_program[name])
            limit = int(max_new_tokens[name])
            if forks < 1 or limit < 1:
                raise ValueError("fork and token counts must be positive")
            for fork_index in range(forks):
                seed = derive_seed(
                    base_seed, seed_namespace, task.task_id, program.program_id,
                    program.template_id, fork_index,
                )
                candidate_id = canonical_hash(
                    {
                        "identity_version": "candidate_v1",
                        "bank_id": bank_id,
                        "task_id": task.task_id,
                        "program_id": program.program_id,
                        "template_id": program.template_id,
                        "fork_index": fork_index,
                        "seed": seed,
                    }
                )
                jobs.append(
                    CandidateJob(
                        candidate_id=candidate_id,
                        bank_id=bank_id,
                        task_id=task.task_id,
                        program_id=name,
                        template_id=program.template_id,
                        fork_index=fork_index,
                        seed=seed,
                        max_new_tokens=limit,
                    )
                )
    return jobs


def execute_job(
    job: CandidateJob,
    *,
    source_experiment_id: str,
    task: TaskRecord,
    program: GenerationProgram,
    backend: GenerationBackend,
    generator_id: str,
    generator_revision: str,
) -> GenerationRecord:
    if task.task_id != job.task_id or program.template_id != job.template_id:
        raise ValueError("candidate job containment mismatch")
    prompt, output = program.execute(
        backend,
        problem=task.problem,
        seed=job.seed,
        max_new_tokens=job.max_new_tokens,
    )
    return GenerationRecord(
        candidate_id=job.candidate_id,
        bank_id=job.bank_id,
        source_experiment_id=source_experiment_id,
        task_id=task.task_id,
        program=program.program_id,
        template_id=program.template_id,
        generator_id=generator_id,
        generator_revision=generator_revision,
        seed=job.seed,
        prompt_hash=sha256_text(prompt),
        raw_output=output.text,
        termination_reason=output.termination_reason,
        cost=output.cost,
        stage_metadata={"fork_index": job.fork_index, **dict(output.metadata)},
    )
