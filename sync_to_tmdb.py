#!/usr/bin/env python3
"""Legacy entry point for TMDB/Plex sync."""
from media_library_sync.config import load_settings
from media_library_sync.tmdb_sync import sync_tmdb_and_plex


def main() -> None:
    settings = load_settings(None)
    sync_tmdb_and_plex(settings)
    print("TMDB/Plex sync complete.")


if __name__ == "__main__":
    main()
