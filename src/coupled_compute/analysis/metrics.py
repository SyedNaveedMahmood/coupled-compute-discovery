"""Generic analyses with task as the default uncertainty unit."""

from __future__ import annotations

import math
import random
from statistics import mean
from typing import Any, Callable, Iterable, Mapping


def _binary(values: Iterable[int]) -> list[int]:
    result = list(values)
    if not result or any(value not in (0, 1) for value in result):
        raise ValueError("expected a nonempty binary sequence")
    return result


def accuracy(utilities: Iterable[int]) -> float:
    return mean(_binary(utilities))


def roc_auc(scores: Iterable[float], labels: Iterable[int]) -> float | None:
    score_values = [float(value) for value in scores]
    label_values = list(labels)
    if not score_values or len(score_values) != len(label_values):
        raise ValueError("score/label length mismatch")
    if any(not math.isfinite(value) for value in score_values):
        raise ValueError("scores must be finite")
    if any(label not in (0, 1) for label in label_values):
        raise ValueError("labels must be binary")
    positives = [score for score, label in zip(score_values, label_values) if label == 1]
    negatives = [score for score, label in zip(score_values, label_values) if label == 0]
    if not positives or not negatives:
        return None
    wins = sum(positive > negative for positive in positives for negative in negatives)
    ties = sum(positive == negative for positive in positives for negative in negatives)
    return (wins + 0.5 * ties) / (len(positives) * len(negatives))


def auc_by_group(rows: Iterable[Mapping[str, Any]], *, group_key: str) -> dict[str, float | None]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row[group_key]), []).append(row)
    return {
        group: roc_auc(
            [float(row["score"]) for row in members],
            [int(row["utility"]) for row in members],
        )
        for group, members in sorted(grouped.items())
    }


def brier_score(probabilities: Iterable[float], labels: Iterable[int]) -> float:
    probability_values = [float(value) for value in probabilities]
    label_values = _binary(labels)
    if len(probability_values) != len(label_values):
        raise ValueError("probability/label length mismatch")
    if any(not 0.0 <= value <= 1.0 for value in probability_values):
        raise ValueError("probabilities must lie in [0, 1]")
    return mean((probability - label) ** 2 for probability, label in zip(probability_values, label_values))


def calibration_curve(
    probabilities: Iterable[float],
    labels: Iterable[int],
    *,
    bins: int = 10,
) -> list[dict[str, float | int | None]]:
    probability_values = [float(value) for value in probabilities]
    label_values = _binary(labels)
    if len(probability_values) != len(label_values) or bins < 1:
        raise ValueError("invalid calibration inputs")
    if any(not 0.0 <= value <= 1.0 for value in probability_values):
        raise ValueError("probabilities must lie in [0, 1]")
    table: list[dict[str, float | int | None]] = []
    for index in range(bins):
        low, high = index / bins, (index + 1) / bins
        members = [
            (probability, label)
            for probability, label in zip(probability_values, label_values)
            if low <= probability < high or (index == bins - 1 and probability == 1.0)
        ]
        table.append(
            {
                "bin_low": low,
                "bin_high": high,
                "count": len(members),
                "mean_probability": mean(item[0] for item in members) if members else None,
                "observed_frequency": mean(item[1] for item in members) if members else None,
            }
        )
    return table


def pool_morphology(pools: Iterable[Mapping[str, int]]) -> dict[str, Any]:
    materialized = [dict(pool) for pool in pools]
    if not materialized or any(not pool for pool in materialized):
        raise ValueError("pools must be nonempty")
    if any(value not in (0, 1) for pool in materialized for value in pool.values()):
        raise ValueError("pool utilities must be binary; parse errors must be reported separately")
    correct_counts = [sum(pool.values()) for pool in materialized]
    sizes = [len(pool) for pool in materialized]
    return {
        "n_pools": len(materialized),
        "pool_size_min": min(sizes),
        "pool_size_max": max(sizes),
        "unanimous_correct": sum(count == size for count, size in zip(correct_counts, sizes)),
        "unanimous_wrong": sum(count == 0 for count in correct_counts),
        "mixed": sum(0 < count < size for count, size in zip(correct_counts, sizes)),
        "any_correct_fraction": mean(count > 0 for count in correct_counts),
        "correct_count_histogram": {
            str(count): correct_counts.count(count) for count in sorted(set(correct_counts))
        },
    }


