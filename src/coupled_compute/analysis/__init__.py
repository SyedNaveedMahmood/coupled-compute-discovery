"""Task-level analysis and synthetic instrument diagnostics."""

from coupled_compute.analysis.metrics import (
    brier_score,
    calibration_curve,
    pool_morphology,
    roc_auc,
    selection_headroom,
    task_clustered_bootstrap,
)

__all__ = [
    "brier_score", "calibration_curve", "pool_morphology", "roc_auc",
    "selection_headroom", "task_clustered_bootstrap",
]
