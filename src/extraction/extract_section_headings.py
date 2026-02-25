#!/usr/bin/env python3
"""
Extract all-caps lines (section headings) from text files in data/text_files/.
Normalizes OCR junk, scores lines (keep/ignore signals), classifies.
Outputs .txt (KEEP only) and .xlsx (all rows + deduplicated summary).
Config: config.json (recursive, subdir)
"""

import sys
from pathlib import Path

# Add project root to path when run directly (python3 src/extraction/extract_section_headings.py)
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import json
import re

from openpyxl import Workbook
from dataclasses import dataclass
from datetime import date

from src.extraction.address_detector import is_address_line
from src.extraction.categorization import get_category, load_category_mapping
from src.extraction.extract_titles import extract_titles as extract_mixed_case_titles
from src.extraction.normalization import normalize_line
from src.extraction.title_merge import MergedTitle, merge_consecutive_titles

# Paths
INPUT_DIR = ROOT / "data" / "text_files"
OUTPUT_DIR = ROOT / "output"
CONFIG_PATH = ROOT / "config.json"

# Thresholds (override from config)
DEFAULT_KEEP_MIN = 6
DEFAULT_IGNORE_MIN = 6

# Scoring rules: (rule_id, pattern, points)
KEEP_RULES = [
    ("K1", r"\b(DECISION|ORDER|OPINION|BACKGROUND|DISCUSSION|ANALYSIS|SUMMARY|FINDINGS|CONCLUSION|PROCEDURAL HISTORY|RELEVANT FACTS|RELEVANT LAW|RELEVANT AUTHORITIES|RELEVANT AUTHORITY|APPLICABLE RULES|APPLICABLE RULE|APPLICABLE LAWS|RELIEF REQUESTED|FORMAL MATTERS)\b", 4),
    ("K1b", r"\b(RELEVANT REGULATIONS|RELEVANT PROSECUTION HISTORY|STATUS OF CLAIMS|REQUIREMENTS FOR A SHOWING OF SUFFICIENT)\b", 4),
    ("K1c", r"\b(STATUTES|REGULATIONS)\b.*\b(STATUTES|REGULATIONS|PROCEDURES)\b|\b(APPLICABLE|RELEVANT|PERTINENT)\s+(LAW|RULES|RULE|REGULATIONS|STATUTES|PROCEDURES)\b", 4),
    ("K2", r"\b(PETITION|OPPOSITION|REQUESTER|PATENT OWNER|DISMISSING|DENYING|GRANTING|RECONSIDERATION|RENEWED|SUPPLEMENT)\b", 4),
    ("K2b", r"^(DECISION|PETITION|OPPOSITION|ORDER|CORRECTED DECISION)", 4),
    ("K3", r"\b(35|37)\s*U\.?\s*S\.?\s*C\.?\b", 5),
    ("K3b", r"\bC\.?\s*F\.?\s*R\.?\b|\bCFR\b", 5),
    ("K3c", r"\bMPEP\b", 5),
    ("K3d", r"§.*\b(CFR|U\.?S\.?C\.?|MPEP)\b|\b(CFR|U\.?S\.?C\.?|MPEP)\b.*§", 5),
    ("K4", r"^(?:[IVX]{1,6}\.|[IVX]{1,6}\))\s+", 3),
    ("K4b", r"^\d+\.\s+[A-Z]", 3),
    ("K5", r"^1\.\s+THIS\s+(?:IS|1S|!S)\s+A\s+DECISION\s+ON\s+THE\s+PETITION\s+FILED\b", 5),
]

