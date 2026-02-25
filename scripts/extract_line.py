#!/usr/bin/env python3
"""
Search through text files for lines containing specified word(s).
Outputs a CSV with matching lines.
Config: config.json (recursive, subdir). Search terms: edit SEARCH_TERMS below.
"""

import csv
import json
import re
from datetime import date
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = ROOT / "data" / "text_files"
OUTPUT_DIR = ROOT / "output"
CONFIG_PATH = ROOT / "config.json"

# --- Edit this list to change search terms (case insensitive) ---
SEARCH_TERMS = ["PTOL"]


def load_config() -> dict:
    """Load config from config.json with defaults."""
    defaults = {"recursive": True, "subdir": ""}
    if not CONFIG_PATH.exists():
        return defaults
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return {**defaults, **data}
    except Exception as e:
        print(f"Warning: Could not load config ({e}), using defaults")
        return defaults


def line_matches(line: str, terms: list[str]) -> bool:
    """True if line contains any of the search terms (case insensitive)."""
    lower = line.lower()
    return any(t.lower() in lower for t in terms)


def extract_matching_lines() -> list[tuple[str, str, int, Optional[int]]]:
    """Return (line, source_file, line_number, page_number)."""
    config = load_config()
    recursive = config.get("recursive", True)
    subdir = config.get("subdir", "").strip()

    search_dir = INPUT_DIR / subdir if subdir else INPUT_DIR
    results: list[tuple[str, str, int, Optional[int]]] = []
    if not search_dir.exists():
        print(f"Input directory not found: {search_dir}")
        return results

    if recursive:
        txt_files = sorted(search_dir.rglob("*.txt"))
    else:
        txt_files = sorted(search_dir.glob("*.txt"))
    if not txt_files:
        print(f"No .txt files found in {search_dir}")
        return results

    page_marker = re.compile(r"^--- PAGE (\d+) ---\s*$")

    for path in txt_files:
        try:
            content = path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"Warning: Could not read {path.name}: {e}")
            continue

        try:
            source_file = str(path.relative_to(INPUT_DIR))
        except ValueError:
            source_file = path.name

        current_page: Optional[int] = None
        for i, raw_line in enumerate(content.splitlines(), start=1):
            stripped = raw_line.strip()
            m = page_marker.match(stripped)
            if m:
                current_page = int(m.group(1))
                continue
            if stripped and line_matches(stripped, SEARCH_TERMS):
                results.append((stripped, source_file, i, current_page))

    return results


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    terms_str = "_".join(SEARCH_TERMS).replace(" ", "_")[:30]
    csv_path = OUTPUT_DIR / f"extract_line_{terms_str}_{today}.csv"

    rows = extract_matching_lines()

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["line", "source_file", "line_number", "page_number"])
        for line, source, ln, page in rows:
            writer.writerow([line, source, ln, page or ""])

    print(f"Found {len(rows)} lines matching {SEARCH_TERMS}")
    print(f"  CSV: {csv_path}")


if __name__ == "__main__":
    main()
