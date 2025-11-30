"""Blu-ray.com collection synchronization."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional, Set

from .config import Settings
from .normalization import (
    clean_title_display,
    determine_purchase_tag_from_title,
    norm_title,
)
from .notes import MovieNote, index_movie_notes, new_note_path
from .utils import ensure_list

TITLE_COL = "Title"
UPC_COL = " UPC"
EAN_COL = " EAN"
DATE_ADDED_COL = " Date added"


@dataclass
class BluRayEntry:
    raw_title: str
    clean_title: str
    norm_title: str
    purchase_date: Optional[str]
    purchase_tag: Optional[str]
    upc: Optional[str]
    ean: Optional[str]


@dataclass
class BluRaySyncStats:
    updated: int = 0
    created: int = 0
    unmatched: int = 0


def parse_purchase_date(value: str) -> Optional[str]:
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d %Y"):
        try:
            dt = datetime.strptime(value, fmt)
        except ValueError:
            continue
        else:
            return dt.date().isoformat()
    return None


def load_bluray_collection(csv_path: Path) -> List[BluRayEntry]:
    entries: List[BluRayEntry] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            title = (row.get(TITLE_COL) or "").strip()
            if not title:
                continue
            clean = clean_title_display(title)
            entry = BluRayEntry(
                raw_title=title,
                clean_title=clean,
                norm_title=norm_title(title),
                purchase_date=parse_purchase_date(row.get(DATE_ADDED_COL, "")),
                purchase_tag=determine_purchase_tag_from_title(title),
                upc=(row.get(UPC_COL) or "").strip() or None,
                ean=(row.get(EAN_COL) or "").strip() or None,
            )
            entries.append(entry)
    return entries


def sync_bluray_collection(settings: Settings, *, dry_run: bool = False) -> BluRaySyncStats:
    stats = BluRaySyncStats()
    csv_path = settings.bluray.collection_csv
    if not csv_path.exists():
        raise FileNotFoundError(f"Blu-ray.com CSV not found: {csv_path}")

    entries = load_bluray_collection(csv_path)
    print(f"Loaded {len(entries)} Blu-ray.com rows from {csv_path}.")

    title_index, upc_index, ean_index = index_movie_notes(
        settings.movies_dir, dry_run=dry_run
    )
    print(f"Indexed movie notes under {settings.movies_dir}.")

    for entry in entries:
        matches = _find_matching_notes(entry, title_index, upc_index, ean_index)
        if not matches:
            created = _handle_unmatched_entry(entry, settings, dry_run=dry_run)
            if created:
                stats.created += 1
            else:
                stats.unmatched += 1
            continue
        for path in matches:
            note = MovieNote.load(path)
            if _update_note_with_entry(note, entry, dry_run=dry_run):
                stats.updated += 1

    return stats


def _find_matching_notes(
    entry: BluRayEntry,
    title_index: dict,
    upc_index: dict,
    ean_index: dict,
) -> Set[Path]:
    matches: Set[Path] = set()
    if entry.upc and entry.upc in upc_index:
        matches.update(upc_index[entry.upc])
    if entry.ean and entry.ean in ean_index:
        matches.update(ean_index[entry.ean])
    if not matches and entry.norm_title in title_index:
        matches.update(title_index[entry.norm_title])
    return matches


def _update_note_with_entry(note: MovieNote, entry: BluRayEntry, dry_run: bool) -> bool:
    changed = False

    purchased_on = ensure_list(note.frontmatter.get("purchased_on"))
    note.frontmatter["purchased_on"] = purchased_on
    changed |= _coerce_frontmatter_list(note.frontmatter, "bluray_purchase_dates")
    changed |= _coerce_frontmatter_list(note.frontmatter, "upc")
    changed |= _coerce_frontmatter_list(note.frontmatter, "ean")

    if entry.purchase_tag:
        if entry.purchase_tag not in purchased_on:
            purchased_on.append(entry.purchase_tag)
            changed = True

    if entry.purchase_date:
        dates = ensure_list(note.frontmatter.get("bluray_purchase_dates"))
        if entry.purchase_date not in dates:
            dates.append(entry.purchase_date)
            note.frontmatter["bluray_purchase_dates"] = dates
            changed = True

    if entry.upc:
        upcs = ensure_list(note.frontmatter.get("upc"))
        if entry.upc not in upcs:
            upcs.append(entry.upc)
            note.frontmatter["upc"] = upcs
            changed = True

    if entry.ean:
        eans = ensure_list(note.frontmatter.get("ean"))
        if entry.ean not in eans:
            eans.append(entry.ean)
            note.frontmatter["ean"] = eans
            changed = True

    if changed:
        if dry_run:
            print(f"DRY RUN: Would update {note.path.name}")
        else:
            note.save()
            print(f"Updated {note.path.name}")
    return changed


def _handle_unmatched_entry(entry: BluRayEntry, settings: Settings, *, dry_run: bool) -> bool:
    title = entry.clean_title or entry.raw_title
    note_path = new_note_path(settings.movies_dir, title)

    if dry_run:
        print(f"DRY RUN: Would create note {note_path.name} for '{entry.raw_title}'")
        return False

    frontmatter = {
        "title": title,
        "year": None,
        "tmdb_id": None,
        "poster_path": None,
        "plex_format": None,
        "purchased_on": [],
        "bluray_purchase_dates": [],
        "upc": [],
        "ean": [],
    }

    if entry.purchase_tag:
        frontmatter["purchased_on"].append(entry.purchase_tag)
    if entry.purchase_date:
        frontmatter["bluray_purchase_dates"].append(entry.purchase_date)
    if entry.upc:
        frontmatter["upc"].append(entry.upc)
    if entry.ean:
        frontmatter["ean"].append(entry.ean)

    note = MovieNote(path=note_path, frontmatter=frontmatter, body="")
    note.save()
    print(f"Created new note {note_path.name} from '{entry.raw_title}'")
    return True


def _coerce_frontmatter_list(frontmatter: dict, field: str) -> bool:
    value = frontmatter.get(field)
    if value is None or isinstance(value, list):
        return False
    frontmatter[field] = ensure_list(value)
    return True
