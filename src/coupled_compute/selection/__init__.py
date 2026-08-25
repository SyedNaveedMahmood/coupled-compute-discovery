"""Pluggable candidate selectors."""

from coupled_compute.selection.selectors import ArgmaxSelector, RandomSelector, Selector

__all__ = ["ArgmaxSelector", "RandomSelector", "Selector"]
