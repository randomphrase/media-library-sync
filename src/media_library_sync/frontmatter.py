"""Helpers for parsing and serializing Obsidian-style YAML frontmatter."""
from __future__ import annotations

from typing import Any, Dict, Tuple

import yaml


class FrontmatterDumper(yaml.SafeDumper):
    """Custom dumper that keeps numeric-looking strings quoted."""


def _str_representer(dumper: FrontmatterDumper, data: str):
    style = "'" if data.isdigit() else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


FrontmatterDumper.add_representer(str, _str_representer)


def parse_frontmatter(text: str) -> Tuple[Dict[str, Any], str]:
    """Return ``(frontmatter, body)`` for Markdown text."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    _, yaml_text, body = parts
    data = yaml.safe_load(yaml_text) or {}
    return data, body


def serialize_frontmatter(data: Dict[str, Any], body: str) -> str:
    """Serialize frontmatter and body with Obsidian-friendly ordering."""
    yaml_text = yaml.dump(data, Dumper=FrontmatterDumper, sort_keys=False).strip()
    return f"---\n{yaml_text}\n---\n{body.lstrip()}"
