"""
Detect and merge consecutive all-caps lines that form multi-line document titles.
"""

import re
from dataclasses import dataclass

from src.extraction.address_detector import is_address_line

# Lines ending with these (as whole words) suggest continuation to next line
_CONTINUATION_ENDINGS = frozenset(
    "OF THE AND FOR TO IN ON UNDER REQUEST PETITION PETITIONS REEXAMINATION LAW "
    "AMENDMENT ENTRY REJECTION FILING ORDER RECONSIDERATION AUTHORIZATION "
    "MATTER SUSPENSION TERMINATION RULES DIRECTOR BOARD PATENT OWNER "
    "VACATE DENY GRANT DISMISS GRANTING DENYING DISMISSING CONSIDER "
    "FILED SUFFICIENT REASONABLE".split()
)

# Lines starting with these suggest a new section, not a continuation
_SECTION_START = re.compile(
    r"^(?:[IVX]{1,6}\.|[IVX]{1,6}\)|\d+\.)\s+",
    re.I,
)

# Standalone section headings - don't merge with previous line
_STANDALONE_SECTIONS = frozenset(
    "CONCLUSION BACKGROUND DISCUSSION SUMMARY RELEVANT FACTS "
    "RELEVANT BACKGROUND PROCEDURAL HISTORY FORMAL MATTERS "
    "OPINION DECISION ORDER".split()
)

# Line A patterns: don't merge when line_a is one of these (header/address block start)
_NO_MERGE_LINE_A = re.compile(
    r"^(?:UNITED\s+STATES\s+PATENT\s+AND\s+TRADEMARK\s+OFFICE|"
    r"BEFORE\s+THE\s+PATENT\s+TRIAL\s+AND\s+APPEAL(S)?\s+BOARD)\b",
    re.I,
)

# Line B patterns: don't merge when line_b looks like address continuation
_ADDRESS_LINE_B = re.compile(
    r"^[A-Z\s]*[A-Z]{2}\s+\d{5}(?:-\d{4})?\b|"  # CITY ST 12345 or ST 12345
    r"^\d+[A-Z0-9!]*\s+(?:FLOOR|STREET|AVE|AVENUE|BLVD|ROAD)\b|"  # 8TH FLOOR, 20TM FLOOR, 207! FLOOR
    r"^P\.?\s*O\.?\s*(?:BOX|DRAWER)\s+\d+|"
    r"^(?:REEXAMINATION\s+CONTROL\s+NO\.?|PATENT\s+NO\.?|ART\s+UNIT)\s*:",
    re.I,
)

# Lines containing these should NEVER be merged into a title (party/firm/address blocks)
_NO_TITLE_MERGE = re.compile(
    r"\b(?:PATENT\s+OWNER(?!\s+(?:PETITION|AMENDMENT|'S))|THIRD\s+PARTY\s+REQUESTER|COUNSEL\s+FOR)(?:\s*:|\s+)|"
    r"\(FOR\s+(?:PATENT\s+OWNER|THIRD\s+PARTY\s+REQUESTER)\)|"
    r"\bCORRESPONDENCE\s+ADDRESS\s*:|"
    r"\b(?:BRITISH\s+COLUMBIA|ONTARIO|QUEBEC|CANADA)\b|"
    r"^CENTRAL\s+REEXAMINATION(?:\s+UNIT|\s+\d)?\b",
    re.I,
)

# First line must start with one of these to be a true document title
_TITLE_START = re.compile(
    r"^(?:(?::\s*)?(?:DECISION\s+ON|DECISION\s+(?:GRANTING|DENYING|DISMISSING)|DECISION\b)|"
    r"(?:\d+\.\s+)?THIS\s+(?:IS|1S|!S)\s+A\s+DECISION\s+ON\s+THE\s+PETITION\s+FILED|"
    r"(?:\d+\.\s+)?THIS\s+DECISION\s+IS\s+ISSUED\s+PURSUANT\s+TO|"
    r"PETITION\s+(?:UNDER|TO|FOR|BASED)|RECONSIDERATION\s+OF|"
    r"RENEWED\s+PETITION|DECLARATION\s+OF|OPPOSITION\s+TO|"
    r"REQUEST\s+FOR\s+RECONSIDERATION|REQUIREMENTS\s+FOR)",
    re.I,
)

