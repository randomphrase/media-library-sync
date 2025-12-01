"""Generic helpers shared across sync modules."""
from __future__ import annotations

from typing import Iterable, List


def ensure_list(value: object) -> List[object]:
    """Normalize ``value`` into a list."""
    if value is None:
        return []
    if isinstance(value, list):
        return list(value)
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, set):
        return list(value)
    return [value]


def ensure_str_list(value: object) -> List[str]:
    """Normalize ``value`` into a list of strings."""
    items = ensure_list(value)
    result: List[str] = []
    for item in items:
        text = "" if item is None else str(item)
        if text:
            result.append(text)
    return result
