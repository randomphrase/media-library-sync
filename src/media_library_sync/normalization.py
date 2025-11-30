"""Utility helpers for normalizing titles and filenames."""
from __future__ import annotations

import re

INVALID_FILENAME_CHARS = set(':\\/"*?<>|')


def norm_title(value: str) -> str:
    """Return alphanumeric lower-case title for matching."""
    if not value:
        return ""
    value = value.lower()
    for junk in [
        "4k ultra hd",
        "4k uhd",
        "4k",
        "uhd",
        "3d",
        "blu-ray",
        "blu ray",
        "dvd",
        "combo pack",
        "[blu-ray]",
        "[4k]",
        "(4k ultra hd)",
        "(uhd)",
    ]:
        value = value.replace(junk, "")
    value = re.sub(r"\s*\([^)]*\)$", "", value)
    value = "".join(ch for ch in value if ch.isalnum() or ch.isspace())
    return value.strip()


def clean_title_display(value: str) -> str:
    """Return a human-friendly title with format markers removed."""
    if not value:
        return ""
    out = value
    patterns = (
        r"\s*\b4K Ultra HD\b",
        r"\s*\b4K UHD\b",
        r"\s*\b4K\b",
        r"\s*\bUHD\b",
        r"\s*\bBlu[- ]ray\b",
        r"\s*\b3D\b",
    )
    for pattern in patterns:
        out = re.sub(pattern, "", out, flags=re.IGNORECASE)
    out = re.sub(r"\s*\([^)]*\)$", "", out)
    out = re.sub(r"\s+", " ", out)
    return out.strip(" -")


def determine_purchase_tag_from_title(title: str) -> str | None:
    """Return ``4kbluray`` if title looks UHD, else ``bluray``."""
    if not title:
        return None
    lowered = title.lower()
    if "4k" in lowered or "ultra hd" in lowered or "uhd" in lowered:
        return "4kbluray"
    return "bluray"


def sanitize_filename(value: str) -> str:
    """Replace problematic filename characters with hyphens."""
    replacement = []
    for ch in value.strip():
        if ch in INVALID_FILENAME_CHARS:
            replacement.append("-")
        else:
            replacement.append(ch)
    cleaned = "".join(replacement)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "untitled"
