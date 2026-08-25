"""Behavioral parity with the historical validated grader-v3 fixtures."""

from __future__ import annotations

import pytest

from coupled_compute.cost.accounting import ComputeCost
from coupled_compute.grading.math_v3 import (
    equivalent_v3,
    extract_answer_v3,
    legacy_grade_math_v3,
    normalize_expression_v3,
)
from coupled_compute.grading.objective import MathGraderV3
from coupled_compute.records.types import GenerationRecord, TaskRecord


@pytest.mark.parametrize(
    ("prediction", "gold"),
    [
        ("32348", r"\$32,\!348"),
        ("36", r"\$36"),
        ("(270)/(7)", r"\frac{270}7\text{ degrees}"),
        (r"(-\infty, 2) \cup (3, \infty)", r"(-\infty, 2) \cup (3, \infty)"),
        (r"(0,9) \cup (9,36)", r"(0,9) \cup (9,36)"),
        ("1+274i", "1+274i"),
        (r"\$36", "36"),
        (r"\$32,\!348", "32348"),
        (r"\frac{270}7", "(270)/(7)"),
        (r"10\%", "10"),
        (r"45^\circ", "45"),
        (r"288 \pi", "288*pi"),
        (r"8n^2 + 4n + 1", "8*n**2+4*n+1"),
        (r"\dfrac27", r"\tfrac2{7}"),
        (r"\frac27", "2/7"),
        (r"\frac2{7}", "2/7"),
        ("5!", "120"),
        (r"\{1,2,3\}\setminus\{2\}", r"\{1,3\}"),
        ("42", "52_8"),
        ("36", "40_9"),
        (r"\frac{sqrt(3)}{3}", r"\frac{\sqrt{3}}{3}"),
        ("2*k+2", "2k+2"),
        ("6*r^2-4*r-24", "6r^2-4r-24"),
    ],
)
def test_historical_v3_equivalence(prediction: str, gold: str) -> None:
    assert equivalent_v3(prediction, gold)


@pytest.mark.parametrize(
    "expression",
    [
        r"(-\infty, 2) \cup (3, \infty)", r"(0,9) \cup (9,36)", "[a,b]",
        r"\{1,2,3\}\setminus\{2\}", r"x \in [-2,7]",
        r"\begin{pmatrix} -1 & 0 \\ 0 & -1 \end{pmatrix}", r"1 \pm \sqrt{19}",
    ],
)
def test_historical_v3_surfaces_normalize(expression: str) -> None:
    assert normalize_expression_v3(expression)


def test_grouped_number_and_tuple_commas_remain_distinct() -> None:
    assert normalize_expression_v3("32,348") == "32348"
    assert normalize_expression_v3("(1,2)") == "(1,2)"


@pytest.mark.parametrize("expression", [r"\text{Evelyn}", r"\text{east}", r"\text{(C)}"])
def test_categorical_answers(expression: str) -> None:
    assert normalize_expression_v3(expression).startswith("text_")


def test_box_extraction_is_conservative_but_uses_valid_final_box() -> None:
    assert extract_answer_v3(r"\boxed{\text{The region is a sphere.}}").status == "PARSE_ERROR"
    extraction = extract_answer_v3(r"Intermediate: \boxed{\operatorname{bad}}. Final: \boxed{6}")
    assert (extraction.status, extraction.normalized) == ("OK", "6")
    assert extract_answer_v3(r"Intermediate: \boxed{5}. Final: \boxed{6}").status == "PARSE_ERROR"


