"""Structural and template-level verifier blinding checks."""

from __future__ import annotations

from dataclasses import fields
from string import Formatter

from coupled_compute.verification.base import VerifierInput


PROTECTED_INPUT_FIELDS = frozenset(
    {"gold_answer", "reference_solution", "utility", "grade_state", "program", "template_id"}
)
LABELED_LEAK_MARKERS = (
    "gold answer:",
    "reference solution:",
    "ground truth:",
    "objective label:",
    "true answer:",
    "program id:",
    "template id:",
)


def assert_blinded_input_contract() -> None:
    names = {field.name for field in fields(VerifierInput)}
    overlap = names & PROTECTED_INPUT_FIELDS
    if overlap:
        raise AssertionError(f"VerifierInput leaks protected fields: {sorted(overlap)}")


def assert_blinded_template(template: str) -> None:
    placeholders = [name for _literal, name, _format, _conversion in Formatter().parse(template) if name]
    if sorted(placeholders) != ["candidate", "problem"]:
        raise ValueError("Verifier template must contain exactly {problem} and {candidate}")
    lowered = template.lower()
    found = [marker for marker in LABELED_LEAK_MARKERS if marker in lowered]
    if found:
        raise ValueError(f"Verifier template contains labeled leakage marker(s): {found}")


def render_blinded_template(template: str, item: VerifierInput) -> str:
    assert_blinded_input_contract()
    assert_blinded_template(template)
    return template.format(problem=item.problem, candidate=item.candidate_text)