IGNORE_RULES = [
    ("N1", r"\b(MAIL\s*DATE|DELIVERY\s*MODE|PAPER\s*NUMBER|ART\s*UNIT|APPLICATION\s*NO\.?|FILING\s*DATE|FIRST\s+NAMED\s+INVENTOR|ATTORNEY\s+DOCKET|CONFIRMATION\s+NO\.?)\b", 6),
    ("N1b", r"EX\s+PARTE\s+REEXAMINATION\s+COMMUNICATION\s+TRANSMITTAL\s+FORM", 6),
    ("N1c", r"DO\s+NOT\s+USE\s+IN\s+PALM\s+PRINTER", 6),
    ("N2", r"\b(SUITE|STE\.?|FLOOR|P\.?\s*O\.?\s*BOX|BOX\s+\d+|AVENUE|AVE\.?|STREET|ST\.?|ROAD|RD\.?|BOULEVARD|BLVD\.?|DRIVE|DR\.?|PLAZA|TOWER|BUILDING|BLDG\.?|TERRACE|TERR\.?|EXPRESSWAY|CENTER|CTR\.?)\b", 5),
    ("N2b", r"\b[A-Z]{2}\s+\d{5}(?:-\d{4})?\b", 5),
    ("N2c", r"\bP\.?\s*O\.?\s*DRAWER\s+\d+\b", 5),
    ("N2d", r"\b\d+\s*FLOOR\b", 5),
    ("N2e", r"\b\d+[A-Z0-9!]*\s*FLOOR\b", 5),
    ("N2f", r"\bAPT\.?\b", 5),
    ("N2g", r"\bROUTE\s+\d+\b", 5),
    ("N3", r"^[A-Z][A-Z]+,\s+[A-Z]", 2),
    ("N4", r"UNITED\s+STATES\s+PATENT\s+AND\s+TRADEMARK\s+OFFICE", 6),
    ("N4b", r"BEFORE\s+THE\s+PATENT\s+TRIAL\s+AND\s+APPEAL(S)?\s+BOARD", 6),
    ("N4c", r"OFFICE\s+OF\s+PETITIONS", 6),
    ("N4d", r"(?:REEXAMINATION\s+CONTROL\s+NO\.?|PATENT\s+NO\.?|ART\s+UNIT)\s*:\s*\d+", 6),
    ("N5", r"(?:LLP|P\.?C\.?|PLLC|LLC)\b", 6),
    ("N6", r"^(ATTN|CC)\s*:\s*", 6),
    ("N7", r"\b(LAW\s+GROUP|DOCKET\s+CLERK)\b", 5),
    # PATENT OWNER / THIRD PARTY REQUESTER / COUNSEL FOR - but not "PATENT OWNER PETITION" or "PATENT OWNER AMENDMENT"
    ("N8", r"\b(?:PATENT\s+OWNER(?!\s+(?:PETITION|AMENDMENT|'S))|THIRD\s+PARTY\s+REQUESTER|COUNSEL\s+FOR)(?:\s*:|\s+)", 10),
    ("N8b", r"\(FOR\s+(?:PATENT\s+OWNER|THIRD\s+PARTY\s+REQUESTER)\)", 10),
    ("N9", r"\bCORRESPONDENCE\s+ADDRESS\s*:", 10),
    ("N10", r"\b(?:BRITISH\s+COLUMBIA|ONTARIO|QUEBEC)\b", 6),
]

MUST_KEEP_PATTERNS = [
    r"\bMPEP\b.*§", r"\b35\s*U\.?\s*S\.?\s*C\b", r"\b37\s*C\.?\s*F\.?\s*R\b", r"\bCFR\b",
    r"^(DECISION|ORDER|OPINION)\b", r"\b(DECISION\s+(GRANTING|DENYING|DISMISSING))\b",
    r"^([IVX]{1,6}|[0-9]+)\.\s+", r"\b(RELEVANT\s+(FACTS|AUTHORITIES|AUTHORITY|LAW|BACKGROUND))\b",
    r"\b(RELIEF\s+REQUESTED|FORMAL\s+MATTERS)\b", r"THIS\s+IS\s+A\s+DECISION\s+ON\s+THE\s+PETITION\s+FILED",
    r"\b(STATUS OF CLAIMS|REQUIREMENTS FOR A SHOWING OF SUFFICIENT)\b",
    r"\b(APPLICABLE|RELEVANT|PERTINENT)\s+(LAW|RULES|RULE|REGULATIONS|STATUTES|PROCEDURES)\b",
]

# Compile patterns
_KEEP_RE = [(rid, re.compile(p, re.I)) for rid, p, pts in KEEP_RULES]
_IGNORE_RE = [(rid, re.compile(p, re.I)) for rid, p, pts in IGNORE_RULES]
_KEEP_PTS = {rid: pts for rid, p, pts in KEEP_RULES}
_IGNORE_PTS = {rid: pts for rid, p, pts in IGNORE_RULES}
_MUST_KEEP_RE = [re.compile(p, re.I) for p in MUST_KEEP_PATTERNS]

