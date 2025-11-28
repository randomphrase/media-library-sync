#!/usr/bin/env python3

import csv
import re
from datetime import datetime
from pathlib import Path

import yaml

# ========= CONFIGURE THESE =========

MOVIES_DIR = Path("~/Documents/Notes/Media/Movies").expanduser()
COLLECTION_CSV = Path("collection.csv")  # in current working dir

# Blu-ray.com CSV columns (note the leading spaces on some)
TITLE_COL = "Title"
UPC_COL = " UPC"
EAN_COL = " EAN"
DATE_ADDED_COL = " Date added"

# ===================================


def parse_frontmatter(text: str):
    """YAML frontmatter between --- lines at top of file."""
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


def norm_title(s: str) -> str:
    """
    Normalise titles for matching:
    - lowercase
    - remove obvious format markers (4K, UHD, 3D, 'blu-ray', etc.)
    - strip trailing bracketed junk
    - keep only alnum+space
    """
    if not s:
        return ""
    s = s.lower()

    for junk in [
        "4k ultra hd", "4k uhd", "4k", "uhd",
        "3d",
        "blu-ray", "blu ray", "dvd", "combo pack",
        "[blu-ray]", "[4k]", "(4k ultra hd)", "(uhd)",
    ]:
        s = s.replace(junk, "")

    # remove trailing "(Something)" at the end
    s = re.sub(r"\s*\([^)]*\)$", "", s)

    # keep only letters, numbers, spaces
    s = "".join(ch for ch in s if ch.isalnum() or ch.isspace())
    return s.strip()


def clean_title_display(s: str) -> str:
    """
    Make a nicer movie note title from the Blu-ray.com title:
    remove obvious format markers but keep original casing.
    """
    if not s:
        return ""
    out = s
    patterns = [
        r"\s*\b4K Ultra HD\b",
        r"\s*\b4K UHD\b",
        r"\s*\b4K\b",
        r"\s*\bUHD\b",
        r"\s*\bBlu[- ]ray\b",
        r"\s*\b3D\b",
    ]
    for pat in patterns:
        out = re.sub(pat, "", out, flags=re.IGNORECASE)

    # remove trailing parenthetical junk: "(Steelbook)", "(2-Disc Set)" etc
    out = re.sub(r"\s*\([^)]*\)$", "", out).strip()
    # collapse multiple spaces
    out = re.sub(r"\s+", " ", out)
    return out.strip(" -")


def parse_purchase_date(s: str):
    """
    Try to parse Blu-ray.com ' Date added' into ISO 'YYYY-MM-DD'.
    It often looks like 'December 25 2014'.
    """
    if not s or not isinstance(s, str):
        return None
    s = s.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d %Y"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.date().isoformat()
        except ValueError:
            continue
    return None


def determine_purchase_tag_from_title(title: str):
    """
    Decide 'bluray' vs '4kbluray' based on the title string.
    Crude but works well for things like 'The Abyss 4K'.
    """
    if not title:
        return None
    t = title.lower()
    if "4k" in t or "ultra hd" in t or "uhd" in t:
        return "4kbluray"
    # assume everything else in this export is Blu-ray
    return "bluray"


def ensure_list(field_value):
    """Normalize a field to a list (or None -> [])."""
    if field_value is None:
        return []
    if isinstance(field_value, list):
        return field_value
    return [str(field_value)]


def load_bluray_collection(csv_path: Path):
    """
    Load Blu-ray.com collection export into a list of entries.
    """
    entries = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = (row.get(TITLE_COL) or "").strip()
            if not title:
                continue

            purchase_date = parse_purchase_date(row.get(DATE_ADDED_COL, ""))
            purchase_tag = determine_purchase_tag_from_title(title)
            upc = (row.get(UPC_COL) or "").strip()
            ean = (row.get(EAN_COL) or "").strip()

            entries.append({
                "raw_title": title,
                "clean_title": clean_title_display(title),
                "norm_title": norm_title(title),
                "purchase_date": purchase_date,
                "purchase_tag": purchase_tag,
                "upc": upc if upc else None,
                "ean": ean if ean else None,
            })
    return entries


def index_movie_notes(movies_dir: Path):
    """
    Build indices of Obsidian movie notes:
    - by normalized title
    - by UPC
    - by EAN
    """
    title_index = {}
    upc_index = {}
    ean_index = {}

    for md_file in movies_dir.glob("*.md"):
        text = md_file.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)

        title = fm.get("title") or md_file.stem
        norm = norm_title(title)
        if norm:
            title_index.setdefault(norm, []).append(md_file)

        # index UPCs
        upcs = ensure_list(fm.get("upc"))
        for u in upcs:
            if u:
                upc_index.setdefault(u, []).append(md_file)

        # index EANs
        eans = ensure_list(fm.get("ean"))
        for e in eans:
            if e:
                ean_index.setdefault(e, []).append(md_file)

    return title_index, upc_index, ean_index


