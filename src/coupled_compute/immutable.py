"""Small recursively immutable JSON-value containers."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any


JSON_SCALAR = str | int | float | bool | None


class FrozenMap(Mapping[str, Any]):
    """An immutable mapping backed only by an immutable tuple."""

    __slots__ = ("_items",)

    def __init__(self, value: Mapping[str, Any] | None = None) -> None:
        mapping = value or {}
        if any(not isinstance(key, str) for key in mapping):
            raise TypeError("FrozenMap keys must be strings")
        self._items = tuple(sorted((key, freeze_json(item)) for key, item in mapping.items()))

    def __getitem__(self, key: str) -> Any:
        for existing_key, value in self._items:
            if existing_key == key:
                return value
        raise KeyError(key)

    def __iter__(self) -> Iterator[str]:
        return (key for key, _value in self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __repr__(self) -> str:
        return f"FrozenMap({dict(self.items())!r})"

    def __hash__(self) -> int:
        return hash(self._items)


def freeze_json(value: Any) -> Any:
    """Recursively freeze a JSON-compatible value."""

    if isinstance(value, FrozenMap):
        return value
    if isinstance(value, Mapping):
        return FrozenMap(value)
    if isinstance(value, (list, tuple)):
        return tuple(freeze_json(item) for item in value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f"Value is not JSON-compatible: {type(value).__name__}")


def thaw_json(value: Any) -> Any:
    """Convert recursively immutable values back to ordinary JSON values."""

    if isinstance(value, FrozenMap):
        return {key: thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw_json(item) for item in value]
    return value