@pytest.mark.parametrize(
    ("surface", "equivalent_gold", "different_gold"),
    [
        (r"\$1,\!234", "1234", "1235"),
        (r"\frac{2}{4}", "1/2", "2/3"),
        (r"\frac27", "2/7", "3/7"),
        (r"(1,3]", r"(1,3]", r"[1,3]"),
        (r"(-\infty,2)\cup(3,\infty)", r"(-\infty,2)\cup(3,\infty)", r"(-\infty,2]\cup(3,\infty)"),
        (r"\{2,1\}", r"\{1,2\}", r"\{1,3\}"),
        ("(1,2)", "(1,2)", "(2,1)"),
        (r"\{1-\sqrt{5},1+\sqrt{5}\}", r"1\pm\sqrt{5}", r"\{1+\sqrt{5}\}"),
        (r"\{1-\sqrt{5},1+\sqrt{5},-2\}", r"\{1\pm\sqrt{5},-2\}", r"\{1\pm\sqrt{5},-3\}"),
        ("(1,-2)", "1,-2", "-2,1"),
        ("(3,5,7)", "3, 5, 7", "3, 5, 8"),
        ("(1/2,2.0)", "0.5,2", "0.5,3"),
        (r"\begin{pmatrix}-\frac13\\\frac23\\\frac53\end{pmatrix}", r"\begin{pmatrix}-1/3\\2/3\\5/3\end{pmatrix}", r"\begin{pmatrix}-1/3\\2/3\\4/3\end{pmatrix}"),
        (r"\begin{pmatrix}-1&0\\0&-1\end{pmatrix}", r"\begin{pmatrix}-1&0\\0&-1\end{pmatrix}", r"\begin{pmatrix}1&0\\0&1\end{pmatrix}"),
        ("x=2", "2=x", "x=3"),
        (r"\sqrt{8}/2", r"\sqrt{2}", "2"),
        ("1+274i", "1+274*i", "1-274i"),
        (r"1\quad+\;2", "3", "4"),
        ("0.5000", "1/2", "0.6"),
        (r"\text{east}", r"\mbox{east}", r"\text{west}"),
    ],
)
def test_historical_correct_and_incorrect_surfaces(surface: str, equivalent_gold: str, different_gold: str) -> None:
    assert legacy_grade_math_v3(surface, equivalent_gold)["grade_state"] == "CORRECT"
    assert legacy_grade_math_v3(surface, different_gold)["grade_state"] == "INCORRECT"


@pytest.mark.parametrize(
    "candidate",
    [
        r"\boxed{\operatorname{unsupported}}", r"\boxed{1} or \boxed{2}",
        r"\boxed{\text{a long unsupported prose answer}}", r"\boxed{\text{about }5.4}",
        r"\boxed{5\text{ not }4}", "Final Answer: perhaps 2 or 3", r"\boxed{2",
    ],
)
def test_historical_unsupported_candidates_fail_closed(candidate: str) -> None:
    result = legacy_grade_math_v3(candidate, "2")
    assert result["grade_state"] == "PARSE_ERROR"
    assert result["utility"] is None


def _task(gold: str | None = "2") -> TaskRecord:
    return TaskRecord("task", "fixture", "sha256:" + "1" * 64, "family", "Compute 1 + 1.", gold)


def _candidate(text: str) -> GenerationRecord:
    return GenerationRecord(
        "candidate", "bank", "ENG", "task", "direct", "template", "mock",
        "sha256:" + "2" * 64, 1, "prompt", text, "eos", ComputeCost(), {},
    )


def test_adapter_separates_candidate_parse_and_reference_failure() -> None:
    grader = MathGraderV3()
    parse = grader.grade(_task(), _candidate("unfinished\nreasoning"))
    assert parse.grade_state == "PARSE_ERROR"
    assert parse.candidate_parse_failure and not parse.instrument_failure
    reference = grader.grade(_task(r"\unsupported{gold}"), _candidate("unfinished\nreasoning"))
    assert reference.grade_state == "GOLD_UNPARSEABLE"
    assert reference.instrument_failure and not reference.candidate_parse_failure


def test_compatibility_and_active_adapter_version_equivalence_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(_prediction: str, _gold: str) -> bool:
        raise RuntimeError("symbolic backend fixture")

    monkeypatch.setattr("coupled_compute.grading.math_v3.equivalent_v3", fail)
    assert legacy_grade_math_v3(r"\boxed{2}", "3")["grade_state"] == "PARSE_ERROR"
    monkeypatch.setattr("coupled_compute.grading.objective.equivalent_v3", fail)
    active = MathGraderV3().grade(_task("3"), _candidate(r"\boxed{2}"))
    assert active.grade_state == "GRADER_ERROR"
    assert active.instrument_failure and not active.candidate_parse_failure
