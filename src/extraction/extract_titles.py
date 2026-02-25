#!/usr/bin/env python3
"""
Extract document titles from mixed-case lines containing trailing ": ALL-CAPS" fragments.
This is separate from all-caps section heading extraction.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

from src.extraction.normalization import normalize_line

ROOT = Path(__file__).resolve().parent.parent.parent
INPUT_DIR = ROOT / "data" / "text_files"
CONFIG_PATH = ROOT / "config.json"

_TITLE_FRAGMENT = re.compile(r":\s*([A-Z][A-Z0-9\s,.\-§/]+)\s*$")
_TITLE_START = re.compile(
    r"^(?:DECISION|CORRECTED\s+DECISION|PETITION|OPPOSITION|REQUEST|ORDER|"
    r"THIS\s+DECISION|THIS\s+IS\s+A\s+DECISION)\b",
    re.I,
)
_FOLLOW_FRAGMENT = re.compile(
    r"^(?:ON|THE|PETITION|PETITIONS|UNDER|FOR|TO|GRANTING|DENYING|DISMISSING|"
    r"REJECTING|BASED|FILED|PURSUANT|IN|OF)\b",
    re.I,
)
_CONTINUATION_ENDINGS = frozenset(
    "OF THE AND FOR TO IN ON UNDER REQUEST PETITION PETITIONS REEXAMINATION LAW "
    "AMENDMENT ENTRY REJECTION FILING ORDER RECONSIDERATION AUTHORIZATION "
    "MATTER SUSPENSION TERMINATION RULES DIRECTOR BOARD PATENT OWNER "
    "VACATE DENY GRANT DISMISS GRANTING DENYING DISMISSING CONSIDER "
    "FILED SUFFICIENT REASONABLE".split()
)


@dataclass
class TitleRow:
    raw_line: str
    normalized_line: str
    source_file: str
    line_number: int
    line_number_end: int
    merged_count: int
    classification: str = "KEEP"
    category: str = "Title"
    surrounding_context: str = ""


def load_config() -> dict:
    defaults = {
        "recursive": True,
        "subdir": "",
        "filter_ptol_forms": True,
        "filter_transmittal_form": True,
    }
    if not CONFIG_PATH.exists():
        return defaults
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return {**defaults, **data}
    except Exception:
        return defaults


def _get_filtered_pages(content: str, config: dict) -> list[str]:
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
        filter_out = False
        if filter_ptol and ptol_form_filter.should_filter_page(page):
            filter_out = True
        if filter_transmittal and transmittal_form_filter.should_filter_page(page):
            filter_out = True
        if not filter_out:
            kept.append(page)
    return kept


def _extract_fragment(line: str) -> str:
    stripped = line.strip()
    m = _TITLE_FRAGMENT.search(stripped)
    if not m:
        return ""
    frag = " ".join(m.group(1).split())
    frag = frag.rstrip(" .,:;!-")
    if not frag or not any(c.isalpha() for c in frag):
        return ""
    return frag


def _can_continue(prev_fragment: str, next_fragment: str) -> bool:
    prev_words = prev_fragment.strip().split()
    last = prev_words[-1].upper() if prev_words else ""
    if last in _CONTINUATION_ENDINGS:
        return True
    return bool(_FOLLOW_FRAGMENT.match(next_fragment))


def _is_title_candidate(fragments: list[str]) -> bool:
    if not fragments:
        return False
    first = fragments[0].strip()
    if not _TITLE_START.match(first):
        return False
    # Standalone DECISION is handled by section heading logic using next-line context
    if len(fragments) == 1 and first.upper() == "DECISION":
        return False
    return True


def extract_titles() -> list[TitleRow]:
    config = load_config()
    recursive = config.get("recursive", True)
    subdir = config.get("subdir", "").strip()

    search_dir = INPUT_DIR / subdir if subdir else INPUT_DIR
    if not search_dir.exists():
        return []

    txt_files = sorted(search_dir.rglob("*.txt")) if recursive else sorted(search_dir.glob("*.txt"))
    results: list[TitleRow] = []

    for path in txt_files:
        try:
            content = path.read_text(encoding="utf-8")
        except Exception:
            continue
        try:
            source_file = str(path.relative_to(INPUT_DIR))
        except ValueError:
            source_file = path.name

        pages = _get_filtered_pages(content, config)
        line_num = 0
        for page in pages:
            lines = page.splitlines()
            i = 0
            while i < len(lines):
                line_num += 1
                frag = _extract_fragment(lines[i])
                if not frag:
                    i += 1
                    continue

                fragments = [frag]
                raw_parts = [lines[i].strip()]
                start_line = line_num
                end_line = line_num
                j = i + 1
                j_line_num = line_num

                while j < len(lines) and len(fragments) < 4:
                    next_frag = _extract_fragment(lines[j])
                    if not next_frag:
                        break
                    if not _can_continue(fragments[-1], next_frag):
                        break
                    fragments.append(next_frag)
                    raw_parts.append(lines[j].strip())
                    j += 1
                    j_line_num += 1
                    end_line = j_line_num

                if _is_title_candidate(fragments):
                    combined_norm = normalize_line(" ".join(fragments))
                    if combined_norm:
                        results.append(
                            TitleRow(
                                raw_line=" ".join(raw_parts),
                                normalized_line=combined_norm,
                                source_file=source_file,
                                line_number=start_line,
                                line_number_end=end_line,
                                merged_count=len(fragments),
                            )
                        )

                consumed = max(1, len(fragments))
                i += consumed
                line_num += consumed - 1

    return results