MAX_MERGED_LINES = 4


def _is_no_title_merge(normalized: str) -> bool:
    """True if line is party/firm/address - must not be merged into Title."""
    return bool(_NO_TITLE_MERGE.search(normalized))


def _starts_as_title(normalized: str) -> bool:
    """True if first line looks like a real document title (DECISION ON, PETITION, etc.)."""
    return bool(_TITLE_START.match(normalized.strip()))


def _ends_with_continuation(normalized: str) -> bool:
    """True if line likely continues on next line."""
    s = normalized.strip().rstrip(".,;:'\"")
    if not s:
        return False
    # Ends with comma -> continuation
    if normalized.rstrip().endswith(","):
        return True
    # Last word (alphanumeric) in continuation set
    words = s.split()
    if not words:
        return False
    last = words[-1].upper().rstrip(".,;:'\"")
    return last in _CONTINUATION_ENDINGS


def _is_section_start(normalized: str) -> bool:
    """True if line starts a new numbered section."""
    return bool(_SECTION_START.match(normalized.strip()))


def _is_standalone_heading(normalized: str) -> bool:
    """True if line is a known standalone section (don't merge as continuation)."""
    first_word = normalized.strip().split()[0].upper() if normalized.strip() else ""
    return first_word in _STANDALONE_SECTIONS


def looks_like_continuation(
    line_a: str, line_b: str, *, same_file: bool, consecutive_lines: bool
) -> bool:
    """
    True if line_b appears to continue line_a (same multi-line title).
    Requires same_file and consecutive_lines.
    """
    if not same_file or not consecutive_lines:
        return False
    norm_a = line_a.strip()
    norm_b = line_b.strip()
    if not norm_a or not norm_b:
        return False
    # Don't merge if line_a is USPTO/PTAB header (starts new block)
    if _NO_MERGE_LINE_A.match(norm_a):
        return False
    # Don't merge if either line is party/firm/address block
    if _is_no_title_merge(norm_a) or _is_no_title_merge(norm_b):
        return False
    # Don't merge if either line is address-like
    if is_address_line(norm_a) or is_address_line(norm_b):
        return False
    # Don't merge if line_b looks like address or form field continuation
    if _ADDRESS_LINE_B.match(norm_b):
        return False
    # Don't merge if line_b starts a new section
    if _is_section_start(norm_b):
        return False
    # Don't merge if line_b is a standalone section (e.g. CONCLUSION after DECISION DISMISSING)
    if _is_standalone_heading(norm_b) and len(norm_b.split()) <= 3:
        return False
    # Don't merge when line_a ends with comma but line_b is address-like (e.g. "SUITE 700" + "MIAMI FL 33131")
    if norm_a.rstrip().endswith(",") and re.match(r"^[A-Z\s]+[A-Z]{2}\s+\d{5}", norm_b):
        return False
    # Line A ends with continuation signal
    if _ends_with_continuation(norm_a):
        return True
    # Line A ends with digit and line B starts with CFR/C.F.R. (e.g. "UNDER 37" + "CFR. §")
    if norm_a[-1:].isdigit() and re.match(r"^(?:C\.?F\.?R\.?|CFR)\b", norm_b, re.I):
        return True
    # Truncated "Decision on Petition" title: line_b continues with UNDER/37/CFR
    if re.match(r"^DECISION\s+ON\s+PETITION(S)?\s*$", norm_a, re.I):
        if re.match(r"^(?:UNDER|37|35|C\.?F\.?R\.?|CFR)\b", norm_b, re.I):
            return True
    # Line A ends with "UNDER" (no citation yet), line B starts with 37/35/CFR
    if re.match(r"^.*\bUNDER\s*$", norm_a, re.I) and re.match(r"^(?:37|35|C\.?F\.?R\.?|CFR)\b", norm_b, re.I):
        return True
    # Line A is short (< 45 chars) and doesn't end with period - fragment
    if len(norm_a) < 45 and not norm_a.rstrip().endswith("."):
        return True
    # ": DECISION" format (normalized strips ":" so we get "DECISION" + "DISMISSING PETITION")
    if norm_a.strip() == "DECISION" and re.match(
        r"^(?:DISMISSING|GRANTING|DENYING|TO\s+WAIVE)\b", norm_b, re.I
    ):
        return True
    if re.match(r"^(?:DISMISSING|GRANTING)\s+PETITION", norm_a, re.I) and re.match(
        r"^(?:TO\s+WAIVE|PETITION)\b", norm_b, re.I
    ):
        return True
    # "1. THIS IS A DECISION ON THE PETITION FILED ..." + "2. THIS DECISION IS ISSUED PURSUANT TO:"
    # (normalize may strip leading "1. " / "2. ")
    if re.match(r"^THIS\s+(?:IS|1S|!S)\s+A\s+DECISION\s+ON\s+THE\s+PETITION\s+FILED", norm_a, re.I):
        if re.match(r"^THIS\s+DECISION\s+IS\s+ISSUED\s+PURSUANT\s+TO", norm_b, re.I):
            return True
    if re.match(r"^(?:\d+\.\s+)?THIS\s+DECISION\s+IS\s+ISSUED\s+PURSUANT\s+TO", norm_a, re.I):
        if re.match(r"^[A-Z]\.\s+", norm_b):  # "A. XX 37 CFR..." continuation
            return True
    return False


