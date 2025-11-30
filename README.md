# `media-library-sync`

### Local-first synchronization of Plex, Blu-ray.com, TMDB, and Obsidian movie metadata

## Overview

`media-library-sync` is a lightweight, local-first toolkit that unifies metadata across multiple movie-related systems—Plex, Blu-ray.com, TMDB—and merges them into structured Markdown notes within an Obsidian vault.

The goal is simple:

> **Obsidian becomes the canonical, human-readable representation of the entire movie library, enriched by authoritative external metadata sources.**

This project emphasizes transparency, portability, and total user ownership: all data is stored locally, all transformations are visible, and no external cloud components are required.

---

## Motivation

The user maintains:

* **A Plex server** — truth for actual video files and formats (`UHD`, `1080p`, codecs)
* **A Blu-ray.com collection** — truth for physical discs, UPC/EAN barcodes, and purchase dates
* **TMDB metadata** — canonical movie IDs, poster paths, high-quality metadata
* **An Obsidian vault** — the curated top layer where all information should converge

Individually, each system is good. Together, they become *excellent*—but only if stitched together cleanly.

Without tooling, inconsistencies arise:

* Plex doesn’t know about physical editions
* Blu-ray.com doesn’t know what’s in Plex
* TMDB IDs / posters need to be filled in consistently
* Obsidian should be the “source of truth” for *your* library, but it needs input from everywhere

`media-library-sync` exists to unify all this.

---

## High-Level Architecture

### **Sources of Truth**

| System              | Provides                                     |
| ------------------- | -------------------------------------------- |
| **Plex**            | File presence, resolution/format, codecs     |
| **Blu-ray.com CSV** | Physical discs owned, purchase date, UPC/EAN |
| **TMDB**            | Canonical metadata (`tmdb_id`, posters)      |
| **Obsidian**        | Human-curated overview & annotations         |

**Important:**
All sync operations are **one-way** *into* Obsidian.
Nothing modifies Plex or Blu-ray.com.

---

## Obsidian Vault Structure

All movie notes live under:

```
~/Documents/Notes/Media/Movies/
```

Each movie is represented as a Markdown file with YAML frontmatter:

```yaml
title: "The Abyss"
year: 2023
tmdb_id: 933131
poster_path: "/abc123.jpg"

plex_format: "UHD"

purchased_on:
  - 4kbluray
bluray_purchase_dates:
  - "2024-11-20"
```

Obsidian’s Bases or Dataview can surface these fields in tables, galleries, or dashboards.

---

## What `media-library-sync` Does

This project ships as an installable Python package plus a CLI entry point.

### Installation & CLI Usage

Install dependencies with `uv sync`, then invoke the CLI:

```bash
uv run media-library-sync bluray             # import Blu-ray.com CSV
uv run media-library-sync tmdb               # enrich with TMDB + Plex
uv run media-library-sync tmdb --skip-plex   # skip Plex requests
uv run media-library-sync all                # run both modules
```

Use `--config path/to/config.yml` to override the default configuration (movies directory, Plex tokens, etc.), and `--dry-run` to see pending changes without writing files. Legacy scripts (`sync_to_bluray_com.py`, `sync_to_tmdb.py`) now call into the same package for backwards compatibility.

### Current / Planned Sync Modules

#### **1. TMDB Sync**

* Adds `tmdb_id` to notes missing it
* Fetches `poster_path`
* (Optionally) adds year, runtime, tagline, genres

#### **2. Plex Sync**

* Connects to Plex’s local XML API
* Updates:

  * `plex_format` (`UHD` / `1080p` / `720p` / `SD`)
* Ensures Obsidian reflects **what files are actually present**

#### **3. Blu-ray.com CSV Sync**

* Parses `collection.csv`
* Updates:

  * `purchased_on` (`bluray`, `4kbluray`, `itunes`, etc.)
  * `bluray_purchase_dates`
  * `upc`
  * `ean`
* Matching logic:

  * UPC/EAN match (strongest)
  * Normalized title fallback
  * Reports unmatched CSV rows so you can wire their UPC/EAN into existing notes; filenames are sanitized automatically whenever notes are renamed to avoid Obsidian Sync conflicts
* Supports box set handling via manual UPC wiring

---

## Intended Project Structure

The long-term shape of the project should be:

```
media-library-sync/
  media_library_sync/
    __init__.py
    config.py
    obsidian.py
    tmdb_sync.py
    plex_sync.py
    bluray_csv_sync.py
    utils.py
  media-library-sync.py      # CLI entry point
  config.example.yml
  README.md
  pyproject.toml
```

### CLI Commands

Examples of how the unified CLI should behave:

```bash
media-library-sync tmdb
media-library-sync plex
media-library-sync bluray
media-library-sync all
```

### Config file (`config.yml`)

```yaml
vault_root: "/Users/alastair/Documents/Notes"
movies_dir: "Media/Movies"

plex:
  base_url: "http://plex.girtby.info:32400"
  token: "XXXX"

tmdb:
  api_key: "XXXX"

bluray:
  collection_csv: "/Users/alastair/Downloads/collection.csv"
```

---

## Core Design Principles

These guide all future development:

### **1. Local-first**

* Everything runs on the user’s machine
* No databases, no servers, no cloud sync
* Markdown and YAML are the storage layer

### **2. Transparent**

* Obsidian notes are human-readable
* Git diffs clearly show all changes
* Scripts log exactly what they update

### **3. Idempotent**

* Running sync multiple times should not duplicate data
* Lists deduple cleanly
* Fields are only filled in if missing or mismatched

### **4. Respect manual edits**

* If information exists in the frontmatter, scripts only enhance it
* Obsidian is the user’s curated “final word”

### **5. Modular & Orthogonal**

* Each sync module does exactly one thing
* TMDB sync never touches `purchased_on`
* Plex sync never touches `tmdb_id`
* Blu-ray sync never overrides Plex format

---

## Future Work (for coding agents)

A coding agent can extend the project in the following directions:

### **A. Build the unified CLI wrapper**

* Subcommands
* Logging
* Dry-run mode
* Verbose mode

### **B. Add persistence / caching**

* Cache TMDB lookups (ID + poster path)
* Cache Plex metadata snapshots
* Cache parsed CSV rows

### **C. Extend metadata**

* TMDB: runtime, genres, tagline, collection ID
* Blu-ray.com: optional scraping for edition details
* Plex: audio codecs, HDR flags

### **D. Upgrade analytics**

* Identify “upgrade candidates” (HD owned → no UHD disc)
* Prioritize by:

  * your rating
  * TMDB score
  * existing Plex quality
  * desired format (`4K-only` preference)

### **E. Tests**

* Fixtures for frontmatter parsing
* Mocked Plex/TMDB responses
* Title normalization tests

### **F. Optional UI integrations**

* Obsidian command palette commands via shell scripts
* macOS Shortcut triggers
* A mini local web dashboard (if desired)

---

## Summary

`media-library-sync` is the evolution of a very personal, high-quality movie collection management tool. It unifies metadata across Plex, Blu-ray.com, TMDB, and Obsidian into a single, curated, human-readable library.

This README provides all context needed for a coding agent—or future developer—to confidently extend the system, refactor it, or build the unified CLI.
