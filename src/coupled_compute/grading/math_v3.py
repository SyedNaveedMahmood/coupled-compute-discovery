"""Regression port of the validated historical math grader-v3 behavior.

Provenance: historical commit f13a88f69f9d9987dcc88ce0289b265c9cdb8f2c,
``src/coupled_compute/grading/math_grader.py`` v3 paths.  This module omits
the obsolete v2 implementation and experiment-specific wrappers.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from coupled_compute.hashing import normalize_text, sha256_text


GRADER_VERSION_V3 = "math_grader_v3"
NORMALIZATION_VERSION_V3 = "math_normalization_v3"
_ALLOWED_NAMES_V3 = {
    "sqrt", "pi", "sin", "cos", "tan", "log", "exp", "e", "x", "y", "z", "n",
    "a", "b", "base", "cot", "factorial", "i", "matrix", "membership", "oo", "pm",
}
_SAFE_EXPR_V3 = re.compile(r"^[0-9A-Za-z_+\-*/().,^=\s\[\]{}!|:;]+$")


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class Extraction:
    raw: str | None
    normalized: str | None
    status: str


def _balanced_box_contents(text: str) -> list[str]:
    starts = [match.start() for match in re.finditer(r"\\boxed\s*\{", text)]
    results: list[str] = []
    for start in starts:
        brace_start = text.find("{", start)
        depth = 0
        end = None
        for index in range(brace_start, len(text)):
            if text[index] == "{":
                depth += 1
            elif text[index] == "}":
                depth -= 1
                if depth == 0:
                    end = index
                    break
        if end is None:
            raise ParseError("Unbalanced boxed expression")
        results.append(text[brace_start + 1 : end])
    return results


_SAFE_UNIT_TEXT_V3 = frozenset(
    {
        "cent", "cents", "degree", "degrees", "inch", "inches", "cm", "mm", "m", "km",
        "ft", "feet", "yard", "yards", "mile", "miles", "second", "seconds", "minute",
        "minutes", "hour", "hours", "day", "days", "year", "years", "radian", "radians",
        "unit", "units",
    }
)


def _strip_latex_groups_v3(value: str) -> str:
    pattern = re.compile(r"\\(?:text|mbox)\s*\{([^{}]*)\}(?:\s*\^\s*\d+)?")

    def strip_unit(match: re.Match[str]) -> str:
        unit = " ".join(match.group(1).strip().lower().split())
        if unit not in _SAFE_UNIT_TEXT_V3:
            raise ParseError("Unsupported semantic text inside mathematical answer")
        return ""

    while pattern.search(value):
        value = pattern.sub(strip_unit, value)
    return value


def _latex_argument_v3(value: str, start: int) -> tuple[str, int]:
    while start < len(value) and value[start].isspace():
        start += 1
    if start >= len(value):
        raise ParseError("Missing LaTeX command argument")
    if value[start] == "{":
        depth = 0
        for index in range(start, len(value)):
            if value[index] == "{":
                depth += 1
            elif value[index] == "}":
                depth -= 1
                if depth == 0:
                    return value[start + 1 : index], index + 1
        raise ParseError("Unbalanced LaTeX command argument")
    if value[start] == "\\":
        command = re.match(r"\\[A-Za-z]+", value[start:])
        if command is None:
            raise ParseError("Malformed LaTeX command argument")
        return command.group(0), start + len(command.group(0))
    if value[start].isalnum():
        return value[start], start + 1
    raise ParseError("Unsupported unbraced LaTeX command argument")


def _rewrite_latex_fractions_v3(value: str) -> str:
    value = re.sub(r"\\(?:dfrac|tfrac)", r"\\frac", value)
    while r"\frac" in value:
        start = value.rfind(r"\frac")
        numerator, after_numerator = _latex_argument_v3(value, start + len(r"\frac"))
        denominator, end = _latex_argument_v3(value, after_numerator)
        value = value[:start] + f"({numerator})/({denominator})" + value[end:]
    return value


def _rewrite_latex_sqrts_v3(value: str) -> str:
    while r"\sqrt" in value:
        start = value.rfind(r"\sqrt")
        radicand, end = _latex_argument_v3(value, start + len(r"\sqrt"))
        value = value[:start] + f"sqrt({radicand})" + value[end:]
    return value


def _has_top_level_comma_v3(value: str) -> bool:
    depth = 0
    for character in value:
        if character in "([{":
            depth += 1
        elif character in ")]}":
            depth -= 1
        elif character == "," and depth == 1:
            return True
    return False


def _is_tuple_interval_or_list_v3(value: str) -> bool:
    stripped = value.strip()
    if "\\cup" in stripped or "\\setminus" in stripped:
        return True
    return (
        len(stripped) >= 2
        and stripped[0] in "([{"
        and stripped[-1] in ")]}"
        and _has_top_level_comma_v3(stripped)
    )


def _strip_grouping_commas_v3(value: str) -> str:
    if _is_tuple_interval_or_list_v3(value):
        return value
    return re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", value)


def _normalize_base_notation_v3(value: str) -> str:
    pattern = re.compile(r"(\d+)_\s*(?:\{(\d+)\}|(\d+))")

    def convert(match: re.Match[str]) -> str:
        digits = match.group(1)
        radix = int(match.group(2) or match.group(3))
        try:
            return str(int(digits, radix))
        except ValueError as exc:
            raise ParseError("Invalid base-notation answer") from exc

    return pattern.sub(convert, value)


def _normalize_matrix_v3(value: str) -> str:
    match = re.fullmatch(r"\s*\\begin\{pmatrix\}(.*?)\\end\{pmatrix\}\s*", value, flags=re.DOTALL)
    if not match:
        return value
    rows = re.split(r"\\\\", match.group(1).strip())
    normalized_rows = [",".join(cell.strip() for cell in row.split("&")) for row in rows]
    return f"matrix({';'.join(normalized_rows)})"


def _is_allowed_name_v3(name: str) -> bool:
    return name in _ALLOWED_NAMES_V3 or (len(name) == 1 and name.isascii() and name.isalpha()) or name.startswith("text_")


def normalize_expression_v3(text: str) -> str:
    value = normalize_text(text).strip().replace("−", "-").replace("∞", r"\infty")
    if re.fullmatch(r"text_[0-9a-z_]+", value):
        return value
    categorical = re.fullmatch(r"\\(?:text|mbox)\s*\{([^{}]+)\}", value)
    if categorical:
        categorical_text = categorical.group(1).strip()
        if re.fullmatch(r"[A-Za-z]+|\([A-Za-z]\)", categorical_text):
            label = re.sub(r"[^0-9A-Za-z]+", "_", categorical_text).strip("_").lower()
            return f"text_{label}"
    value = _normalize_matrix_v3(value)
    value = _normalize_base_notation_v3(value)
    if "\\" not in value and (_looks_like_set_v3(value) or (value.startswith("{") and value.endswith("}"))):
        value = value.replace("{", "__SET_LBRACE__").replace("}", "__SET_RBRACE__")
    value = value.replace(r"\{", "__SET_LBRACE__").replace(r"\}", "__SET_RBRACE__")
    value = re.sub(r"\\left|\\right|\\displaystyle", "", value)
    for spacing in (r"\qquad", r"\quad", r"\;", r"\:", r"\,", r"\!", "\\ ", r"\$"):
        value = value.replace(spacing, "")
    value = value.replace("$", "")
    value = re.sub(r"\^\s*\\circ|\\circ|\\degree|\\%|%", "", value)
    value = _strip_latex_groups_v3(value)
    value = _rewrite_latex_fractions_v3(value)
    value = _rewrite_latex_sqrts_v3(value)
    value = _strip_grouping_commas_v3(value)
    value = re.sub(r"([A-Za-z])\s*\\in\s*([\[(].*[\])])", r"membership(\1,\2)", value)
    value = re.sub(r"\\cot\s*([A-Za-z0-9])", r"cot(\1)", value)
    replacements = {
        r"\pi": "pi", r"\infty": "oo", r"\cup": "|", r"\setminus": "setminus",
        r"\cdot": "*", r"\times": "*", r"\div": "/", r"\pm": "+pm*",
    }
    for source, target in replacements.items():
        value = value.replace(source, target)
    value = value.replace("^", "**")
    value = value.replace("{", "(").replace("}", ")")
    value = value.replace("__SET_LBRACE__", "{").replace("__SET_RBRACE__", "}")
    value = re.sub(r"\s+", "", value)
    value = re.sub(r"(?<=[0-9)])(?=[A-Za-z_(])", "*", value)
    value = re.sub(r"(?<=\))(?=[0-9])", "*", value)
    if not value or not _SAFE_EXPR_V3.fullmatch(value):
        raise ParseError("Expression contains unsupported or malformed syntax")
    names = re.findall(r"[A-Za-z_]\w*", value)
    if any(not _is_allowed_name_v3(name) and name != "setminus" for name in names):
        raise ParseError("Expression contains an unknown symbolic name")
    return value


def extract_answer_v3(candidate_text: str) -> Extraction:
    text = normalize_text(candidate_text)
    try:
        boxes = _balanced_box_contents(text)
    except ParseError:
        return Extraction(None, None, "PARSE_ERROR")
    if boxes:
        raw_boxes = [box.strip() for box in boxes]
        try:
            final_normalized = normalize_expression_v3(raw_boxes[-1])
        except ParseError:
            return Extraction(raw_boxes[-1], None, "PARSE_ERROR")
        normalized_boxes: list[str] = []
        for raw_box in raw_boxes[:-1]:
            try:
                normalized_boxes.append(normalize_expression_v3(raw_box))
            except ParseError:
                continue
        normalized_boxes.append(final_normalized)
        if len(set(normalized_boxes)) != 1:
            return Extraction(None, None, "PARSE_ERROR")
        return Extraction(raw_boxes[-1], final_normalized, "OK")
    matches = list(re.finditer(r"(?:final\s+answer|answer)\s*[:=]\s*(.+)", text, flags=re.IGNORECASE))
    if not matches:
        raw = text.strip()
        if "\n" in raw or not raw:
            return Extraction(None, None, "PARSE_ERROR")
    else:
        raw = matches[-1].group(1).strip().splitlines()[0].strip().rstrip(".")
    try:
        normalized = normalize_expression_v3(raw)
    except ParseError:
        return Extraction(raw, None, "PARSE_ERROR")
    return Extraction(raw, normalized, "OK")


def _split_top_level_v3(value: str, delimiter: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    depth = 0
    for index, character in enumerate(value):
        if character in "([{":
            depth += 1
        elif character in ")]}":
            depth -= 1
        elif character == delimiter and depth == 0:
            pieces.append(value[start:index])
            start = index + 1
    pieces.append(value[start:])
    return pieces


def _rewrite_factorials_v3(value: str) -> str:
    atom = r"(\([^()]+\)|[A-Za-z_]\w*|\d+(?:\.\d+)?)!"
    while "!" in value:
        updated = re.sub(atom, r"factorial(\1)", value)
        if updated == value:
            raise ParseError("Unsupported factorial operand")
        value = updated
    return value


def _safe_symbolic_v3(value: str) -> Any:
    names = re.findall(r"[A-Za-z_]\w*", value)
    if any(not _is_allowed_name_v3(name) for name in names):
        raise ParseError("Unknown symbolic name")
    from sympy import E, I, cos, cot, exp, factorial, log, oo, pi, sin, sqrt, symbols, sympify, tan

    a, b, x, y, z, n = symbols("a b x y z n")
    single_letter_symbols = {
        name: symbols(name) for name in names
        if len(name) == 1 and name.isascii() and name.isalpha()
    }
    return sympify(
        _rewrite_factorials_v3(value),
        locals={
            "sqrt": sqrt, "pi": pi, "sin": sin, "cos": cos, "cot": cot, "tan": tan,
            "log": log, "exp": exp, "factorial": factorial, "e": E, "i": I, "oo": oo,
            "a": a, "b": b, "x": x, "y": y, "z": z, "n": n,
            "pm": symbols("pm"), **single_letter_symbols,
        },
    )


def _parse_set_atom_v3(value: str) -> Any:
    from sympy import FiniteSet, Interval

    if len(value) >= 2 and value[0] in "([" and value[-1] in ")]":
        endpoints = _split_top_level_v3(value[1:-1], ",")
        if len(endpoints) != 2:
            raise ParseError("Interval must have exactly two endpoints")
        return Interval(
            _safe_symbolic_v3(endpoints[0]), _safe_symbolic_v3(endpoints[1]),
            left_open=value[0] == "(", right_open=value[-1] == ")",
        )
    if len(value) >= 2 and value[0] == "{" and value[-1] == "}":
        members = _split_top_level_v3(value[1:-1], ",")
        if members == [""]:
            return FiniteSet()
        expanded_members = []
        for member in members:
            expression = _safe_symbolic_v3(member)
            if "pm" in member:
                plus_minus = next(symbol for symbol in expression.free_symbols if symbol.name == "pm")
                expanded_members.extend((expression.subs(plus_minus, 1), expression.subs(plus_minus, -1)))
            else:
                expanded_members.append(expression)
        return FiniteSet(*expanded_members)
    raise ParseError("Unsupported set expression")


def _parse_set_v3(value: str) -> Any:
    from sympy import Union

    parsed_parts = []
    for union_part in _split_top_level_v3(value, "|"):
        difference_parts = union_part.split("setminus")
        parsed = _parse_set_atom_v3(difference_parts[0])
        for subtrahend in difference_parts[1:]:
            parsed -= _parse_set_atom_v3(subtrahend)
        parsed_parts.append(parsed)
    return Union(*parsed_parts)


def _looks_like_set_v3(value: str) -> bool:
    return "|" in value or "setminus" in value or (
        len(value) >= 2
        and ((value[0] in "([" and value[-1] in ")]" ) or (value[0] == "{" and value[-1] == "}"))
        and "," in value
    )


def _equation_parts_v3(value: str) -> tuple[str, str] | None:
    parts = _split_top_level_v3(value, "=")
    if len(parts) == 1:
        return None
    if len(parts) != 2 or not all(parts):
        raise ParseError("Equation must contain exactly two non-empty sides")
    return parts[0], parts[1]


def _simple_assignment_value_v3(parts: tuple[str, str]) -> str | None:
    left, right = parts
    if re.fullmatch(r"[A-Za-z]", left):
        return right
    if re.fullmatch(r"[A-Za-z]", right):
        return left
    return None


def _solution_set_v3(value: str) -> Any:
    from sympy import FiniteSet, symbols

    if _looks_like_set_v3(value):
        return _parse_set_v3(value)
    if "pm" in value:
        expression = _safe_symbolic_v3(value)
        plus_minus = symbols("pm")
        return FiniteSet(expression.subs(plus_minus, 1), expression.subs(plus_minus, -1))
    return FiniteSet(_safe_symbolic_v3(value))


def _tuple_items_v3(value: str) -> list[str] | None:
    if "|" in value or "setminus" in value or value.startswith("membership("):
        return None
    inner = value
    if len(value) >= 2 and value[0] == "(" and value[-1] == ")":
        inner = value[1:-1]
    elif value.startswith(("[", "{")) or value.endswith(("]", "}")):
        return None
    items = _split_top_level_v3(inner, ",")
    return items if len(items) >= 2 and all(items) else None


def _tuples_equivalent_v3(left: list[str], right: list[str]) -> bool:
    from sympy import simplify

    return len(left) == len(right) and all(
        simplify(_safe_symbolic_v3(left_item) - _safe_symbolic_v3(right_item)) == 0
        for left_item, right_item in zip(left, right)
    )


def _matrix_rows_v3(value: str) -> list[list[str]] | None:
    if not (value.startswith("matrix(") and value.endswith(")")):
        return None
    body = value[len("matrix(") : -1]
    rows = _split_top_level_v3(body, ";")
    matrix = [_split_top_level_v3(row, ",") for row in rows]
    if not matrix or any(not row or any(not item for item in row) for row in matrix):
        raise ParseError("Matrix contains an empty row or element")
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ParseError("Matrix rows have inconsistent widths")
    return matrix


def _matrices_equivalent_v3(left: list[list[str]], right: list[list[str]]) -> bool:
    from sympy import simplify

    return len(left) == len(right) and all(
        len(left_row) == len(right_row)
        and all(
            simplify(_safe_symbolic_v3(left_item) - _safe_symbolic_v3(right_item)) == 0
            for left_item, right_item in zip(left_row, right_row)
        )
        for left_row, right_row in zip(left, right)
    )


def equivalent_v3(prediction: str, gold: str) -> bool:
    left = normalize_expression_v3(prediction)
    right = normalize_expression_v3(gold)
    if left == right:
        return True
    left_equation = _equation_parts_v3(left)
    right_equation = _equation_parts_v3(right)
    if left_equation is not None or right_equation is not None:
        if left_equation is None:
            assignment = _simple_assignment_value_v3(right_equation)
            return assignment is not None and equivalent_v3(left, assignment)
        if right_equation is None:
            assignment = _simple_assignment_value_v3(left_equation)
            return assignment is not None and equivalent_v3(assignment, right)
        left_residual = _safe_symbolic_v3(left_equation[0]) - _safe_symbolic_v3(left_equation[1])
        right_residual = _safe_symbolic_v3(right_equation[0]) - _safe_symbolic_v3(right_equation[1])
        from sympy import simplify

        if simplify(left_residual - right_residual) == 0 or simplify(left_residual + right_residual) == 0:
            return True
        if right_residual == 0:
            return False
        ratio = simplify(left_residual / right_residual)
        return bool(ratio != 0 and not ratio.free_symbols)
    left_matrix = _matrix_rows_v3(left)
    right_matrix = _matrix_rows_v3(right)
    if left_matrix is not None or right_matrix is not None:
        return left_matrix is not None and right_matrix is not None and _matrices_equivalent_v3(left_matrix, right_matrix)
    left_tuple = _tuple_items_v3(left)
    right_tuple = _tuple_items_v3(right)
    if left_tuple is not None or right_tuple is not None:
        return left_tuple is not None and right_tuple is not None and _tuples_equivalent_v3(left_tuple, right_tuple)
    if "pm" in left or "pm" in right:
        return bool(_solution_set_v3(left) == _solution_set_v3(right))
    if _looks_like_set_v3(left) or _looks_like_set_v3(right):
        return bool(_parse_set_v3(left) == _parse_set_v3(right))
    difference = _safe_symbolic_v3(left) - _safe_symbolic_v3(right)
    from sympy import simplify

    return bool(simplify(difference) == 0)


def legacy_grade_math_v3(candidate_text: str, gold_answer: str | None) -> dict[str, Any]:
    """Historical v3 verdict compatibility, including failure precedence."""

    try:
        if gold_answer is None:
            raise ParseError("Gold answer is missing")
        normalized_gold = normalize_expression_v3(gold_answer)
    except Exception:
        return _legacy_result(candidate_text, "GOLD_UNPARSEABLE", None, None, None)
    extraction = extract_answer_v3(candidate_text)
    if extraction.status != "OK":
        return _legacy_result(candidate_text, "PARSE_ERROR", None, extraction.normalized, normalized_gold)
    try:
        is_correct = equivalent_v3(extraction.normalized or "", normalized_gold)
    except Exception:
        return _legacy_result(candidate_text, "PARSE_ERROR", None, extraction.normalized, normalized_gold)
    return _legacy_result(
        candidate_text,
        "CORRECT" if is_correct else "INCORRECT",
        int(is_correct),
        extraction.normalized,
        normalized_gold,
    )


def _legacy_result(
    candidate_text: str,
    grade_state: str,
    utility: int | None,
    normalized_prediction: str | None,
    normalized_gold: str | None,
) -> dict[str, Any]:
    return {
        "candidate_id": sha256_text(candidate_text),
        "task_id": "fixture",
        "grader_version": GRADER_VERSION_V3,
        "normalization_version": NORMALIZATION_VERSION_V3,
        "grade_state": grade_state,
        "utility": utility,
        "normalized_prediction": normalized_prediction,
        "normalized_gold": normalized_gold,
        "software_commit": "fixture",
    }
