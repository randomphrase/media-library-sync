from media_library_sync.tmdb_sync import _apply_year_if_missing, _extract_year_from_release_date


def test_extract_year_from_release_date_parses_year():
    assert _extract_year_from_release_date("1999-03-31") == 1999
    assert _extract_year_from_release_date("2101-01-01") is None
    assert _extract_year_from_release_date(None) is None


def test_apply_year_if_missing_sets_once():
    fm = {}
    assert _apply_year_if_missing(fm, 1985) is True
    assert fm["year"] == 1985
    assert _apply_year_if_missing(fm, 1990) is False