_PAGE_MARKER = re.compile(r"^--- PAGE \d+ ---\s*$")
_PARTY_LINE = re.compile(
    r"\b(?:PATENT\s+OWNER(?!\s+(?:PETITION|AMENDMENT|'S))|THIRD\s+PARTY\s+REQUESTER|COUNSEL\s+FOR)(?:\s*:|\s+)",
    re.I,
)


def _is_party_line(normalized: str) -> bool:
    """True if line is party identity (PATENT OWNER, THIRD PARTY REQUESTER, COUNSEL FOR)."""
    return bool(_PARTY_LINE.search(normalized))


def _is_firm_for_party(normalized: str) -> bool:
    """True if line is firm name with (FOR PATENT OWNER) or (FOR THIRD PARTY REQUESTER)."""
    return bool(re.search(r"\(FOR\s+(?:PATENT\s+OWNER|THIRD\s+PARTY\s+REQUESTER)\)", normalized, re.I))


# Header blocks (CENTRAL REEXAMINATION UNIT etc.) - must NOT become Title
_HEADER_BLOCK = re.compile(r"^CENTRAL\s+REEXAMINATION(?:\s+UNIT|\s+\d)?\b", re.I)

# Truncated title: "DECISION ON PETITION" or "DECISION ON PETITION UNDER" without citation
_TRUNCATED_TITLE = re.compile(
    r"^DECISION\s+ON\s+PETITION(S)?\s*(?:UNDER\s*)?$",
    re.I,
)

# Next line starting with these = continuation of truncated title (include even if not all-caps)
_TITLE_CONTINUATION_START = re.compile(
    r"^(?:UNDER|37|35|C\.?F\.?R\.?|CFR)\b",
    re.I,
)

# Citation-only lines (no substantive heading) - must NOT become Title
_CITATION_ONLY = re.compile(
    r"^(?:(?:\d+\s+)?(?:37|35)\s+C\.?F\.?R\.?\s*§\s*[\d.]+|"
    r"(?:\d+\s+)?(?:35|37)\s+U\.?S\.?C\.?\s*§\s*[\d.]+|"
    r"C\.?F\.?R\.?\s*§\s*[\d.]+|"
    r"MPEP\s*§\s*[\d.]+)\s*$",
    re.I,
)

# True document titles (DECISION ON, PETITION UNDER, etc.) - override category to Title
_TITLE_CANDIDATE = re.compile(
    r"^(?:DECISION\s+(?:ON|GRANTING|DENYING|DISMISSING|REJECTING)|"
    r"CORRECTED\s+DECISION|EXPEDITE\s+DECISION|"
    r"(?:OWNER'S|REQUESTER'S)\s+(?:PETITION|OPPOSITION)|"
    r"PETITION\s+(?:UNDER|TO|FOR|BASED)|RECONSIDERATION\s+OF|"
    r"RECONSIDER\s+ORDER|PURSUANT\s+TO|UNDER\s+37|"
    r"USPTO\s+DIRECTOR\s+UNDER|"
    r"(?:37\s+)?C\.?\s*F\.?\s*R\.?\s*§\s*\d|"  # C.F.R. § or 37 C.F.R. § at start
    r"(?:APPLE'S|CISCO\s)|"
    r"(?:\d+\.\s+)?THIS\s+(?:IS|1S|!S)\s+A\s+DECISION\s+ON\s+THE\s+PETITION\s+FILED|"
    r"(?:\d+\.\s+)?THIS\s+DECISION\s+IS\s+ISSUED\s+PURSUANT\s+TO|"
    r"^:\s*DECISION\b|"  # ": DECISION" (raw); after normalize -> DECISION
    r"^DECISION\b|"  # "DECISION" alone (from ": DECISION" after normalize)
    r"^(?:DISMISSING|GRANTING)\s+PETITION\b|"  # ": DISMISSING PETITION" etc
    r"^GRANTING\b|^PETITION\b)",  # ": GRANTING", ": PETITION" fragments
    re.I,
)

