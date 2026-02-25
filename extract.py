#!/usr/bin/env python3
"""
CLI to run extraction pipelines: citations or section headings.

Usage:
  python extract.py citations   # Extract USC, CFR, MPEP citations → output/citations_YYYY-MM-DD.xlsx
  python extract.py sections    # Extract section headings → output/headings_YYYY-MM-DD.xlsx + .txt
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run extraction pipelines on text files in data/text_files/",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python extract.py citations   Extract USC, CFR, MPEP citations
  python extract.py sections    Extract section headings (all-caps lines)
        """,
    )
    parser.add_argument(
        "command",
        choices=["citations", "sections"],
        help="citations: USC/CFR/MPEP → output/citations_*.xlsx | sections: headings → output/headings_*.xlsx",
    )
    args = parser.parse_args()

    if args.command == "citations":
        from src.extraction.extract_citations import main as run_citations
        run_citations()
    else:
        from src.extraction.extract_section_headings import main as run_sections
        run_sections()


if __name__ == "__main__":
    main()
