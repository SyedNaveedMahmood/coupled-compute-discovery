"""Canonical identity and deterministic seed primitives.

The canonical JSON and seed behavior is regression-ported from historical
commit f13a88f69f9d9987dcc88ce0289b265c9cdb8f2c.  New experiment identities
are built only from immutable, explicitly versioned inputs.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def normalize_text(text: str) -> str:
    """Normalize line endings without altering other scientific content."""

    return text.replace("\r\n", "\n").replace("\r", "\n")


def canonical_json(value: Any) -> str:
    """Serialize JSON deterministically and reject non-finite numbers."""

    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(normalize_text(value).encode("utf-8"))


def canonical_hash(value: Any) -> str:
    return sha256_text(canonical_json(value))


def file_sha256(path: str | Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def derive_seed(*parts: object, modulus: int = 2**31 - 1) -> int:
    """Derive an order-independent seed from a complete namespace tuple."""

    if modulus <= 0:
        raise ValueError("modulus must be positive")
    digest = hashlib.sha256("\x1f".join(map(str, parts)).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % modulus