# Standalone DECISION followed by body text should be Decision (not Title)
_DECISION_BODY_START = re.compile(
    r"^(?:"
    r"In\s+view\s+of\s+the\s+foregoing|"
    r"In\s+view\s+of\s+the\s+forgoing|"
    r"For\s+the\s+reasons\s+set\s+forth\s+above|"
    r"I\.\s+(?:Standard\s+of\s+Review|Requester'?s|Petition\s+to\s+vacate)|"
    r"Petitioner\s+requests\s+that|"
    r"Relevant\s+Statutes,\s+Regulations|"
    r"Issues\s+Presented|"
    r"The\s+requester\s+petitions|"
    r"(?:37\s+C\.?\s*F\.?\s*R\.?|37\s+CFR)\b|"
    r"In\s+the\s+above\s+identified\s+petition|"
    r"Patent\s+owner\s+petitions\s+for\s+reopening"
    r")",
    re.I,
)


def load_config() -> dict:
    """Load config from config.json with defaults."""
    defaults = {
        "recursive": True,
        "subdir": "",
        "keep_min": DEFAULT_KEEP_MIN,
        "ignore_min": DEFAULT_IGNORE_MIN,
        "filter_ptol_forms": True,
        "filter_transmittal_form": True,
        "case_sensitive": False,
        "merge_multi_line_titles": True,
    }
    if not CONFIG_PATH.exists():
        return defaults
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return {**defaults, **data}
    except Exception as e:
        print(f"Warning: Could not load config ({e}), using defaults")
        return defaults


def score_line(normalized: str) -> tuple[int, int, list[str], list[str]]:
    """Return (keep_score, ignore_score, matched_keep, matched_ignore)."""
    keep_score = 0
    ignore_score = 0
    matched_keep = []
    matched_ignore = []

    if normalized.count("|") >= 2:
        ignore_score += 6
        matched_ignore.append("N_table")

    for rid, pat in _KEEP_RE:
        if pat.search(normalized):
            keep_score += _KEEP_PTS[rid]
            matched_keep.append(rid)

    has_legal_citation = bool(
        re.search(
            r"(?:37|35)\s*(?:C\.?\s*F\.?\s*R\.?|U\.?\s*S\.?\s*C\.?)|§|MPEP|\b\d+\.\d{3}\b|"
            r"(?:181|1\.181).*VACATE.*(?:REEXAMINATION|FILING)",
            normalized,
            re.I,
        )
    )

    for rid, pat in _IGNORE_RE:
        if pat.search(normalized):
            if rid == "N3" and ("K3" in matched_keep or "K3b" in matched_keep or "K3c" in matched_keep):
                continue
            if rid == "N1" and has_legal_citation:
                continue
            ignore_score += _IGNORE_PTS[rid]
            matched_ignore.append(rid)

    if any(p.search(normalized) for p in _MUST_KEEP_RE):
        keep_score += 3
        matched_keep.append("K_must")

    if 4 <= len(normalized) <= 120:
        keep_score += 1
    letters = [c for c in normalized if c.isalpha()]
    if letters and sum(1 for c in letters if c.isupper()) / len(letters) >= 0.8:
        keep_score += 1
    if normalized.count(",") <= 2:
        keep_score += 1

    return keep_score, ignore_score, matched_keep, matched_ignore


def classify(keep_score: int, ignore_score: int, config: dict | None = None) -> str:
    """Return KEEP, IGNORE, or REVIEW."""
    keep_min = (config or {}).get("keep_min", DEFAULT_KEEP_MIN)
    ignore_min = (config or {}).get("ignore_min", DEFAULT_IGNORE_MIN)
    if keep_score >= keep_min and ignore_score <= 5:
        return "KEEP"
    if ignore_score >= ignore_min and ignore_score > keep_score:
        return "IGNORE"
    if ignore_score >= ignore_min and keep_score <= 5:
        return "IGNORE"
    return "REVIEW"


def is_all_caps_line(line: str, case_sensitive: bool = True) -> bool:
    """True if line has at least one letter and (if case_sensitive) all letters uppercase."""
    stripped = line.strip()
    if not stripped:
        return False
    letters = [c for c in stripped if c.isalpha()]
    if not letters:
        return False
    if not case_sensitive:
        return True
    return all(c.isupper() for c in letters)


@dataclass
class HeadingRow:
    raw_line: str
    normalized_line: str
    source_file: str
    line_number: int
    classification: str
    keep_score: int
    ignore_score: int
    matched_keep_rules: str
    matched_ignore_rules: str
    category: str
    surrounding_context: str = ""  # Prev/current/next lines for analysis


