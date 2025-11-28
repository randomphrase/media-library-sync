#!/usr/bin/env python3

import requests
import yaml
from pathlib import Path

TMDB_API_KEY = "3e9e9ab90276b993c5bf1c1c85f6ad85"
MOVIES_DIR = Path("~/Documents/Notes/Media/Movies").expanduser()

TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
TMDB_MOVIE_URL = "https://api.themoviedb.org/3/movie/{id}"

# Plex server info
PLEX_BASE_URL = "http://nas.girtby.info:32400"
PLEX_TOKEN = "xxV4f3DvCDJtY2wi2a7M"
LIBRARY_SECTION_ID = 7  # your Movies library section id

# ===================================

TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
TMDB_MOVIE_URL = "https://api.themoviedb.org/3/movie/{id}"
PLEX_ALL_MOVIES_URL = (
    f"{PLEX_BASE_URL}/library/sections/{LIBRARY_SECTION_ID}/all"
)


def parse_frontmatter(text: str):
    """Very simple frontmatter parser: YAML between --- lines at top of file."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    _, yaml_text, body = parts
    data = yaml.safe_load(yaml_text) or {}
    return data, body


def serialize_frontmatter(data: dict, body: str) -> str:
    yaml_text = yaml.safe_dump(data, sort_keys=False).strip()
    return f"---\n{yaml_text}\n---\n{body.lstrip()}"


# ---------- TMDB HELPERS ----------

def search_tmdb(title: str, year=None):
    params = {
        "api_key": TMDB_API_KEY,
        "query": title,
    }
    if year:
        params["year"] = year

    resp = requests.get(TMDB_SEARCH_URL, params=params)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if not results:
        return None

    if year:
        for r in results:
            rd = (r.get("release_date") or "")
            if rd.startswith(str(year)):
                return r

    return results[0]


def fetch_tmdb_movie(tmdb_id: int):
    resp = requests.get(
        TMDB_MOVIE_URL.format(id=tmdb_id),
        params={"api_key": TMDB_API_KEY},
    )
    resp.raise_for_status()
    return resp.json()


# ---------- PLEX HELPERS ----------

def fetch_plex_movies():
    """
    Fetch all movies from the Plex library section.
    Returns a dict keyed by (title_lower, year_int) -> list of media entries.
    """
    params = {
        "X-Plex-Token": PLEX_TOKEN,
        "type": 1,
        "X-Plex-Container-Start": 0,
        "X-Plex-Container-Size": 1000,
    }
    headers = {"Accept": "application/json"}

    resp = requests.get(PLEX_ALL_MOVIES_URL, params=params, headers=headers)
    resp.raise_for_status()
    data = resp.json()

    movies = data.get("MediaContainer", {}).get("Metadata", []) or []
    index = {}

    for item in movies:
        title = item.get("title")
        year = item.get("year")
        if not title:
            continue

        key = (title.lower(), int(year) if year is not None else None)
        media_list = item.get("Media", []) or []
        index.setdefault(key, []).extend(media_list)

    return index


def classify_plex_format(media_list):
    """
    Given a list of Plex Media entries, return a single best format string:
    'UHD', '1080p', '720p', 'SD', or 'Unknown'.
    """
    ranks = {"uhd": 4, "4k": 4, "1080": 3, "1080p": 3, "720": 2, "720p": 2,
             "576": 1, "480": 1}
    best_rank = 0
    best_label = "Unknown"

    for media in media_list:
        res = (media.get("videoResolution") or "").lower()
        rank = ranks.get(res, 0)
        if rank > best_rank:
            best_rank = rank
            if rank == 4:
                best_label = "UHD"
            elif rank == 3:
                best_label = "1080p"
            elif rank == 2:
                best_label = "720p"
            elif rank == 1:
                best_label = "SD"

    return best_label


# ---------- MAIN LOGIC ----------

def main():
    # 1) Fetch Plex metadata once
    print("Fetching movie metadata from Plex...")
    plex_index = fetch_plex_movies()
    print(f"  Got Plex metadata for {len(plex_index)} title/year combinations.\n")

    for md_file in MOVIES_DIR.glob("*.md"):
        text = md_file.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)

        title = fm.get("title") or md_file.stem
        year = fm.get("year")
        tmdb_id = fm.get("tmdb_id")
        poster_path = fm.get("poster_path")

        print(f"Processing {title!r} ({year})...")

        # --- TMDB ENRICHMENT ---

        # 1) Populate tmdb_id if missing
        if not tmdb_id:
            try:
                result = search_tmdb(title, year)
            except Exception as e:
                print(f"  TMDB search error: {e}")
                result = None

            if result:
                tmdb_id = result["id"]
                fm["tmdb_id"] = tmdb_id
                if not poster_path:
                    poster_path = result.get("poster_path")
                print(f"  TMDB id set to {tmdb_id}, poster_path={poster_path}")
            else:
                print("  No TMDB result; skipping tmdb_id/poster_path enrichment.")

        # 2) Populate poster_path if tmdb_id exists but poster_path missing
        if tmdb_id and not poster_path:
            try:
                data = fetch_tmdb_movie(tmdb_id)
                poster_path = data.get("poster_path")
                print(f"  Retrieved poster_path={poster_path} from TMDB.")
            except Exception as e:
                print(f"  TMDB movie fetch error: {e}")

        if poster_path:
            fm["poster_path"] = poster_path

        # --- PLEX FORMAT ENRICHMENT ---

        key = (title.lower(), int(year) if year is not None else None)
        media_list = plex_index.get(key, [])

        if not media_list:
            print("  No Plex match found for title/year; leaving plex_format unchanged.\n")
            new_text = serialize_frontmatter(fm, body)
            md_file.write_text(new_text, encoding="utf-8")
            continue

        plex_format = classify_plex_format(media_list)
        fm["plex_format"] = plex_format
        print(f"  plex_format set to {plex_format}.\n")

        new_text = serialize_frontmatter(fm, body)
        md_file.write_text(new_text, encoding="utf-8")


if __name__ == "__main__":
    main()

if __name__ == "__main__":
    main()
