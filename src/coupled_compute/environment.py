"""Lightweight environment and optional GPU identity capture."""

from __future__ import annotations

import importlib.metadata
import platform
from pathlib import Path
import sys
from typing import Any

from coupled_compute.hashing import canonical_hash, file_sha256


def capture_environment() -> dict[str, Any]:
    packages = {}
    for name in ("numpy", "scipy", "sympy", "PyYAML", "jsonschema", "pytest"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "packages": packages,
    }


def capture_gpu() -> dict[str, Any]:
    try:
        import torch
    except Exception:
        return {"cuda_available": False, "torch_available": False}
    if not torch.cuda.is_available():
        return {"cuda_available": False, "torch_available": True, "torch_version": torch.__version__}
    devices = []
    for index in range(torch.cuda.device_count()):
        properties = torch.cuda.get_device_properties(index)
        devices.append(
            {
                "index": index,
                "name": properties.name,
                "total_memory_bytes": int(properties.total_memory),
                "compute_capability": list(torch.cuda.get_device_capability(index)),
            }
        )
    return {
        "cuda_available": True,
        "torch_available": True,
        "torch_version": torch.__version__,
        "cuda_runtime": torch.version.cuda,
        "devices": devices,
    }


def source_tree_hash(root: str | Path) -> str:
    """Hash platform source/config/schema/prompt files, including untracked files."""

    repository = Path(root).resolve()
    included = ("src", "schemas", "configs", "prompts")
    inventory = {}
    for directory in included:
        base = repository / directory
        if not base.exists():
            continue
        for path in sorted(item for item in base.rglob("*") if item.is_file()):
            if "__pycache__" in path.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            inventory[path.relative_to(repository).as_posix()] = file_sha256(path)
    return canonical_hash(inventory)