@dataclass
class MergedTitle:
    """Result of merging consecutive lines into a title."""

    raw_line: str
    normalized_line: str
    source_file: str
    line_number_start: int
    line_number_end: int
    merged_count: int
    classification: str
    keep_score: int
    ignore_score: int
    matched_keep_rules: str
    matched_ignore_rules: str
    category: str = "Title"
    surrounding_context: str = ""


def merge_consecutive_titles(rows: list) -> list:
    """
    Merge consecutive rows that form multi-line titles.
    Returns a new list: merged rows become MergedTitle with category "Title",
    unmerged rows stay as original HeadingRow.
    """
    if not rows:
        return []

    # Group by source_file, sort by line_number
    by_file: dict[str, list] = {}
    for r in rows:
        by_file.setdefault(r.source_file, []).append(r)

    result: list = []
    for source_file, file_rows in by_file.items():
        file_rows.sort(key=lambda r: r.line_number)
        i = 0
        while i < len(file_rows):
            r = file_rows[i]
            # Never merge IGNORE rows into a title
            if r.classification == "IGNORE":
                result.append(r)
                i += 1
                continue
            merged_raw = [r.raw_line]
            merged_norm = [r.normalized_line]
            line_end = r.line_number
            j = i + 1

            while j < len(file_rows):
                next_r = file_rows[j]
                if next_r.line_number != line_end + 1:
                    break
                # Never merge IGNORE rows into a title
                if next_r.classification == "IGNORE":
                    break
                # Cap runaway merges
                if j - i >= MAX_MERGED_LINES:
                    break
                if not looks_like_continuation(
                    merged_norm[-1],
                    next_r.normalized_line,
                    same_file=True,
                    consecutive_lines=True,
                ):
                    break
                merged_raw.append(next_r.raw_line)
                merged_norm.append(next_r.normalized_line)
                line_end = next_r.line_number
                j += 1

            if j > i + 1:
                # Merged 2+ lines - join and re-normalize (citation cleaner, etc.)
                combined_raw = " ".join(merged_raw)
                combined_norm = " ".join(merged_norm)
                # Only assign Title when first line looks like a real document title
                category = "Title" if _starts_as_title(merged_norm[0]) else (r.category or "")
                result.append(
                    MergedTitle(
                        raw_line=combined_raw,
                        normalized_line=combined_norm,
                        source_file=source_file,
                        line_number_start=r.line_number,
                        line_number_end=line_end,
                        merged_count=j - i,
                        classification=r.classification,
                        keep_score=r.keep_score,
                        ignore_score=r.ignore_score,
                        matched_keep_rules=r.matched_keep_rules,
                        matched_ignore_rules=r.matched_ignore_rules,
                        category=category,
                        surrounding_context=getattr(r, "surrounding_context", "") or "",
                    )
                )
                i = j
            else:
                result.append(r)
                i += 1

    # Re-sort by (source_file, line_number) for output order
    def sort_key(x) -> tuple[str, int]:
        if isinstance(x, MergedTitle):
            return (x.source_file, x.line_number_start)
        return (x.source_file, x.line_number)

    result.sort(key=sort_key)
    return result
