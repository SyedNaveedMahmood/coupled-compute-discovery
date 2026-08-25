"""Design-neutral accounting for actual test-time compute."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable


def _nonnegative_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


def _optional_nonnegative_float(name: str, value: float | None) -> None:
    if value is not None and (not math.isfinite(value) or value < 0):
        raise ValueError(f"{name} must be finite and nonnegative when recorded")


@dataclass(frozen=True)
class ComputeCost:
    prompt_tokens: int = 0
    output_tokens: int = 0
    model_calls: int = 0
    gpu_seconds: float | None = None
    wall_seconds: float | None = None
    model_load_seconds: float | None = None
    peak_vram_bytes: int | None = None

    def __post_init__(self) -> None:
        _nonnegative_int("prompt_tokens", self.prompt_tokens)
        _nonnegative_int("output_tokens", self.output_tokens)
        _nonnegative_int("model_calls", self.model_calls)
        _optional_nonnegative_float("gpu_seconds", self.gpu_seconds)
        _optional_nonnegative_float("wall_seconds", self.wall_seconds)
        _optional_nonnegative_float("model_load_seconds", self.model_load_seconds)
        if self.peak_vram_bytes is not None:
            _nonnegative_int("peak_vram_bytes", self.peak_vram_bytes)

    def to_dict(self) -> dict[str, int | float | None]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "output_tokens": self.output_tokens,
            "model_calls": self.model_calls,
            "gpu_seconds": self.gpu_seconds,
            "wall_seconds": self.wall_seconds,
            "model_load_seconds": self.model_load_seconds,
            "peak_vram_bytes": self.peak_vram_bytes,
        }


def aggregate_costs(costs: Iterable[ComputeCost]) -> dict[str, Any]:
    materialized = list(costs)

    def optional_sum(name: str) -> float | None:
        values = [getattr(cost, name) for cost in materialized if getattr(cost, name) is not None]
        return float(sum(values)) if values else None

    peaks = [cost.peak_vram_bytes for cost in materialized if cost.peak_vram_bytes is not None]
    return {
        "prompt_tokens": sum(cost.prompt_tokens for cost in materialized),
        "output_tokens": sum(cost.output_tokens for cost in materialized),
        "total_tokens": sum(cost.prompt_tokens + cost.output_tokens for cost in materialized),
        "model_calls": sum(cost.model_calls for cost in materialized),
        "gpu_seconds": optional_sum("gpu_seconds"),
        "wall_seconds": optional_sum("wall_seconds"),
        "model_load_seconds": optional_sum("model_load_seconds"),
        "peak_vram_bytes": max(peaks) if peaks else None,
    }
