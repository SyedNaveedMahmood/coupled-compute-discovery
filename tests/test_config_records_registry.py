from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import json

import pytest
import yaml

from coupled_compute.config.identity import RunIdentity
from coupled_compute.config.spec import SpecError, load_experiment_spec
from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.hashing import canonical_hash, canonical_json, derive_seed, sha256_text
from coupled_compute.records.bank import RecordBank
from coupled_compute.records.io import RecordConflictError, append_unique_jsonl, read_jsonl, write_immutable_json
from coupled_compute.records.schema import RecordSchemaError, validate_record_payload
from coupled_compute.records.types import (
    AnalysisRecord, GenerationRecord, SelectionRecord, TaskRecord, UtilityRecord,
    VerificationRecord, record_to_dict,
)
from coupled_compute.registry.ledger import LedgerEvent, append_ledger_event, read_ledger, render_markdown


ROOT = Path(__file__).resolve().parents[1]


def make_records() -> list[object]:
    cost = ComputeCost(4, 2, 1, 0.0, 0.1, 0.0, 0)
    task = TaskRecord("task", "fixture", "sha256:" + "1" * 64, "family", "Compute 1 + 1.", "2", metadata={"nested": {"x": [1, 2]}})
    generation = GenerationRecord("candidate", "bank", "ENG", "task", "direct", "template", "mock", "sha256:" + "2" * 64, 7, "prompt", r"\boxed{2}", "eos", cost, {"fork": 0})
    utility = UtilityRecord("utility", "candidate", "task", "objective_math", "math_grader_v3", "math_normalization_v3", "CORRECT", 1, "2", "2", False, False, {})
    verification = VerificationRecord("verification", "ENG", "condition", "candidate", "task", "mock_pointwise", "mock", "sha256:" + "3" * 64, "prompt", "higher means likely correct", {"score": 0.7}, "LIKELY_CORRECT", "OK", cost, {})
    selection = SelectionRecord("selection", "ENG", "condition", "task", "pool", ("candidate",), "argmax", "candidate", {"candidate": 0.7}, False, {})
    analysis = AnalysisRecord("analysis", "ENG", "condition", "task", ("task",), {"utility": 1}, {}, {}, cost.to_dict(), "Engineering fixture.")
    return [task, generation, utility, verification, selection, analysis]


def test_hashing_regression_vectors_and_seed_isolation() -> None:
    assert canonical_json({"b": 2, "a": 1}) == '{"a":1,"b":2}'
    assert canonical_hash({"a": 1, "b": 2}) == canonical_hash({"b": 2, "a": 1})
    assert sha256_text("a\r\nb\r") == sha256_text("a\nb\n")
    with pytest.raises(ValueError):
        canonical_json({"bad": float("nan")})
    first = derive_seed(10, "generation", "task", 0)
    assert first == derive_seed(10, "generation", "task", 0)
    assert first != derive_seed(10, "verification", "task", 0)
    assert first != derive_seed(10, "generation", "task", 1)


def test_spec_is_strict_hash_bound_and_recursively_immutable(tmp_path: Path) -> None:
    spec = load_experiment_spec(ROOT / "configs" / "example_experiment.yaml")
    assert spec.mode == "ENGINEERING"
    assert len(spec.spec_hash) == 64
    assert spec.spec_hash == canonical_hash(spec.to_dict())
    with pytest.raises(TypeError):
        spec.payload["mode"] = "DISCOVERY"  # type: ignore[index]
    with pytest.raises(TypeError):
        spec.payload["resources"]["generator"]["revision"] = "main"  # type: ignore[index]

    payload = spec.to_dict()
    payload["unexpected"] = True
    invalid = tmp_path / "invalid.yaml"
    invalid.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    with pytest.raises(SpecError, match="Additional properties"):
        load_experiment_spec(invalid, repository_root=ROOT)


def test_spec_rejects_hash_mismatch_and_mutable_revision(tmp_path: Path) -> None:
    payload = yaml.safe_load((ROOT / "configs" / "example_experiment.yaml").read_text(encoding="utf-8"))
    payload["task_manifest"]["sha256"] = "0" * 64
    wrong_hash = tmp_path / "wrong_hash.yaml"
    wrong_hash.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    with pytest.raises(SpecError, match="hash mismatch"):
        load_experiment_spec(wrong_hash, repository_root=ROOT)

    payload = yaml.safe_load((ROOT / "configs" / "example_experiment.yaml").read_text(encoding="utf-8"))
    payload["resources"]["generator"]["revision"] = "main"
    mutable = tmp_path / "mutable.yaml"
    mutable.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    with pytest.raises(SpecError):
        load_experiment_spec(mutable, repository_root=ROOT)


def test_spec_allows_verifier_free_candidate_bank_discovery(tmp_path: Path) -> None:
    payload = yaml.safe_load((ROOT / "configs" / "example_experiment.yaml").read_text(encoding="utf-8"))
    payload["experiment_id"] = "DISCOVERY_FIXTURE"
    payload["mode"] = "DISCOVERY"
    payload["verifier_protocols"] = []
    candidate_only = tmp_path / "candidate_only.yaml"
    candidate_only.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    spec = load_experiment_spec(candidate_only, repository_root=ROOT)
    assert spec.payload["verifier_protocols"] == ()


