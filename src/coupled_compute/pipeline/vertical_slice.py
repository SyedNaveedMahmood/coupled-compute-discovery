"""Mock-first task -> generate -> grade -> verify -> select -> analyze slice."""

from __future__ import annotations

from statistics import mean
from typing import Any, Mapping

from coupled_compute.analysis.metrics import (
    pool_morphology,
    roc_auc,
    selection_headroom,
    task_clustered_bootstrap,
)
from coupled_compute.cost.accounting import aggregate_costs
from coupled_compute.generation.bank import bank_identity, candidate_jobs, execute_job
from coupled_compute.generation.base import GenerationBackend, GenerationProgram
from coupled_compute.grading.objective import ObjectiveGrader
from coupled_compute.hashing import canonical_hash, derive_seed, sha256_text
from coupled_compute.records.bank import RecordBank
from coupled_compute.records.types import (
    AnalysisRecord,
    GenerationRecord,
    SelectionRecord,
    TaskRecord,
    UtilityRecord,
    VerificationRecord,
)
from coupled_compute.selection.selectors import Selector
from coupled_compute.verification.base import Verifier, VerifierInput


def _existing_by_id(bank: RecordBank, family: str) -> dict[str, object]:
    return {record.record_id: record for record in bank.read(family)}  # type: ignore[attr-defined]


