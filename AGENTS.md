# Repository Guidelines

## Project Structure & Module Organization
Two scripts drive the repository: `sync_to_bluray_com.py` consumes `collection.csv`, while `sync_to_tmdb.py` enriches Markdown notes inside `~/Documents/Notes/Media/Movies`. `pyproject.toml` and `uv.lock` define the tiny dependency set. Reuse the co-located helpers (frontmatter parsing, title normalization, Plex format classification) rather than cloning logic, and introduce new modules only when functionality clearly outgrows a single script.

## Build, Test, and Development Commands
Install dependencies with `uv sync`; only fall back to `pip install -e .` if `uv` is unavailable. Run the Blu-ray import via `uv run python sync_to_bluray_com.py`, ensuring `collection.csv` contains the latest export. Refresh TMDB/Plex metadata with `uv run python sync_to_tmdb.py`, which walks the directory pointed at by `MOVIES_DIR`. For quick debugging, drop into `uv run python -i sync_to_tmdb.py` and call helpers with sample YAML or CSV snippets.

## Coding Style & Naming Conventions
Keep indentation at 4 spaces, favor `pathlib.Path`, `yaml.safe_*`, and `requests`, and name functions in `snake_case`. Constants such as `MOVIES_DIR`, `TMDB_API_KEY`, and `PLEX_TOKEN` stay grouped at the top in `UPPER_SNAKE_CASE`. Always serialize metadata through `serialize_frontmatter` so Obsidian-friendly ordering holds, and document new YAML keys briefly in code comments or docstrings.

## Testing Guidelines
There is no automated suite yet, so add focused `pytest` modules whenever you change parsing, matching, or network code. Place cases under `tests/` (e.g., `tests/test_norm_title.py`) and run them with `uv run pytest`. Mock `requests.get` and filesystem reads (`Path.read_text`) so TMDB/Plex calls and Obsidian vaults are never required during CI, and include fixtures for malformed CSV lines or YAML without delimiters to guard against regressions.

## Commit & Pull Request Guidelines
Because no commit history exists, adopt concise, imperative subjects (`Add UPC fallback matching`) and keep each commit scoped to a single concern. Pull requests should summarize the behavior change, highlight migrations affecting note frontmatter or CSV schemas, and include the exact command(s) reviewers can run (e.g., `uv run python sync_to_bluray_com.py`). Attach screenshots only when demonstrating user-visible Obsidian template updates.

## Security & Configuration Tips
API keys and Plex tokens in the scripts act as placeholders—export real values locally (`export TMDB_API_KEY=...`, `export PLEX_TOKEN=...`) or load them via `.envrc`, and avoid committing secrets. Confirm that `MOVIES_DIR` points to a local vault before running imports, and keep personal `collection.csv` exports out of source control or provide redacted fixtures when sharing reproducible bug reports.