def _get_filtered_pages(content: str, config: dict) -> list[str]:
    """Split content by page (\\f) and return only non-filtered pages."""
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


def extract_headings() -> list[HeadingRow]:
    """Extract, normalize, score, and classify all-caps lines."""
    config = load_config()
    recursive = config.get("recursive", True)
    subdir = config.get("subdir", "").strip()
    case_sensitive = config.get("case_sensitive", False)
    category_mapping = load_category_mapping()

    search_dir = INPUT_DIR / subdir if subdir else INPUT_DIR
    results: list[HeadingRow] = []
    if not search_dir.exists():
        print(f"Input directory not found: {search_dir}")
        return results

    if recursive:
        txt_files = sorted(search_dir.rglob("*.txt"))
    else:
        txt_files = sorted(search_dir.glob("*.txt"))
    if not txt_files:
        print(f"No .txt files found in {search_dir}")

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
        for page in pages:
            lines = page.splitlines()
            i = 0
            while i < len(lines):
                raw_line = lines[i]
                line_num += 1
                stripped = raw_line.strip()
                if not stripped or _PAGE_MARKER.match(stripped) or not is_all_caps_line(raw_line, case_sensitive):
                    i += 1
                    continue

                norm = normalize_line(stripped)
                if not norm:
                    i += 1
                    continue

                merged_raw = stripped
                merged_norm = norm
                lines_consumed = 1

                # Look-ahead: truncated "Decision on Petition" + next line is continuation (include even if not all-caps)
                if _TRUNCATED_TITLE.match(norm) and i + 1 < len(lines):
                    next_stripped = lines[i + 1].strip()
                    if next_stripped and not _PAGE_MARKER.match(next_stripped):
                        if _TITLE_CONTINUATION_START.match(next_stripped):
                            combined = stripped + " " + next_stripped
                            combined_norm = normalize_line(combined)
                            if combined_norm:
                                merged_raw = combined
                                merged_norm = combined_norm
                                lines_consumed = 2
                                i += 1
                                line_num += 1

                # Build surrounding context: prev line, current, next 2 lines
                context_parts = []
                if i > 0 and lines[i - 1].strip():
                    context_parts.append(f"[L-1] {lines[i - 1].strip()}")
                context_parts.append(f"[L0]  {merged_raw}")
                for j in range(1, 3):
                    if i + lines_consumed + j - 1 < len(lines):
                        nl = lines[i + lines_consumed + j - 1].strip()
                        if nl:
                            context_parts.append(f"[L+{j}] {nl}")
                surrounding = "\n".join(context_parts)

                keep_score, ignore_score, mk, mi = score_line(merged_norm)
                cl = classify(keep_score, ignore_score, config)
                category = get_category(merged_norm, category_mapping)

                if is_address_line(merged_norm):
                    cl = "IGNORE"
                    category = "Address"
                elif _is_firm_for_party(merged_norm) and cl == "IGNORE":
                    category = "FirmName"
                elif _is_party_line(merged_norm) and cl == "IGNORE":
                    category = "FirmName" if re.search(r"\b(?:LLP|LLC|P\.?C\.?|PLLC|PLC|QUINN\s+EMANUEL)\b", merged_norm, re.I) else "PartyInfo"
                elif merged_norm.strip() == "DECISION":
                    # Standalone "DECISION" before "In view of the foregoing" -> Decision; else Title (e.g. ": DECISION" continuation)
                    next_idx = i + 1
                    next_line = lines[next_idx].strip() if next_idx < len(lines) else ""
                    if _DECISION_BODY_START.match(next_line or ""):
                        category = "Decision"
                    else:
                        category = "Title"
                elif cl == "KEEP" and not _CITATION_ONLY.search(merged_norm) and not _HEADER_BLOCK.match(merged_norm) and _TITLE_CANDIDATE.match(merged_norm):
                    category = "Title"

                results.append(HeadingRow(
                    raw_line=merged_raw,
                    normalized_line=merged_norm,
                    source_file=source_file,
                    line_number=line_num - (lines_consumed - 1) if lines_consumed > 1 else line_num,
                    classification=cl,
                    keep_score=keep_score,
                    ignore_score=ignore_score,
                    matched_keep_rules=",".join(mk) if mk else "",
                    matched_ignore_rules=",".join(mi) if mi else "",
                    category=category,
                    surrounding_context=surrounding,
                ))
                i += 1

    # Second pass: mixed-case title extraction (separate from all-caps section heading logic)
    title_rows = extract_mixed_case_titles()
    title_as_heading = [
        HeadingRow(
            raw_line=t.raw_line,
            normalized_line=t.normalized_line,
            source_file=t.source_file,
            line_number=t.line_number,
            classification=t.classification,
            keep_score=0,
            ignore_score=0,
            matched_keep_rules="TITLE_FRAGMENT",
            matched_ignore_rules="",
            category=t.category,
            surrounding_context=t.surrounding_context,
        )
        for t in title_rows
    ]

    # Merge passes and prefer explicit title extraction when both hit the same line
    merged_by_key: dict[tuple[str, int], HeadingRow] = {}
    for r in results:
        merged_by_key[(r.source_file, r.line_number)] = r
    for t in title_as_heading:
        merged_by_key[(t.source_file, t.line_number)] = t

    merged_results = list(merged_by_key.values())
    merged_results.sort(key=lambda r: (r.source_file, r.line_number))
    return merged_results