def create_new_movie_note(entry, movies_dir: Path):
    """
    Create a new movie note for a Blu-ray.com entry that doesn't match any
    existing note.
    """
    title = entry["clean_title"] or entry["raw_title"]
    safe_name = re.sub(r"[\\/]", "-", title)  # basic filename sanitization
    md_file = movies_dir / f"{safe_name}.md"

    if md_file.exists():
        # Extremely unlikely clash; naïve fallback
        n = 2
        while True:
            candidate = movies_dir / f"{safe_name} ({n}).md"
            if not candidate.exists():
                md_file = candidate
                break
            n += 1

    fm = {
        "title": title,
        "year": None,
        "tmdb_id": None,
        "poster_path": None,
        "purchased": [],
        "bluray_purchase_dates": [],
        "upc": [],
        "ean": [],
        "notes": "(Your notes here)",
    }

    # purchased
    tag = entry["purchase_tag"]
    if tag:
        fm["purchased"].append(tag)

    # purchase date
    if entry["purchase_date"]:
        fm["bluray_purchase_dates"].append(entry["purchase_date"])

    # barcodes
    if entry["upc"]:
        fm["upc"].append(entry["upc"])
    if entry["ean"]:
        fm["ean"].append(entry["ean"])

    body = ""
    md_file.write_text(serialize_frontmatter(fm, body), encoding="utf-8")
    print(f"Created new note: {md_file.name} (from '{entry['raw_title']}')")
    return md_file


def main():
    if not COLLECTION_CSV.exists():
        print(f"collection.csv not found at {COLLECTION_CSV}")
        return

    print(f"Loading Blu-ray.com collection from {COLLECTION_CSV}...")
    br_entries = load_bluray_collection(COLLECTION_CSV)
    print(f"  Loaded {len(br_entries)} rows.")

    print(f"Indexing movie notes in {MOVIES_DIR}...")
    title_index, upc_index, ean_index = index_movie_notes(MOVIES_DIR)
    total_notes = sum(len(v) for v in title_index.values())
    print(f"  Indexed ~{total_notes} notes (by title).\n")

    unmatched = []

    for entry in br_entries:
        norm = entry["norm_title"]
        upc = entry["upc"]
        ean = entry["ean"]

        matched_files = set()

        # 1) Prefer barcode matches (for box sets / discs you've wired by UPC)
        if upc and upc in upc_index:
            for f in upc_index[upc]:
                matched_files.add(f)
        if ean and ean in ean_index:
            for f in ean_index[ean]:
                matched_files.add(f)

        # 2) Fall back to normalized title matching
        if not matched_files and norm in title_index:
            for f in title_index[norm]:
                matched_files.add(f)

        # 3) If no matches at all, we'll create a new note
        if not matched_files:
            unmatched.append(entry)
            continue

        # Update all matched notes
        for md_file in matched_files:
            text = md_file.read_text(encoding="utf-8")
            fm, body = parse_frontmatter(text)
            changed = False

            # bluray_purchase_dates
            if entry["purchase_date"]:
                dates = ensure_list(fm.get("bluray_purchase_dates"))
                if entry["purchase_date"] not in dates:
                    dates.append(entry["purchase_date"])
                    fm["bluray_purchase_dates"] = dates
                    changed = True

            # purchased multi-select
            tag = entry["purchase_tag"]
            if tag:
                purchased = ensure_list(fm.get("purchased"))
                if tag not in purchased:
                    purchased.append(tag)
                    fm["purchased"] = purchased
                    changed = True

            # upc list
            if entry["upc"]:
                upcs = ensure_list(fm.get("upc"))
                if entry["upc"] not in upcs:
                    upcs.append(entry["upc"])
                    fm["upc"] = upcs
                    changed = True

            # ean list
            if entry["ean"]:
                eans = ensure_list(fm.get("ean"))
                if entry["ean"] not in eans:
                    eans.append(entry["ean"])
                    fm["ean"] = eans
                    changed = True

            if changed:
                md_file.write_text(serialize_frontmatter(fm, body), encoding="utf-8")
                print(f"Updated {md_file.name}")

    # 4) Create notes for entries that didn't match anything
    if unmatched:
        print("\nCreating notes for unmatched Blu-ray.com rows...")
        for entry in unmatched:
            create_new_movie_note(entry, MOVIES_DIR)
    else:
        print("\nAll Blu-ray.com rows matched to notes; no new notes created.")


if __name__ == "__main__":
    main()

