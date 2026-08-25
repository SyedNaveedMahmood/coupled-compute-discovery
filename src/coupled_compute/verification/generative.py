"""Generative pointwise verdict adapter for ENGINEERING validation."""

from __future__ import annotations

import re

from coupled_compute.generation.hf_backend import TransformersGenerationBackend
from coupled_compute.hashing import sha256_text
from coupled_compute.verification.base import Verifier, VerifierInput, VerifierOutput
from coupled_compute.verification.leakage import assert_blinded_template, render_blinded_template


class GenerativeVerdictVerifier(Verifier):
    protocol = "generative_pointwise_verdict_v1"
    score_orientation = "higher means the generated verdict says the candidate is correct"

    def __init__(
        self,
        backend: TransformersGenerationBackend,
        template: str,
        *,
        max_new_tokens: int = 8,
    ) -> None:
        assert_blinded_template(template)
        self.backend = backend
        self.template = template
        self.max_new_tokens = max_new_tokens
        self.verifier_id = backend.model_id
        self.verifier_revision = backend.revision
        self.prompt_hash = sha256_text(template)

    def measure(self, item: VerifierInput, *, seed: int) -> VerifierOutput:
        prompt = render_blinded_template(self.template, item)
        generated = self.backend.generate(prompt, seed=seed, max_new_tokens=self.max_new_tokens)
        matches = re.findall(r"\b(CORRECT|INCORRECT)\b", generated.text.upper())
        distinct = set(matches)
        if len(distinct) != 1:
            return VerifierOutput(
                prompt_text=prompt,
                scores={},
                verdict=None,
                failure_state="PARSE_ERROR",
                cost=generated.cost,
                metadata={"raw_verifier_output": generated.text, **dict(generated.metadata)},
            )
        verdict = distinct.pop()
        return VerifierOutput(
            prompt_text=prompt,
            scores={"correctness_score": 1.0 if verdict == "CORRECT" else -1.0},
            verdict=verdict,
            failure_state="OK",
            cost=generated.cost,
            metadata={"raw_verifier_output": generated.text, **dict(generated.metadata)},
        )

    def close(self) -> None:
        self.backend.close()