def _row_to_list(r) -> list:
    """Convert a HeadingRow or MergedTitle to list of values."""
    if isinstance(r, MergedTitle):
        return [
            r.raw_line, r.normalized_line, r.source_file,
            f"{r.line_number_start}-{r.line_number_end}",
            r.classification, r.keep_score, r.ignore_score,
            r.matched_keep_rules, r.matched_ignore_rules, r.category,
            "True",
            getattr(r, "surrounding_context", "") or "",
        ]
    return [
        r.raw_line, r.normalized_line, r.source_file, r.line_number,
        r.classification, r.keep_score, r.ignore_score,
        r.matched_keep_rules, r.matched_ignore_rules, r.category,
        "False",
        getattr(r, "surrounding_context", "") or "",
    ]


def main() -> None:
    config = load_config()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    txt_path = OUTPUT_DIR / f"headings_{today}.txt"
    xlsx_path = OUTPUT_DIR / f"headings_{today}.xlsx"

    rows = extract_headings()
    if config.get("merge_multi_line_titles", True):
        rows = merge_consecutive_titles(rows)
    keep_rows = [r for r in rows if r.classification == "KEEP"]

    with open(txt_path, "w", encoding="utf-8-sig") as f:
        for r in keep_rows:
            f.write(r.normalized_line + "\n")

    headers = [
        "raw_line", "normalized_line", "source_file", "line_number",
        "classification", "keep_score", "ignore_score",
        "matched_keep_rules", "matched_ignore_rules", "category",
        "merged", "surrounding_context",
    ]

    wb = Workbook()

    # Sheet 1: All rows
    ws1 = wb.active
    ws1.title = "All"
    ws1.append(headers)
    for r in rows:
        ws1.append(_row_to_list(r))

    # Sheet 2: Deduplicated by raw_line, with count column
    ws2 = wb.create_sheet("Deduplicated")
    ws2.append(["raw_line", "count"] + headers[1:])  # Insert count as column B
    raw_to_count: dict[str, int] = {}
    raw_to_first_row: dict[str, list] = {}
    for r in rows:
        raw = r.raw_line
        raw_to_count[raw] = raw_to_count.get(raw, 0) + 1
        if raw not in raw_to_first_row:
            raw_to_first_row[raw] = _row_to_list(r)
    for raw, count in sorted(raw_to_count.items(), key=lambda x: -x[1]):  # Sort by count desc
        row_data = raw_to_first_row[raw]
        ws2.append([raw, count] + row_data[1:])

    wb.save(xlsx_path)

    print(f"Extracted {len(rows)} all-caps lines")
    print(f"  KEEP: {len(keep_rows)}, IGNORE: {sum(1 for r in rows if r.classification == 'IGNORE')}, REVIEW: {sum(1 for r in rows if r.classification == 'REVIEW')}")
    print(f"  Text (KEEP only): {txt_path}")
    print(f"  Excel (all + dedup): {xlsx_path}")


if __name__ == "__main__":
    main()
