#!/usr/bin/env python3
"""
Run section extraction on each file, identify the order in which categories appear,
and count the number of unique section orders across all files.
Output: text file with unique orders and how many files use each.
Config: config.json (recursive, subdir). Uses same extraction as extract_section_headings.
"""

import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.extraction.extract_section_headings import extract_headings, load_config
from src.extraction.title_merge import MergedTitle, merge_consecutive_titles

INPUT_DIR = ROOT / "data" / "text_files"
OUTPUT_DIR = ROOT / "output"


def _line_number(r) -> int:
    """Line number for ordering (HeadingRow or MergedTitle)."""
    if isinstance(r, MergedTitle):
        return r.line_number_start
    return r.line_number


def _category(r) -> str:
    """Category from HeadingRow or MergedTitle."""
    return getattr(r, "category", "") or ""


def extract_category_order_per_file() -> dict[str, tuple[str, ...]]:
    """
    Run extraction, merge titles, and return per-file category order.
    Returns {source_file: (cat1, cat2, ...)}. Skips empty categories.
    """
    rows = extract_headings()
    config = load_config()
    if config.get("merge_multi_line_titles", True):
        rows = merge_consecutive_titles(rows)

    # Group by source_file (rows are already sorted by source_file, line_number)
    by_file: dict[str, list] = defaultdict(list)
    for r in rows:
        by_file[r.source_file].append(r)

    # Sort each file's rows by line number and extract category sequence
    result: dict[str, tuple[str, ...]] = {}
    for source_file, file_rows in by_file.items():
        file_rows.sort(key=_line_number)
        categories = tuple(_category(r) for r in file_rows if _category(r))
        result[source_file] = categories

    return result


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    out_path = OUTPUT_DIR / f"section_orders_{today}.txt"

    print("Extracting section headings...")
    file_orders = extract_category_order_per_file()

    if not file_orders:
        print("No files processed. Check INPUT_DIR and config.")
        return

    # Count unique orders
    order_to_count: dict[tuple[str, ...], int] = defaultdict(int)
    order_to_files: dict[tuple[str, ...], list[str]] = defaultdict(list)

    for source_file, order in file_orders.items():
        order_to_count[order] += 1
        order_to_files[order].append(source_file)

    # Sort by count descending
    sorted_orders = sorted(
        order_to_count.items(),
        key=lambda x: -x[1],
    )

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"Section order analysis — {today}\n")
        f.write(f"Files processed: {len(file_orders)}\n")
        f.write(f"Unique section orders: {len(sorted_orders)}\n")
        f.write("\n" + "=" * 80 + "\n\n")

        for order, count in sorted_orders:
            f.write(f"Count: {count}\n")
            f.write(f"Order: {' → '.join(order)}\n")
            f.write("Files:\n")
            for fn in sorted(order_to_files[order]):
                f.write(f"  {fn}\n")
            f.write("\n")

    print(f"Processed {len(file_orders)} files")
    print(f"Found {len(sorted_orders)} unique section orders")
    print(f"Output: {out_path}")


if __name__ == "__main__":
    main()
