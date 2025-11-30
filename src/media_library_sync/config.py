"""Configuration loading for media-library-sync."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import os
import yaml

DEFAULT_MOVIES_DIR = Path("~/Documents/Notes/Media/Movies").expanduser()
DEFAULT_COLLECTION_CSV = Path("collection.csv")
@dataclass
class BluRaySettings:
    collection_csv: Path


@dataclass
class TMDBSettings:
    api_key: Optional[str]


@dataclass
class PlexSettings:
    base_url: Optional[str]
    token: Optional[str]
    library_section: Optional[int]


@dataclass
class Settings:
    movies_dir: Path
    bluray: BluRaySettings
    tmdb: TMDBSettings
    plex: PlexSettings


def _expand_path(value: str | Path, base: Optional[Path] = None) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute() and base is not None:
        path = base / path
    return path


def _load_yaml_config(config_path: Optional[Path]) -> Dict[str, Any]:
    if not config_path:
        return {}
    if not config_path.exists():
        return {}
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _pick(collection: Dict[str, Any], key: str, default: Any = None) -> Any:
    value = collection.get(key)
    return value if value is not None else default


def load_settings(config_path: str | Path | None = None) -> Settings:
    """Load configuration from ``config_path`` (if provided) and env vars."""
    path_obj = Path(config_path).expanduser() if config_path else None
    yaml_config = _load_yaml_config(path_obj)

    vault_root = yaml_config.get("vault_root")
    base_dir = Path(vault_root).expanduser() if vault_root else None

    movies_dir_env = os.environ.get("MOVIES_DIR")
    if movies_dir_env:
        movies_dir = Path(movies_dir_env).expanduser()
    else:
        movies_dir_cfg = yaml_config.get("movies_dir")
        if movies_dir_cfg:
            movies_dir = _expand_path(movies_dir_cfg, base_dir)
        else:
            movies_dir = DEFAULT_MOVIES_DIR

    collection_env = os.environ.get("COLLECTION_CSV")
    if collection_env:
        collection_csv = Path(collection_env).expanduser()
    else:
        bluray_cfg = yaml_config.get("bluray", {})
        collection_cfg = _pick(bluray_cfg, "collection_csv")
        if collection_cfg:
            collection_csv = _expand_path(collection_cfg)
        else:
            collection_csv = DEFAULT_COLLECTION_CSV

    bluray_settings = BluRaySettings(collection_csv=collection_csv)

    tmdb_api_key = os.environ.get("TMDB_API_KEY") or _pick(
        yaml_config.get("tmdb", {}), "api_key"
    )
    tmdb_settings = TMDBSettings(api_key=tmdb_api_key)

    plex_cfg = yaml_config.get("plex", {})
    plex_settings = PlexSettings(
        base_url=os.environ.get("PLEX_BASE_URL") or plex_cfg.get("base_url"),
        token=os.environ.get("PLEX_TOKEN") or plex_cfg.get("token"),
        library_section=int(os.environ["PLEX_LIBRARY_SECTION"])
        if "PLEX_LIBRARY_SECTION" in os.environ
        else (
            int(plex_cfg.get("library_section"))
            if plex_cfg.get("library_section") is not None
            else None
        ),
    )

    return Settings(
        movies_dir=movies_dir,
        bluray=bluray_settings,
        tmdb=tmdb_settings,
        plex=plex_settings,
    )
