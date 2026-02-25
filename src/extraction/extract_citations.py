#!/usr/bin/env python3
"""
Extract USC, CFR, and MPEP citations from text files in data/text_files/.
Outputs .xlsx with all occurrences and deduplicated summary.
Uses same config and page filtering as extract_section_headings.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import json
import re
from dataclasses import dataclass
from datetime import date

from openpyxl import Workbook

from src.extraction.cleaners.citation_cleaner import clean_citations
from src.extraction.petition_context import get_petition_context

INPUT_DIR = ROOT / "data" / "text_files"
OUTPUT_DIR = ROOT / "output"
CONFIG_PATH = ROOT / "config.json"

_PAGE_MARKER = re.compile(r"^--- PAGE (\d+) ---\s*$")

# Patterns to find citation-like text (capture full match for normalization)
# USC: 35 U.S.C. § 304, 35 USC 304, etc.
_USC_PAT = re.compile(
    r"\b(?:35|37)\s*U\.?\s*S\.?\s*C\.?\s*§?\s*\d[\d.]*(?:\([^)]+\))?",
    re.I,
)
# CFR: 37 CFR 1.181, 37 C.F.R. § 1.181, CFR 1.182, etc.
_CFR_PAT = re.compile(
    r"\b(?:37|35)\s*(?:C\.?F\.?R\.?|CFR|CER§|C\.?E\.?F\.?R\.?)\s*§?\s*\d[\d.]*(?:\([^)]+\))?",
    re.I,
)
# Also match "CFR 1.182" without 37/35 prefix
_CFR_STANDALONE_PAT = re.compile(
    r"\bCFR\s+§?\s*\d[\d.]*(?:\([^)]+\))?",
    re.I,
)
# MPEP: MPEP § 2267, MPEP 2266.03, etc.
_MPEP_PAT = re.compile(
    r"\bMPEP\s*§?\s*\d[\d.]*(?:\([^)]+\))?",
    re.I,
)


def _classify_citation(raw: str) -> str:
    """Return USC, CFR, or MPEP based on raw match."""
    u = raw.upper()
    if "U.S.C" in u or "USC" in u:
        return "USC"
    if "MPEP" in u:
        return "MPEP"
    return "CFR"


# Section numbers: 1.181, 304, 2267 - not bare 37 or 35
_CONTINUATION_PAT = re.compile(
    r"[, and]+\s*(\d+\.\d+(?:\([^)]+\))?|\d{3,}(?:\([^)]+\))?)",
    re.I,
)

# Exclude 4-digit years (e.g. 2024) from section numbers
_YEAR_PAT = re.compile(r"^(19|20)\d{2}$")


def _is_year_like(section: str) -> bool:
    """True if section looks like a year (1990-2099), not a real section number."""
    base = re.sub(r"\([^)]+\)$", "", section).strip()
    return bool(_YEAR_PAT.match(base))


def _extract_citations_from_line(line: str) -> list[tuple[str, str]]:
    """
    Find all citation-like substrings in a line.
    Returns list of (normalized_citation, citation_type).
    Handles comma-separated sections (e.g. "37 CFR 1.181, 1.182") by expanding.
    """
    results: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(citation: str, ctype: str) -> None:
        norm = clean_citations(citation)
        key = (norm or citation, ctype)
        if key in seen:
            return
        seen.add(key)
        results.append(key)

    # USC
    for m in _USC_PAT.finditer(line):
        raw = m.group(0)
        sec_match = re.search(r"\d[\d.]*(?:\([^)]+\))?\s*$", raw)
        if sec_match and _is_year_like(sec_match.group(0).strip()):
            continue
        add(raw, "USC")

    # CFR - including continuations like ", 1.182" after "37 CFR 1.181"
    for m in _CFR_PAT.finditer(line):
        raw = m.group(0)
        sec_match = re.search(r"\d[\d.]*(?:\([^)]+\))?\s*$", raw)
        if sec_match and _is_year_like(sec_match.group(0).strip()):
            continue
        add(raw, "CFR")
        # Extract prefix (e.g. "37 CFR ") for continuations
        prefix_match = re.match(r"^((?:37|35)\s*(?:C\.?F\.?R\.?|CFR)\s*§?\s*)", raw, re.I)
        if prefix_match:
            prefix = prefix_match.group(1)
            rest = line[m.end() :]
            for cont in _CONTINUATION_PAT.finditer(rest):
                sec = cont.group(1)
                if _is_year_like(sec):
                    continue
                add(f"{prefix}{sec}", "CFR")

    # CFR standalone - only if not already covered by _CFR_PAT (e.g. "CFR 1.182" without 37/35)
    cfr_spans = [m.span() for m in _CFR_PAT.finditer(line)]
    for m in _CFR_STANDALONE_PAT.finditer(line):
        if any(s[0] <= m.start() < s[1] for s in cfr_spans):
            continue  # Skip if inside a 37/35 CFR match
        raw = m.group(0)
        sec_match = re.search(r"\d[\d.]*(?:\([^)]+\))?\s*$", raw)
        if sec_match and _is_year_like(sec_match.group(0).strip()):
            continue
        add(raw, "CFR")
        prefix_match = re.match(r"^(CFR\s*§?\s*)", raw, re.I)
        if prefix_match:
            prefix = prefix_match.group(1)
            rest = line[m.end() :]
            for cont in _CONTINUATION_PAT.finditer(rest):
                sec = cont.group(1)
                if _is_year_like(sec):
                    continue
                add(f"{prefix}{sec}", "CFR")

    # MPEP
    for m in _MPEP_PAT.finditer(line):
        add(m.group(0), "MPEP")

    return results


def load_config() -> dict:
    """Load config from config.json."""
    defaults = {"recursive": True, "subdir": "", "filter_ptol_forms": True, "filter_transmittal_form": True}
    if not CONFIG_PATH.exists():
        return defaults
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return {**defaults, **data}
    except Exception as e:
        print(f"Warning: Could not load config ({e}), using defaults")
        return defaults


def _get_filtered_pages(content: str, config: dict) -> list[str]:
    """Split by form feed and filter PTOL/transmittal pages."""
    pages = content.split("\f")
    if len(pages) <= 1:
        return pages if pages else [content]

    filter_ptol = config.get("filter_ptol_forms", False)
    filter_transmittal = config.get("filter_transmittal_form", False)
    if not filter_ptol and not filter_transmittal:
        return pages

    from src.filters import ptol_form_filter, transmittal_form_filter

    kept = []
    for page in pages:
        if not page.strip():
            continue
        if filter_ptol and ptol_form_filter.should_filter_page(page):
            continue
        if filter_transmittal and transmittal_form_filter.should_filter_page(page):
            continue
        kept.append(page)
    return kept


@dataclass
class CitationRow:
    source_file: str
    page: str
    line_number: int
    citation: str
    citation_type: str
    context: str
    petition_context: str  # petition_under | pursuant_to | in_accordance_with | ""


def extract_citations() -> list[CitationRow]:
    """Extract all citations from text files."""
    config = load_config()
    recursive = config.get("recursive", True)
    subdir = config.get("subdir", "").strip()

    search_dir = INPUT_DIR / subdir if subdir else INPUT_DIR
    results: list[CitationRow] = []

    if not search_dir.exists():
        print(f"Input directory not found: {search_dir}")
        return results

    txt_files = sorted(search_dir.rglob("*.txt")) if recursive else sorted(search_dir.glob("*.txt"))
    if not txt_files:
        print(f"No .txt files found in {search_dir}")
        return results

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

        pages = _get_filtered_pages(content, config)
        line_num = 0
        current_page = ""

        for page in pages:
            for raw_line in page.splitlines():
                line_num += 1
                stripped = raw_line.strip()

                # Update page from marker
                pm = _PAGE_MARKER.match(stripped)
                if pm:
                    current_page = pm.group(1)
                    continue
                if not stripped:
                    continue

                citations = _extract_citations_from_line(stripped)
                petition_ctx = get_petition_context(stripped)
                for citation, ctype in citations:
                    results.append(
                        CitationRow(
                            source_file=source_file,
                            page=current_page,
                            line_number=line_num,
                            citation=citation,
                            citation_type=ctype,
                            context=stripped,
                            petition_context=petition_ctx,
                        )
                    )

    return results


def main() -> None:
    config = load_config()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    xlsx_path = OUTPUT_DIR / f"citations_{today}.xlsx"

    rows = extract_citations()

    headers_all = ["source_file", "page", "line_number", "citation", "citation_type", "petition_context", "context"]
    headers_dedup = ["citation", "count", "citation_type", "petition_context", "source_file", "page", "line_number", "context"]

    wb = Workbook()

    # Sheet 1: All
    ws1 = wb.active
    ws1.title = "All"
    ws1.append(headers_all)
    for r in rows:
        ws1.append([r.source_file, r.page, r.line_number, r.citation, r.citation_type, r.petition_context, r.context])

    # Sheet 2: Deduplicated by (citation, source_file)
    ws2 = wb.create_sheet("Deduplicated")
    ws2.append(headers_dedup)
    key_to_count: dict[tuple[str, str], int] = {}
    key_to_row: dict[tuple[str, str], CitationRow] = {}
    for r in rows:
        key = (r.citation, r.source_file)
        key_to_count[key] = key_to_count.get(key, 0) + 1
        if key not in key_to_row:
            key_to_row[key] = r

    for (citation, source_file), count in sorted(key_to_count.items(), key=lambda x: -x[1]):
        r = key_to_row[(citation, source_file)]
        ws2.append([citation, count, r.citation_type, r.petition_context, r.source_file, r.page, r.line_number, r.context])

    wb.save(xlsx_path)

    print(f"Extracted {len(rows)} citations from {len(set(r.source_file for r in rows))} files")
    print(f"  Excel: {xlsx_path}")


if __name__ == "__main__":
    main()
