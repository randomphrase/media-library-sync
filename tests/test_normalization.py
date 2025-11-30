from media_library_sync.normalization import sanitize_filename


def test_sanitize_filename_replaces_reserved_characters():
    title = "John Wick: Chapter 3 / Parabellum"
    safe = sanitize_filename(title)
    assert ":" not in safe
    assert "/" not in safe
    assert safe.startswith("John Wick-")
