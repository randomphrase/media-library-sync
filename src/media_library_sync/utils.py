"""Generic helpers shared across sync modules."""
from __future__ import annotations

from typing import Iterable, List


def ensure_list(value: object) -> List[str]:
    """Normalize ``value`` into a list of strings."""
    if value is None:
        return []
    if isinstance(value, list):
        return list(value)
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, set):
        return list(value)
    return [str(value)]