def run_vertical_slice(
    *,
    experiment_id: str,
    condition_id: str,
    task_manifest_hash: str,
    tasks: list[TaskRecord],
    programs: Mapping[str, GenerationProgram],
    forks_per_program: Mapping[str, int],
    max_new_tokens: Mapping[str, int],
    generation_backend: GenerationBackend,
    generator_id: str,
    generator_revision: str,
    generator_config: Mapping[str, Any],
    grader: ObjectiveGrader,
    verifier: Verifier,
    selector: Selector,
    base_seed: int,
    generation_seed_namespace: str,
    verification_seed_namespace: str,
    selection_seed_namespace: str,
    bootstrap_seed_namespace: str,
    bank: RecordBank,
) -> dict[str, Any]:
    """Execute or exactly resume one engineering condition."""

    if not tasks:
        raise ValueError("vertical slice requires tasks")
    bank.append("tasks", tasks)
    bank.assert_exact_coverage("tasks", [task.task_id for task in tasks])

    candidate_bank_id = bank_identity(
        task_manifest_hash=task_manifest_hash,
        generator_id=generator_id,
        generator_revision=generator_revision,
        generator_config=generator_config,
        programs=programs,
        forks_per_program=forks_per_program,
        max_new_tokens=max_new_tokens,
        base_seed=base_seed,
        seed_namespace=generation_seed_namespace,
    )
    jobs = candidate_jobs(
        tasks=tasks,
        bank_id=candidate_bank_id,
        programs=programs,
        forks_per_program=forks_per_program,
        max_new_tokens=max_new_tokens,
        base_seed=base_seed,
        seed_namespace=generation_seed_namespace,
    )
    expected_candidate_ids = {job.candidate_id for job in jobs}
    existing_generations = _existing_by_id(bank, "generations")
    extra = sorted(set(existing_generations) - expected_candidate_ids)
    if extra:
        raise ValueError(f"generation bank contains out-of-spec candidate IDs: {extra}")
    tasks_by_id = {task.task_id: task for task in tasks}
    new_generations = [
        execute_job(
            job,
            source_experiment_id=experiment_id,
            task=tasks_by_id[job.task_id],
            program=programs[job.program_id],
            backend=generation_backend,
            generator_id=generator_id,
            generator_revision=generator_revision,
        )
        for job in jobs
        if job.candidate_id not in existing_generations
    ]
    bank.append("generations", new_generations)
    bank.assert_exact_coverage("generations", expected_candidate_ids)
    generation_backend.close()
    generations = [record for record in bank.read("generations") if isinstance(record, GenerationRecord)]

    expected_utility_ids = {
        canonical_hash(
            {
                "identity_version": "utility_v1",
                "candidate_id": candidate.candidate_id,
                "task_id": candidate.task_id,
                "grader_id": grader.grader_id,
                "grader_version": grader.grader_version,
                "normalization_version": grader.normalization_version,
            }
        )
        for candidate in generations
    }
    existing_utilities = _existing_by_id(bank, "utilities")
    extra = sorted(set(existing_utilities) - expected_utility_ids)
    if extra:
        raise ValueError(f"utility bank contains out-of-spec IDs: {extra}")
    new_utilities = []
    for candidate in generations:
        utility = grader.grade(tasks_by_id[candidate.task_id], candidate)
        if utility.utility_id not in existing_utilities:
            new_utilities.append(utility)
    bank.append("utilities", new_utilities)
    bank.assert_exact_coverage("utilities", expected_utility_ids)
    utilities = [record for record in bank.read("utilities") if isinstance(record, UtilityRecord)]
    utilities_by_candidate = {record.candidate_id: record for record in utilities}

    verification_ids: dict[str, str] = {}
    for candidate in generations:
        seed = derive_seed(base_seed, verification_seed_namespace, condition_id, candidate.candidate_id)
        verification_ids[candidate.candidate_id] = canonical_hash(
            {
                "identity_version": "verification_v1",
                "experiment_id": experiment_id,
                "condition_id": condition_id,
                "candidate_id": candidate.candidate_id,
                "protocol": verifier.protocol,
                "verifier_id": verifier.verifier_id,
                "verifier_revision": verifier.verifier_revision,
                "template_hash": verifier.prompt_hash,
                "seed": seed,
            }
        )
    existing_verifications = _existing_by_id(bank, "verifications")
    extra = sorted(set(existing_verifications) - set(verification_ids.values()))
    if extra:
        raise ValueError(f"verification bank contains out-of-spec IDs: {extra}")
    new_verifications = []
    for candidate in generations:
        identifier = verification_ids[candidate.candidate_id]
        if identifier in existing_verifications:
            continue
        seed = derive_seed(base_seed, verification_seed_namespace, condition_id, candidate.candidate_id)
        output = verifier.measure(
            VerifierInput(
                task_id=candidate.task_id,
                problem=tasks_by_id[candidate.task_id].problem,
                candidate_id=candidate.candidate_id,
                candidate_text=candidate.raw_output,
            ),
            seed=seed,
        )
        new_verifications.append(
            VerificationRecord(
                verification_id=identifier,
                experiment_id=experiment_id,
                condition_id=condition_id,
                candidate_id=candidate.candidate_id,
                task_id=candidate.task_id,
                protocol=verifier.protocol,
                verifier_id=verifier.verifier_id,
                verifier_revision=verifier.verifier_revision,
                prompt_hash=sha256_text(output.prompt_text),
                score_orientation=verifier.score_orientation,
                scores=output.scores,
                verdict=output.verdict,
                failure_state=output.failure_state,
                cost=output.cost,
                metadata=output.metadata,
            )
        )
    bank.append("verifications", new_verifications)
    bank.assert_exact_coverage("verifications", verification_ids.values())
    verifier.close()
    verifications = [record for record in bank.read("verifications") if isinstance(record, VerificationRecord)]
    verifications_by_candidate = {record.candidate_id: record for record in verifications}

    selection_records: list[SelectionRecord] = []
    selection_ids = []
    for task in tasks:
        pool = sorted(candidate.candidate_id for candidate in generations if candidate.task_id == task.task_id)
        pool_id = canonical_hash({"identity_version": "pool_v1", "task_id": task.task_id, "candidate_ids": pool})
        scores = {}
        for candidate_id in pool:
            verification = verifications_by_candidate[candidate_id]
            if verification.failure_state != "OK" or len(verification.scores) != 1:
                raise ValueError("vertical slice requires one successful score channel per candidate")
            scores[candidate_id] = float(next(iter(verification.scores.values())))
        seed = derive_seed(base_seed, selection_seed_namespace, condition_id, task.task_id)
        decision = selector.select(pool, scores, seed=seed)
        selection_id = canonical_hash(
            {
                "identity_version": "selection_v1",
                "experiment_id": experiment_id,
                "condition_id": condition_id,
                "task_id": task.task_id,
                "pool_id": pool_id,
                "selector_id": selector.selector_id,
            }
        )
        selection_ids.append(selection_id)
        selection_records.append(
            SelectionRecord(
                selection_id=selection_id,
                experiment_id=experiment_id,
                condition_id=condition_id,
                task_id=task.task_id,
                pool_id=pool_id,
                pool_candidate_ids=tuple(pool),
                selector_id=selector.selector_id,
                selected_candidate_id=decision.candidate_id,
                score_evidence=decision.score_evidence,
                debug_only=decision.debug_only,
                metadata={},
            )
        )
    bank.append("selections", selection_records)
    bank.assert_exact_coverage("selections", selection_ids)
    selections = [record for record in bank.read("selections") if isinstance(record, SelectionRecord)]

    task_analysis: list[AnalysisRecord] = []
    defined_pools: list[dict[str, int]] = []
    task_gains: dict[str, float] = {}
    selected_defined: dict[str, int] = {}
    for selection in selections:
        utility_records = [utilities_by_candidate[candidate_id] for candidate_id in selection.pool_candidate_ids]
        defined = {record.candidate_id: int(record.utility) for record in utility_records if record.utility is not None}
        parse_failures = sum(record.candidate_parse_failure for record in utility_records)
        instrument_failures = sum(record.instrument_failure for record in utility_records)
        chosen = utilities_by_candidate[selection.selected_candidate_id].utility
        random_expectation = mean(defined.values()) if defined else None
        oracle = max(defined.values()) if defined else None
        if len(defined) == len(selection.pool_candidate_ids):
            defined_pools.append(defined)
        if chosen is not None and random_expectation is not None:
            selected_defined[selection.task_id] = int(chosen)
            task_gains[selection.task_id] = float(chosen) - random_expectation
        task_analysis.append(
            AnalysisRecord(
                analysis_id=canonical_hash({"identity_version": "analysis_v1", "selection_id": selection.selection_id, "level": "task"}),
                experiment_id=experiment_id,
                condition_id=condition_id,
                level="task",
                task_ids=(selection.task_id,),
                quantities={
                    "selected_utility": chosen,
                    "random_expected_utility": random_expectation,
                    "oracle_utility": oracle,
                    "defined_utility_candidates": len(defined),
                    "candidate_parse_failures": parse_failures,
                    "instrument_failures": instrument_failures,
                },
                uncertainty={}, morphology={}, cost={},
                notes="ENGINEERING task summary; no scientific interpretation.",
            )
        )

    labels_scores = [
        (int(utilities_by_candidate[candidate.candidate_id].utility), float(next(iter(verifications_by_candidate[candidate.candidate_id].scores.values()))))
        for candidate in generations
        if utilities_by_candidate[candidate.candidate_id].utility is not None
    ]
    all_costs = [candidate.cost for candidate in generations] + [record.cost for record in verifications]
    aggregate_cost = aggregate_costs(all_costs)
    uncertainty = (
        task_clustered_bootstrap(
            task_gains,
            iterations=1000,
            seed=derive_seed(base_seed, bootstrap_seed_namespace, condition_id),
        )
        if task_gains else {}
    )
    aggregate = AnalysisRecord(
        analysis_id=canonical_hash({"identity_version": "analysis_v1", "experiment_id": experiment_id, "condition_id": condition_id, "level": "condition"}),
        experiment_id=experiment_id,
        condition_id=condition_id,
        level="condition",
        task_ids=tuple(sorted(task.task_id for task in tasks)),
        quantities={
            "defined_candidate_accuracy": mean(label for label, _score in labels_scores) if labels_scores else None,
            "verifier_auc": roc_auc([score for _label, score in labels_scores], [label for label, _score in labels_scores]) if labels_scores else None,
            "selected_utility_mean": mean(selected_defined.values()) if selected_defined else None,
            "selection_minus_random_task_mean": mean(task_gains.values()) if task_gains else None,
            "defined_selection_tasks": len(selected_defined),
        },
        uncertainty={"selection_minus_random_task_bootstrap": uncertainty},
        morphology=pool_morphology(defined_pools) if defined_pools else {"fully_defined_pools": 0},
        cost=aggregate_cost,
        notes="Mock-backed ENGINEERING vertical slice; no scientific interpretation.",
    )
    expected_analysis_ids = [record.analysis_id for record in task_analysis] + [aggregate.analysis_id]
    bank.append("analyses", [*task_analysis, aggregate])
    bank.assert_exact_coverage("analyses", expected_analysis_ids)
    return {
        "experiment_id": experiment_id,
        "condition_id": condition_id,
        "bank_id": candidate_bank_id,
        "record_counts": {
            "tasks": len(tasks),
            "generations": len(generations),
            "utilities": len(utilities),
            "verifications": len(verifications),
            "selections": len(selections),
            "analyses": len(expected_analysis_ids),
        },
        "cost": aggregate_cost,
        "engineering_only": True,
    }
