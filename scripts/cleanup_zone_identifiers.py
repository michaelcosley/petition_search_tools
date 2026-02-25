#!/usr/bin/env python3
"""
Remove Zone.Identifier alternate data stream files from the project.
These are created by Windows when files are downloaded from the internet.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    removed = 0
    for path in ROOT.rglob("*:Zone.Identifier"):
        if path.is_file():
            path.unlink()
            removed += 1
            print(f"  Removed: {path.relative_to(ROOT)}")
    print(f"\nRemoved {removed} Zone.Identifier file(s)")


if __name__ == "__main__":
    main()