def selection_headroom(pools: Iterable[Mapping[str, int]]) -> dict[str, float]:
    materialized = [dict(pool) for pool in pools]
    pool_morphology(materialized)
    oracle = mean(max(pool.values()) for pool in materialized)
    anti_oracle = mean(min(pool.values()) for pool in materialized)
    random_expectation = mean(mean(pool.values()) for pool in materialized)
    return {
        "oracle": oracle,
        "random_expectation": random_expectation,
        "anti_oracle": anti_oracle,
        "oracle_minus_random": oracle - random_expectation,
    }


def selected_utility(
    pools: Mapping[str, Mapping[str, int]],
    selected: Mapping[str, str],
) -> dict[str, int]:
    if set(pools) != set(selected):
        raise ValueError("task coverage mismatch between pools and selections")
    result = {}
    for task_id, pool in pools.items():
        candidate_id = selected[task_id]
        if candidate_id not in pool:
            raise ValueError(f"selection outside task pool: {task_id}/{candidate_id}")
        result[task_id] = int(pool[candidate_id])
    return result


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    low = int(math.floor(position))
    high = int(math.ceil(position))
    if low == high:
        return ordered[low]
    weight = position - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def task_clustered_bootstrap(
    task_values: Mapping[str, float],
    *,
    iterations: int = 2000,
    seed: int = 0,
    confidence: float = 0.95,
    statistic: Callable[[list[float]], float] = mean,
) -> dict[str, float | int]:
    if not task_values or iterations < 1 or not 0.0 < confidence < 1.0:
        raise ValueError("invalid bootstrap inputs")
    values = [float(task_values[key]) for key in sorted(task_values)]
    if any(not math.isfinite(value) for value in values):
        raise ValueError("task values must be finite")
    rng = random.Random(seed)
    draws = [statistic([rng.choice(values) for _ in values]) for _ in range(iterations)]
    alpha = (1.0 - confidence) / 2.0
    return {
        "point_estimate": float(statistic(values)),
        "ci_low": _quantile(draws, alpha),
        "ci_high": _quantile(draws, 1.0 - alpha),
        "n_tasks": len(values),
        "iterations": iterations,
        "seed": seed,
    }


def leave_one_task_out(task_values: Mapping[str, float]) -> dict[str, Any]:
    if len(task_values) < 3:
        raise ValueError("leave-one-task-out requires at least three tasks")
    keys = sorted(task_values)
    point = mean(task_values.values())
    estimates = {
        omitted: mean(task_values[key] for key in keys if key != omitted)
        for omitted in keys
    }
    return {
        "point_estimate": point,
        "minimum": min(estimates.values()),
        "maximum": max(estimates.values()),
        "estimates": estimates,
    }


def monotonicity_violations(scores: Iterable[float], labels: Iterable[int]) -> dict[str, float | int]:
    score_values = [float(value) for value in scores]
    label_values = list(labels)
    if len(score_values) != len(label_values) or not score_values:
        raise ValueError("score/label length mismatch")
    _binary(label_values)
    violations = comparisons = 0
    for first in range(len(score_values)):
        for second in range(first + 1, len(score_values)):
            if score_values[first] == score_values[second]:
                continue
            low, high = (first, second) if score_values[first] < score_values[second] else (second, first)
            comparisons += 1
            violations += int(label_values[high] < label_values[low])
    return {
        "comparisons": comparisons,
        "violations": violations,
        "violation_rate": violations / comparisons if comparisons else 0.0,
    }


def tail_reliability_by_width(
    pools_by_width: Mapping[int, list[tuple[list[int], list[float]]]],
) -> dict[int, dict[str, float | int]]:
    result: dict[int, dict[str, float | int]] = {}
    for width, pools in sorted(pools_by_width.items()):
        if width < 1 or not pools:
            raise ValueError("each width requires nonempty pools")
        top_utilities = []
        for utilities, scores in pools:
            if len(utilities) != width or len(scores) != width:
                raise ValueError("declared width does not match pool")
            _binary(utilities)
            top = min(range(width), key=lambda index: (-float(scores[index]), index))
            top_utilities.append(utilities[top])
        result[width] = {"n_pools": len(pools), "top_score_accuracy": mean(top_utilities)}
    return result


def cost_performance_frontier(
    points: Iterable[Mapping[str, float]],
    *,
    cost_key: str = "cost",
    quality_key: str = "quality",
) -> list[dict[str, float]]:
    materialized = [dict(point) for point in points]
    if any(point[cost_key] < 0 or not math.isfinite(point[quality_key]) for point in materialized):
        raise ValueError("invalid cost-performance point")
    frontier: list[dict[str, float]] = []
    best = float("-inf")
    for point in sorted(materialized, key=lambda item: (item[cost_key], -item[quality_key])):
        if point[quality_key] > best:
            frontier.append(point)
            best = point[quality_key]
    return frontier
