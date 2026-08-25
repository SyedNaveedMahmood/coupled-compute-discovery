"""A single-stage Direct adapter; one program among future alternatives."""

from __future__ import annotations

from string import Formatter

from coupled_compute.generation.base import GenerationProgram
from coupled_compute.hashing import sha256_text


class DirectProgram(GenerationProgram):
    program_id = "direct"

    def __init__(self, template: str, *, template_id: str) -> None:
        fields = [name for _literal, name, _format, _conversion in Formatter().parse(template) if name]
        if fields != ["problem"]:
            raise ValueError("Direct template must contain exactly one {problem} field")
        self.template = template
        self.template_id = template_id
        self.template_hash = sha256_text(template)

    def render(self, problem: str) -> str:
        if not problem:
            raise ValueError("problem must be nonempty")
        return self.template.format(problem=problem)
