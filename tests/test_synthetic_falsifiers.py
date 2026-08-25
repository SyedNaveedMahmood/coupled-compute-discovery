"""CPU-only falsifiers with known ground truth; engineering validation only."""

from __future__ import annotations

import random

import pytest

from coupled_compute.analysis.metrics import (
    auc_by_group,
    brier_score,
    calibration_curve,
    cost_performance_frontier,
    leave_one_task_out,
    monotonicity_violations,
    pool_morphology,
    roc_auc,
    selected_utility,
    selection_headroom,
    tail_reliability_by_width,
    task_clustered_bootstrap,
)


def test_oracle_anti_oracle_random_and_constant_scores() -> None:
    labels = [1, 0] * 20
    oracle = [float(label) for label in labels]
    assert roc_auc(oracle, labels) == 1.0
    assert roc_auc([-score for score in oracle], labels) == 0.0
    assert roc_auc([0.25] * len(labels), labels) == 0.5

    aucs = []
    for seed in range(100):
        rng = random.Random(seed)
        aucs.append(roc_auc([rng.random() for _ in labels], labels))
    assert sum(value for value in aucs if value is not None) / len(aucs) == pytest.approx(0.5, abs=0.04)


def test_constant_additive_bias_does_not_create_signal_but_orientation_flip_destroys_it() -> None:
    labels = [0, 0, 1, 1]
    semantic = [-2.0, -1.0, 1.0, 2.0]
    biased = [score + 100.0 for score in semantic]
    assert roc_auc(biased, labels) == 1.0
    assert roc_auc([-score for score in biased], labels) == 0.0


def test_tail_inversion_exposes_best_of_n_degradation() -> None:
    pools = {
        2: [([1, 0], [1.0, 0.0])] * 8,
        4: [([1, 0, 0, 0], [1.0, 0.0, 2.0, -1.0])] * 8,
        8: [([1, 0, 0, 0, 0, 0, 0, 0], [1.0, 0.0, 2.0, -1.0, 3.0, -2.0, 4.0, -3.0])] * 8,
    }
    reliability = tail_reliability_by_width(pools)
    assert reliability[2]["top_score_accuracy"] == 1.0
    assert reliability[4]["top_score_accuracy"] == 0.0
    assert reliability[8]["top_score_accuracy"] == 0.0
    inverted = monotonicity_violations(*pools[8][0][::-1])
    assert inverted["violation_rate"] > 0


def test_calibration_and_ranking_are_distinct() -> None:
    probabilities = [0.1] * 100 + [0.5] * 100 + [0.9] * 100
    labels = ([1] * 10 + [0] * 90) + ([1] * 50 + [0] * 50) + ([1] * 90 + [0] * 10)
    curve = calibration_curve(probabilities, labels, bins=10)
    occupied = [row for row in curve if row["count"]]
    assert [(row["mean_probability"], row["observed_frequency"]) for row in occupied] == pytest.approx(
        [(0.1, 0.1), (0.5, 0.5), (0.9, 0.9)]
    )
    calibrated_brier = brier_score(probabilities, labels)

    rank_correct_probabilities = [0.60, 0.61, 0.62, 0.55, 0.56, 0.57]
    rank_labels = [1, 1, 1, 0, 0, 0]
    assert roc_auc(rank_correct_probabilities, rank_labels) == 1.0
    assert brier_score(rank_correct_probabilities, rank_labels) > calibrated_brier

    weak_probabilities = [0.5] * 100
    weak_labels = [0, 1] * 50
    assert roc_auc(weak_probabilities, weak_labels) == 0.5
    weak_curve = calibration_curve(weak_probabilities, weak_labels, bins=2)
    occupied_weak = [row for row in weak_curve if row["count"]]
    assert occupied_weak[0]["observed_frequency"] == 0.5


def test_program_dependent_and_program_independent_signal() -> None:
    dependent = [
        {"program": "direct", "score": 1.0, "utility": 1},
        {"program": "direct", "score": -1.0, "utility": 0},
        {"program": "structured", "score": -1.0, "utility": 1},
        {"program": "structured", "score": 1.0, "utility": 0},
    ]
    assert auc_by_group(dependent, group_key="program") == {"direct": 1.0, "structured": 0.0}
    independent = [dict(row, score=(1.0 if row["utility"] else -1.0)) for row in dependent]
    assert auc_by_group(independent, group_key="program") == {"direct": 1.0, "structured": 1.0}


def test_unanimous_and_mixed_pool_morphology_and_headroom() -> None:
    unanimous = [{"a": 1, "b": 1}, {"c": 0, "d": 0}]
    morphology = pool_morphology(unanimous)
    assert morphology["unanimous_correct"] == 1
    assert morphology["unanimous_wrong"] == 1
    assert morphology["mixed"] == 0
    assert selection_headroom(unanimous)["oracle_minus_random"] == 0.0

    mixed = [{f"a{index}": 1, f"b{index}": 0} for index in range(20)]
    assert pool_morphology(mixed)["mixed"] == 20
    headroom = selection_headroom(mixed)
    assert headroom == {
        "oracle": 1.0, "random_expectation": 0.5,
        "anti_oracle": 0.0, "oracle_minus_random": 0.5,
    }


def test_parse_errors_are_excluded_explicitly_not_coerced_to_wrong() -> None:
    rows = [
        {"score": 0.9, "utility": 1, "grade_state": "CORRECT"},
        {"score": 0.1, "utility": 0, "grade_state": "INCORRECT"},
        {"score": 0.8, "utility": None, "grade_state": "PARSE_ERROR"},
    ]
    defined = [row for row in rows if row["utility"] is not None]
    assert roc_auc([row["score"] for row in defined], [row["utility"] for row in defined]) == 1.0
    with pytest.raises(ValueError, match="binary"):
        pool_morphology([{"correct": 1, "parse": None}])  # type: ignore[dict-item]


def test_task_cluster_is_the_uncertainty_unit() -> None:
    task_values = {f"task_{index}": float(index % 2) for index in range(10)}
    clustered = task_clustered_bootstrap(task_values, iterations=2000, seed=7)
    row_values = {
        f"row_{task}_{repeat}": value
        for task, value in task_values.items()
        for repeat in range(20)
    }
    naive = task_clustered_bootstrap(row_values, iterations=2000, seed=7)
    assert clustered["n_tasks"] == 10
    assert clustered["ci_high"] - clustered["ci_low"] > naive["ci_high"] - naive["ci_low"]
    stability = leave_one_task_out(task_values)
    assert stability["minimum"] < stability["point_estimate"] < stability["maximum"]


def test_selection_joins_by_task_and_rejects_cross_task_errors() -> None:
    pools = {"t1": {"a": 1, "b": 0}, "t2": {"c": 0, "d": 1}}
    assert selected_utility(pools, {"t1": "a", "t2": "d"}) == {"t1": 1, "t2": 1}
    with pytest.raises(ValueError, match="outside"):
        selected_utility(pools, {"t1": "d", "t2": "c"})


def test_cost_performance_frontier_discards_dominated_points() -> None:
    points = [
        {"cost": 1.0, "quality": 0.5}, {"cost": 2.0, "quality": 0.4},
        {"cost": 3.0, "quality": 0.7}, {"cost": 4.0, "quality": 0.7},
    ]
    assert cost_performance_frontier(points) == [points[0], points[2]]
