"""
Filter for PTOL form pages (PTOL-90A, PTOL-465, PTOL-2307).
Returns True if the page should be excluded (filtered out).

Excludes: Continuation of PTOL-2293, Attachment to PTOL-2293,
and lines where PTOL appears in mid-sentence (parenthetical reference, prose).
"""

import re

# Standalone form patterns (with OCR variants). Match PTOL-90A, PTOL-465, PTOL-2307.
# OCR noise: O0A, 90A, PTOL465, PTOL-~465, RevOpied, ReKLaqaied, etc.
_FORM_PATTERNS = [
    re.compile(
        r"^[\s_*~]*PTOL[-~]?0?90A?\b.*(?:Rev\.?|RevOpied|ReKLaqaied|OHPed|Refoaapied|04/07|04-07)",
        re.IGNORECASE,
    ),
    re.compile(
        r"^[\s_*~]*PTOL[-~]?465\b.*(?:Rev\.?|07-04|07/04)",
        re.IGNORECASE,
    ),
    re.compile(
        r"^[\s_*~]*PTOL[-~]?2307\b.*(?:Rev\.?|04-2012|04/2012)",
        re.IGNORECASE,
    ),
    # Shorter fallbacks for heavy OCR
    re.compile(r"^[\s_*~]*PTOL[-~]?0?90A\b", re.IGNORECASE),
    re.compile(r"^[\s_*~]*PTOL[-~]?465\b", re.IGNORECASE),
    re.compile(r"^[\s_*~]*PTOL[-~]?2307\b", re.IGNORECASE),
]

# Exclusions: do NOT filter when these appear (keep the page)
_EXCLUDE_PATTERNS = [
    re.compile(r"Continuation\s+of\s+PTOL-2293", re.IGNORECASE),
    re.compile(r"Attachment\s+to\s+PTOL-2293", re.IGNORECASE),
    re.compile(r"Form\s+PTOL-468\s+may\s+be\s+used", re.IGNORECASE),
    re.compile(r"form\s+PTOL-468\s*\(.*\)\s+has\s+not", re.IGNORECASE),
    re.compile(r"\(\s*PTOL-\d+\s*\)", re.IGNORECASE),  # (PTOL-466) parenthetical ref
    re.compile(r"Office\s+Action\s*\(\s*PTOL-\d+", re.IGNORECASE),
    re.compile(r"cover\s+sheet.*PTOL-\d+", re.IGNORECASE),
]

# Mid-sentence: line is long and contains PTOL as a reference (not standalone form)
_MAX_STANDALONE_LEN = 80


def _is_excluded_line(line: str) -> bool:
    """True if this line matches an exclusion (do not filter)."""
    return any(p.search(line) for p in _EXCLUDE_PATTERNS)


def _is_standalone_form_line(line: str) -> bool:
    """True if line looks like a standalone form identifier (filter the page)."""
    stripped = line.strip()
    if not stripped or len(stripped) > _MAX_STANDALONE_LEN:
        return False
    if _is_excluded_line(stripped):
        return False
    return any(p.search(stripped) for p in _FORM_PATTERNS)


def should_filter_page(page_text: str) -> bool:
    """Return True if this page is a PTOL form page and should be excluded."""
    if not page_text or not page_text.strip():
        return False
    for line in page_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if _is_standalone_form_line(line):
            return True
    return False
