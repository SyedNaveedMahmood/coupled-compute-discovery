"""Deterministic arithmetic generation used only for CPU engineering tests."""

from __future__ import annotations

import re

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.generation.base import GenerationBackend, GenerationOutput


class ArithmeticMockBackend(GenerationBackend):
    backend_id = "arithmetic_mock_v1"

    def generate(self, prompt: str, *, seed: int, max_new_tokens: int) -> GenerationOutput:
        del max_new_tokens
        matches = list(re.finditer(r"Compute\s+(-?\d+)\s*\+\s*(-?\d+)", prompt, flags=re.IGNORECASE))
        if not matches:
            text = "Unable to parse fixture problem"
            reason = "mock_parse_error"
        else:
            left, right = map(int, matches[-1].groups())
            answer = left + right + int(seed % 2 == 1)
            text = f"Engineering fixture computation. Final Answer: \\boxed{{{answer}}}"
            reason = "eos"
        return GenerationOutput(
            text=text,
            termination_reason=reason,
            cost=ComputeCost(
                prompt_tokens=len(prompt.split()),
                output_tokens=len(text.split()),
                model_calls=1,
                gpu_seconds=0.0,
                wall_seconds=0.0,
                model_load_seconds=0.0,
                peak_vram_bytes=0,
            ),
            metadata={"simulated": True},
        )
