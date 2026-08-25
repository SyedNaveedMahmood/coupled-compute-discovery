"""Strict, immutable experiment specification loading and hashing."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any

from jsonschema import Draft202012Validator
import yaml

from coupled_compute.hashing import canonical_hash, file_sha256
from coupled_compute.immutable import FrozenMap, freeze_json, thaw_json


REVISION = re.compile(r"^(?:[0-9a-f]{40}|sha256:[0-9a-f]{64})$")


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class ExperimentSpec:
    """A recursively immutable, externally hash-verified experiment spec."""

    source_path: Path
    repository_root: Path
    payload: FrozenMap
    spec_hash: str

    @property
    def experiment_id(self) -> str:
        return str(self.payload["experiment_id"])

    @property
    def mode(self) -> str:
        return str(self.payload["mode"])

    def to_dict(self) -> dict[str, Any]:
        return thaw_json(self.payload)

    def resolve_path(self, relative_path: str) -> Path:
        return _inside_root(self.repository_root, relative_path)


def _repository_root(path: Path) -> Path:
    for candidate in (path.parent, *path.parents):
        if (candidate / "pyproject.toml").is_file() and (candidate / "AGENTS.md").is_file():
            return candidate.resolve()
    raise SpecError(f"Could not locate repository root above {path}")


def _inside_root(root: Path, relative_path: str) -> Path:
    candidate = (root / relative_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise SpecError(f"Spec path escapes repository root: {relative_path}") from exc
    return candidate


def _validate_schema(payload: dict[str, Any], schema_path: Path) -> None:
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SpecError(f"Cannot read experiment schema {schema_path}: {exc}") from exc
    errors = sorted(
        Draft202012Validator(schema).iter_errors(payload),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    if errors:
        details = "; ".join(
            f"{'.'.join(map(str, error.absolute_path)) or '<root>'}: {error.message}"
            for error in errors
        )
        raise SpecError(f"Experiment spec failed schema validation: {details}")


def _verify_external_hash(root: Path, item: dict[str, Any], context: str) -> None:
    path = _inside_root(root, str(item["path"]))
    if not path.is_file():
        raise SpecError(f"Missing {context}: {item['path']}")
    observed = file_sha256(path)
    if observed != item["sha256"]:
        raise SpecError(
            f"{context} hash mismatch for {item['path']}: expected {item['sha256']}, got {observed}"
        )


def _semantic_checks(payload: dict[str, Any], root: Path) -> None:
    for name, resource in payload["resources"].items():
        revision = str(resource["revision"])
        if REVISION.fullmatch(revision) is None:
            raise SpecError(f"resources.{name}.revision is not immutable: {revision!r}")

    namespaces = payload["seeds"]["namespaces"]
    if len(set(namespaces)) != len(namespaces):
        raise SpecError("Seed namespaces must be unique")

    condition_ids = [item["condition_id"] for item in payload["conditions"]]
    if len(set(condition_ids)) != len(condition_ids):
        raise SpecError("condition_id values must be unique")

    _verify_external_hash(root, payload["task_manifest"], "task manifest")
    for index, item in enumerate(payload["prompt_files"]):
        _verify_external_hash(root, item, f"prompt_files[{index}]")


def load_experiment_spec(
    path: str | Path,
    *,
    repository_root: str | Path | None = None,
    schema_path: str | Path | None = None,
) -> ExperimentSpec:
    """Load, validate, bind external hashes, recursively freeze, and hash."""

    source_path = Path(path).resolve()
    root = Path(repository_root).resolve() if repository_root else _repository_root(source_path)
    selected_schema = Path(schema_path).resolve() if schema_path else root / "schemas" / "experiment_spec.schema.json"
    try:
        payload = yaml.safe_load(source_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise SpecError(f"Cannot read experiment spec {source_path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise SpecError("Experiment spec must be a mapping")
    _validate_schema(payload, selected_schema)
    _semantic_checks(payload, root)
    frozen = freeze_json(payload)
    if not isinstance(frozen, FrozenMap):
        raise AssertionError("top-level experiment payload did not freeze as a mapping")
    return ExperimentSpec(
        source_path=source_path,
        repository_root=root,
        payload=frozen,
        spec_hash=canonical_hash(payload),
    )
