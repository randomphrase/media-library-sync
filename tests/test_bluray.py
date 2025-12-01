from media_library_sync.bluray import sync_bluray_collection
from media_library_sync.config import BluRaySettings, PlexSettings, Settings, TMDBSettings
from media_library_sync.frontmatter import parse_frontmatter


def test_unmatched_entries_create_notes(tmp_path):
    movies_dir = tmp_path / "Movies"
    movies_dir.mkdir()

    csv_path = tmp_path / "collection.csv"
    csv_path.write_text(
        "Title, UPC, EAN, Date added\n"
        "Predator Triple Feature,024543983200,,June 1 2020\n"
        "John Wick: Chapter 3,,,2023-07-01\n",
        encoding="utf-8",
    )

    settings = Settings(
        movies_dir=movies_dir,
        bluray=BluRaySettings(collection_csv=csv_path),
        tmdb=TMDBSettings(api_key=None),
        plex=PlexSettings(base_url=None, token=None, library_section=None),
    )

    stats = sync_bluray_collection(settings)

    created_files = sorted(movies_dir.glob("*.md"))
    assert len(created_files) == 2
    predator = next(p for p in created_files if "Predator" in p.name)
    frontmatter, _ = parse_frontmatter(predator.read_text(encoding="utf-8"))
    assert frontmatter["title"].startswith("Predator Triple Feature")
    assert frontmatter["upc"] == ["024543983200"]
    assert frontmatter["purchased_on"] == ["bluray"]
    assert stats.created == 2


def test_existing_notes_with_invalid_names_are_renamed(tmp_path):
    movies_dir = tmp_path / "Movies"
    movies_dir.mkdir()

    invalid = movies_dir / "Master and Commander: The Far Side of the World.md"
    invalid.write_text(
        "---\n"
        "title: 'Master and Commander: The Far Side of the World'\n"
        "---\n",
        encoding="utf-8",
    )

    csv_path = tmp_path / "collection.csv"
    csv_path.write_text("Title, UPC, EAN, Date added\n", encoding="utf-8")

    settings = Settings(
        movies_dir=movies_dir,
        bluray=BluRaySettings(collection_csv=csv_path),
        tmdb=TMDBSettings(api_key=None),
        plex=PlexSettings(base_url=None, token=None, library_section=None),
    )

    sync_bluray_collection(settings)

    renamed = movies_dir / "Master and Commander- The Far Side of the World.md"
    assert renamed.exists()
    assert not invalid.exists()


def test_upc_field_converts_to_list(tmp_path):
    movies_dir = tmp_path / "Movies"
    movies_dir.mkdir()

    note_path = movies_dir / "Predator.md"
    note_path.write_text(
        "---\n"
        "title: Predator\n"
        "upc: '024543983200'\n"
        "---\n",
        encoding="utf-8",
    )

    csv_path = tmp_path / "collection.csv"
    csv_path.write_text(
        "Title, UPC, EAN, Date added\n"
        "Predator (1987),024543983200,,June 1 2020\n",
        encoding="utf-8",
    )

    settings = Settings(
        movies_dir=movies_dir,
        bluray=BluRaySettings(collection_csv=csv_path),
        tmdb=TMDBSettings(api_key=None),
        plex=PlexSettings(base_url=None, token=None, library_section=None),
    )

    sync_bluray_collection(settings)

    frontmatter, _ = parse_frontmatter(note_path.read_text(encoding="utf-8"))
    assert isinstance(frontmatter["upc"], list)
    assert frontmatter["upc"] == ["024543983200"]


def test_purchased_on_normalized_and_extended(tmp_path):
    movies_dir = tmp_path / "Movies"
    movies_dir.mkdir()

    note_path = movies_dir / "Blade Runner.md"
    note_path.write_text(
        "---\n"
        "title: Blade Runner\n"
        "purchased_on: bluray\n"
        "---\n",
        encoding="utf-8",
    )

    csv_path = tmp_path / "collection.csv"
    csv_path.write_text(
        "Title, UPC, EAN, Date added\n"
        "Blade Runner 4K,,,2022-02-02\n",
        encoding="utf-8",
    )

    settings = Settings(
        movies_dir=movies_dir,
        bluray=BluRaySettings(collection_csv=csv_path),
        tmdb=TMDBSettings(api_key=None),
        plex=PlexSettings(base_url=None, token=None, library_section=None),
    )

    sync_bluray_collection(settings)

    frontmatter, _ = parse_frontmatter(note_path.read_text(encoding="utf-8"))
    assert frontmatter["purchased_on"] == ["bluray", "4kbluray"]


def test_purchase_dates_not_duplicate_when_yaml_parses_date(tmp_path):
    movies_dir = tmp_path / "Movies"
    movies_dir.mkdir()

    note_path = movies_dir / "Predator.md"
    note_path.write_text(
        "---\n"
        "title: Predator\n"
        "bluray_purchase_dates:\n"
        "  - 2016-02-16\n"
        "---\n",
        encoding="utf-8",
    )

    csv_path = tmp_path / "collection.csv"
    csv_path.write_text(
        "Title, UPC, EAN, Date added\n"
        "Predator (1987),024543983200,,2016-02-16\n",
        encoding="utf-8",
    )

    settings = Settings(
        movies_dir=movies_dir,
        bluray=BluRaySettings(collection_csv=csv_path),
        tmdb=TMDBSettings(api_key=None),
        plex=PlexSettings(base_url=None, token=None, library_section=None),
    )

    sync_bluray_collection(settings)

    frontmatter, _ = parse_frontmatter(note_path.read_text(encoding="utf-8"))
    assert frontmatter["bluray_purchase_dates"] == ["2016-02-16"]
