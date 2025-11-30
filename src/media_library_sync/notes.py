"""Utilities for reading and writing movie Markdown notes."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from .frontmatter import parse_frontmatter, serialize_frontmatter
from .normalization import norm_title, sanitize_filename
from .utils import ensure_list


@dataclass
class MovieNote:
    path: Path
    frontmatter: Dict[str, object]
    body: str

    @classmethod
    def load(cls, path: Path) -> "MovieNote":
        text = path.read_text(encoding="utf-8")
        frontmatter, body = parse_frontmatter(text)
        return cls(path=path, frontmatter=frontmatter, body=body)

    def save(self) -> None:
        serialized = serialize_frontmatter(self.frontmatter, self.body)
        self.path.write_text(serialized, encoding="utf-8")

    def ensure_safe_filename(self, *, dry_run: bool = False) -> bool:
        """Rename the underlying file if its name contains invalid characters."""
        title = self.frontmatter.get("title") or self.path.stem
        desired_stem = sanitize_filename(str(title))
        current_stem = self.path.stem
        if desired_stem == current_stem:
            return False

        new_path = _unique_path(self.path.parent, desired_stem)
        if dry_run:
            print(f"DRY RUN: Would rename {self.path.name} -> {new_path.name}")
            return False

        self.path.rename(new_path)
        self.path = new_path
        print(f"Renamed note to {new_path.name}")
        return True


def index_movie_notes(movies_dir: Path, *, dry_run: bool = False) -> Tuple[dict, dict, dict]:
    title_index: Dict[str, List[Path]] = {}
    upc_index: Dict[str, List[Path]] = {}
    ean_index: Dict[str, List[Path]] = {}

    for md_file in movies_dir.glob("*.md"):
        note = MovieNote.load(md_file)
        renamed = note.ensure_safe_filename(dry_run=dry_run)
        if renamed:
            md_file = note.path

        title = note.frontmatter.get("title") or md_file.stem
        norm = norm_title(title)
        if norm:
            title_index.setdefault(norm, []).append(md_file)

        for upc in ensure_list(note.frontmatter.get("upc")):
            if upc:
                upc_index.setdefault(upc, []).append(md_file)
        for ean in ensure_list(note.frontmatter.get("ean")):
            if ean:
                ean_index.setdefault(ean, []).append(md_file)

    return title_index, upc_index, ean_index


def _unique_path(directory: Path, base_name: str, suffix: str = ".md") -> Path:
    candidate = directory / f"{base_name}{suffix}"
    counter = 2
    while candidate.exists():
        candidate = directory / f"{base_name} ({counter}){suffix}"
        counter += 1
    return candidate


def new_note_path(directory: Path, title: str) -> Path:
    safe_stem = sanitize_filename(title)
    return _unique_path(directory, safe_stem)


def _unique_path(directory: Path, base_name: str, suffix: str = ".md") -> Path:
    candidate = directory / f"{base_name}{suffix}"
    counter = 2
    while candidate.exists():
        candidate = directory / f"{base_name} ({counter}){suffix}"
        counter += 1
    return candidate
