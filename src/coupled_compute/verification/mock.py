"""Deterministic no-model verifier for the engineering vertical slice."""

from __future__ import annotations

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.hashing import sha256_text
from coupled_compute.verification.base import Verifier, VerifierInput, VerifierOutput
from coupled_compute.verification.leakage import assert_blinded_template, render_blinded_template


class HashMockVerifier(Verifier):
    protocol = "mock_pointwise_hash_v1"
    verifier_id = "mock-hash-verifier"
    verifier_revision = "sha256:" + "2" * 64
    score_orientation = "higher means the mock considers the candidate more likely correct"

    def __init__(self, template: str) -> None:
        assert_blinded_template(template)
        self.template = template
        self.prompt_hash = sha256_text(template)

    def measure(self, item: VerifierInput, *, seed: int) -> VerifierOutput:
        prompt = render_blinded_template(self.template, item)
        digest = sha256_text(f"{seed}\x1f{prompt}")
        raw = int(digest[:16], 16) / (16**16 - 1)
        score = 2.0 * raw - 1.0
        verdict = "LIKELY_CORRECT" if score >= 0 else "LIKELY_INCORRECT"
        return VerifierOutput(
            prompt_text=prompt,
            scores={"correctness_score": score},
            verdict=verdict,
            failure_state="OK",
            cost=ComputeCost(
                prompt_tokens=len(prompt.split()), output_tokens=1, model_calls=1,
                gpu_seconds=0.0, wall_seconds=0.0, model_load_seconds=0.0,
                peak_vram_bytes=0,
            ),
            metadata={"simulated": True},
        )
