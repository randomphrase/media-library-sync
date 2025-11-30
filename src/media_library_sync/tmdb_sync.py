"""TMDB enrichment and Plex format synchronization."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import requests

from .config import Settings
from .notes import MovieNote

TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
TMDB_MOVIE_URL = "https://api.themoviedb.org/3/movie/{id}"


def sync_tmdb_and_plex(
    settings: Settings,
    *,
    dry_run: bool = False,
    skip_plex: bool = False,
) -> None:
    plex_index = {}
    if not skip_plex:
        plex_index = _fetch_plex_movies(settings)
        if plex_index:
            print(f"Fetched Plex metadata for {len(plex_index)} title/year combos.")
        else:
            print("Plex metadata unavailable; plex_format updates skipped.")

    api_key = settings.tmdb.api_key
    if not api_key:
        print("TMDB_API_KEY not configured; TMDB enrichment skipped.")

    for md_file in settings.movies_dir.glob("*.md"):
        note = MovieNote.load(md_file)
        note.ensure_safe_filename(dry_run=dry_run)

        metadata_changed = False

        if api_key:
            metadata_changed |= _update_tmdb_fields(note, api_key)

        if plex_index:
            metadata_changed |= _update_plex_format(note, plex_index)

        if metadata_changed:
            if dry_run:
                print(f"DRY RUN: Would update {note.path.name}")
            else:
                note.save()
                print(f"Updated {note.path.name}")


def _update_tmdb_fields(note: MovieNote, api_key: str) -> bool:
    fm = note.frontmatter
    title = fm.get("title") or note.path.stem
    tmdb_id = fm.get("tmdb_id")
    poster_path = fm.get("poster_path")
    changed = False

    if not tmdb_id:
        result = _search_tmdb(title, fm.get("year"), api_key)
        if result:
            tmdb_id = result.get("id")
            fm["tmdb_id"] = tmdb_id
            poster_path = poster_path or result.get("poster_path")
            release_year = _extract_year_from_release_date(result.get("release_date"))
            if _apply_year_if_missing(fm, release_year):
                changed = True
            changed = True

    needs_movie_fetch = tmdb_id and (not poster_path or not fm.get("year"))
    if needs_movie_fetch:
        data = _fetch_tmdb_movie(tmdb_id, api_key)
        if data:
            poster_path = data.get("poster_path") or poster_path
            release_year = _extract_year_from_release_date(data.get("release_date"))
            if _apply_year_if_missing(fm, release_year):
                changed = True
            if poster_path and fm.get("poster_path") != poster_path:
                fm["poster_path"] = poster_path
                changed = True
    elif poster_path:
        fm["poster_path"] = poster_path
    return changed


def _search_tmdb(title: str, year, api_key: str):
    params = {"api_key": api_key, "query": title}
    if year:
        params["year"] = year
    try:
        resp = requests.get(TMDB_SEARCH_URL, params=params, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"TMDB search error for {title!r}: {exc}")
        return None
    results = resp.json().get("results", [])
    if not results:
        return None
    if year:
        for candidate in results:
            release = candidate.get("release_date") or ""
            if release.startswith(str(year)):
                return candidate
    return results[0]


def _fetch_tmdb_movie(tmdb_id: int, api_key: str):
    try:
        resp = requests.get(
            TMDB_MOVIE_URL.format(id=tmdb_id),
            params={"api_key": api_key},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as exc:
        print(f"TMDB movie fetch error for {tmdb_id}: {exc}")
        return None


def _fetch_plex_movies(settings: Settings) -> Dict[Tuple[str, int | None], List[dict]]:
    plex = settings.plex
    if not (plex.base_url and plex.token and plex.library_section):
        return {}
    url = f"{plex.base_url}/library/sections/{plex.library_section}/all"
    params = {
        "X-Plex-Token": plex.token,
        "type": 1,
        "X-Plex-Container-Start": 0,
        "X-Plex-Container-Size": 1000,
    }
    headers = {"Accept": "application/json"}
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"Plex fetch error: {exc}")
        return {}

    data = resp.json()
    metadata = data.get("MediaContainer", {}).get("Metadata", []) or []
    index: Dict[Tuple[str, int | None], List[dict]] = {}
    for item in metadata:
        title = item.get("title")
        year = item.get("year")
        if not title:
            continue
        key = (title.lower(), int(year) if year is not None else None)
        media_list = item.get("Media", []) or []
        index.setdefault(key, []).extend(media_list)
    return index


def _update_plex_format(note: MovieNote, plex_index: Dict[Tuple[str, int | None], List[dict]]) -> bool:
    fm = note.frontmatter
    title = fm.get("title") or note.path.stem
    year = fm.get("year")
    key = (title.lower(), int(year) if year is not None else None)
    media_list = plex_index.get(key, [])
    if not media_list:
        return False
    new_format = _classify_plex_format(media_list)
    if not new_format:
        return False
    if fm.get("plex_format") == new_format:
        return False
    fm["plex_format"] = new_format
    return True


def _classify_plex_format(media_entries: List[dict]) -> str | None:
    ranks = {"uhd": 4, "4k": 4, "1080": 3, "1080p": 3, "720": 2, "720p": 2, "576": 1, "480": 1}
    best_rank = 0
    label = None
    for media in media_entries:
        res = (media.get("videoResolution") or "").lower()
        rank = ranks.get(res, 0)
        if rank > best_rank:
            best_rank = rank
            if rank == 4:
                label = "UHD"
            elif rank == 3:
                label = "1080p"
            elif rank == 2:
                label = "720p"
            elif rank == 1:
                label = "SD"
    return label


def _extract_year_from_release_date(value) -> int | None:
    if not value or not isinstance(value, str):
        return None
    parts = value.split("-", 1)
    if not parts or not parts[0].isdigit():
        return None
    year = int(parts[0])
    if 1880 <= year <= 2100:
        return year
    return None


def _apply_year_if_missing(frontmatter: dict, year: int | None) -> bool:
    if not year:
        return False
    if frontmatter.get("year"):
        return False
    frontmatter["year"] = year
    return True
