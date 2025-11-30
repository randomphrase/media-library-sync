#!/usr/bin/env python3
"""Legacy entry point for Blu-ray.com sync."""
from media_library_sync.bluray import sync_bluray_collection
from media_library_sync.config import load_settings


def main() -> None:
    settings = load_settings(None)
    stats = sync_bluray_collection(settings)
    print(
        f"Blu-ray sync complete: {stats.updated} updated, {stats.created} created, {stats.unmatched} unmatched."
    )


if __name__ == "__main__":
    main()
