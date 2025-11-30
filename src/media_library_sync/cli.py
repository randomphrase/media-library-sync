"""Command-line interface for media-library-sync."""
from __future__ import annotations

import argparse

from .bluray import sync_bluray_collection
from .config import load_settings
from .tmdb_sync import sync_tmdb_and_plex


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Media library synchronization toolkit")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Optional path to config.yml",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    bluray = subparsers.add_parser("bluray", help="Sync Blu-ray.com CSV into notes")
    bluray.add_argument("--dry-run", action="store_true", help="Log actions without writing files")

    tmdb = subparsers.add_parser("tmdb", help="Sync TMDB metadata and Plex formats")
    tmdb.add_argument("--dry-run", action="store_true")
    tmdb.add_argument("--skip-plex", action="store_true", help="Skip Plex format updates")

    all_cmd = subparsers.add_parser("all", help="Run both Blu-ray and TMDB/Plex syncs")
    all_cmd.add_argument("--dry-run", action="store_true")

    return parser


def main(args: list[str] | None = None) -> None:
    parser = build_parser()
    namespace = parser.parse_args(args=args)
    settings = load_settings(namespace.config)

    if namespace.command == "bluray":
        stats = sync_bluray_collection(settings, dry_run=namespace.dry_run)
        print(
            f"Blu-ray sync complete: {stats.updated} updated, {stats.created} created, {stats.unmatched} unmatched."
        )
    elif namespace.command == "tmdb":
        sync_tmdb_and_plex(
            settings,
            dry_run=namespace.dry_run,
            skip_plex=namespace.skip_plex,
        )
        print("TMDB/Plex sync complete.")
    elif namespace.command == "all":
        stats = sync_bluray_collection(settings, dry_run=namespace.dry_run)
        print(
            f"Blu-ray sync complete: {stats.updated} updated, {stats.created} created, {stats.unmatched} unmatched."
        )
        sync_tmdb_and_plex(settings, dry_run=namespace.dry_run)
        print("TMDB/Plex sync complete.")
    else:
        parser.error("Unknown command")


if __name__ == "__main__":
    main()