def test_run_identity_is_deeply_frozen_and_hashes_content() -> None:
    identity = RunIdentity("ENG", "a" * 64, "b" * 40, "2026-08-25T00:00:00+00:00", {"packages": {"x": "1"}}, {"gpu": None})
    first = identity.to_dict()
    assert first["run_identity_hash"] == identity.to_dict()["run_identity_hash"]
    with pytest.raises(TypeError):
        identity.environment["packages"]["x"] = "2"  # type: ignore[index]


def test_all_record_families_are_frozen_schema_valid_and_round_trip(tmp_path: Path) -> None:
    schema = ROOT / "schemas" / "records.schema.json"
    bank = RecordBank(tmp_path / "run", schema_path=schema)
    families = ("tasks", "generations", "utilities", "verifications", "selections", "analyses")
    for family, record in zip(families, make_records()):
        with pytest.raises(FrozenInstanceError):
            setattr(record, next(iter(record.__dataclass_fields__)), "changed")
        payload = record_to_dict(record)
        payload["record_id"] = record.record_id
        validate_record_payload(payload, schema)
        assert bank.append(family, [record]) == 1
        assert bank.append(family, [record]) == 0
        loaded = bank.read(family)
        assert loaded == [record]
        bank.assert_exact_coverage(family, [record.record_id])

    task = make_records()[0]
    with pytest.raises(TypeError):
        task.metadata["nested"]["x"] = []  # type: ignore[index]


def test_record_conflicts_corruption_duplicates_and_coverage_fail_closed(tmp_path: Path) -> None:
    schema = ROOT / "schemas" / "records.schema.json"
    bank = RecordBank(tmp_path / "run", schema_path=schema)
    generation = make_records()[1]
    bank.append("generations", [generation])
    with pytest.raises(RecordConflictError):
        bank.append("generations", [replace(generation, raw_output="different")])
    with pytest.raises(ValueError, match="coverage mismatch"):
        bank.assert_exact_coverage("generations", [generation.record_id, "missing"])

    corrupt = tmp_path / "corrupt.jsonl"
    corrupt.write_text('{"record_id":"x"}\nnot-json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Corrupt JSONL"):
        read_jsonl(corrupt)
    duplicate = tmp_path / "duplicate.jsonl"
    duplicate.write_text('{"record_id":"x"}\n{"record_id":"x"}\n', encoding="utf-8")
    with pytest.raises(RecordConflictError, match="Duplicate"):
        read_jsonl(duplicate)


def test_record_schema_rejects_cross_family_or_missing_state(tmp_path: Path) -> None:
    schema = ROOT / "schemas" / "records.schema.json"
    payload = record_to_dict(make_records()[2])
    payload["record_id"] = "utility"
    del payload["instrument_failure"]
    with pytest.raises(RecordSchemaError):
        validate_record_payload(payload, schema)
    bank = RecordBank(tmp_path / "run", schema_path=schema)
    with pytest.raises(ValueError, match="cannot enter"):
        bank.append("tasks", [make_records()[1]])


def test_immutable_json_and_append_only_jsonl_resume(tmp_path: Path) -> None:
    artifact = tmp_path / "artifact.json"
    assert write_immutable_json(artifact, {"a": 1})
    assert not write_immutable_json(artifact, {"a": 1})
    with pytest.raises(RecordConflictError):
        write_immutable_json(artifact, {"a": 2})
    log = tmp_path / "events.jsonl"
    assert append_unique_jsonl(log, {"event_id": "one", "value": 1}, id_field="event_id")
    assert not append_unique_jsonl(log, {"value": 1, "event_id": "one"}, id_field="event_id")
    with pytest.raises(RecordConflictError):
        append_unique_jsonl(log, {"event_id": "one", "value": 2}, id_field="event_id")


def test_ledger_supports_append_only_status_events_and_legacy_history(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    planned = LedgerEvent("ENG_TEST", "2026-08-25T00:00:00+00:00", "ENGINEERING", "PLANNED", "a" * 64, ("RQ26",), "Planned fixture.", {"gpu_seconds": 0}, "b" * 40)
    complete = LedgerEvent("ENG_TEST", "2026-08-25T00:01:00+00:00", "ENGINEERING", "COMPLETE", "a" * 64, ("RQ26",), "Completed fixture.", {"gpu_seconds": 0}, "b" * 40)
    assert append_ledger_event(ledger, planned)
    assert not append_ledger_event(ledger, planned)
    assert append_ledger_event(ledger, complete)
    rows = read_ledger(ledger)
    assert [row["status"] for row in rows] == ["PLANNED", "COMPLETE"]
    assert "Completed fixture" in render_markdown(rows)

    legacy = tmp_path / "legacy.jsonl"
    legacy.write_text(json.dumps({"experiment_id": "INIT", "date": "2026-08-25", "mode": "ENGINEERING", "status": "COMPLETE"}) + "\n", encoding="utf-8")
    assert read_ledger(legacy)[0]["experiment_id"] == "INIT"
