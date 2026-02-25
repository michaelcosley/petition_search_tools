"""
Tests for Title vs Party/Address refactor spec.
Party lines -> IGNORE + PartyInfo/FirmName, never Title.
True titles -> KEEP + Title.
Merge guard: no merging of party blocks.
"""

from dataclasses import dataclass

import pytest

from src.extraction.address_detector import is_address_line
from src.extraction.extract_section_headings import (
    classify,
    load_config,
    score_line,
    _is_party_line,
    _is_firm_for_party,
)
from src.extraction.normalization import normalize_line
from src.extraction.title_merge import MergedTitle, merge_consecutive_titles


def _classify_and_categorize(raw: str) -> tuple[str, str]:
    """Run full pipeline: normalize, score, classify, category."""
    norm = normalize_line(raw)
    keep_score, ignore_score, _, _ = score_line(norm)
    cl = classify(keep_score, ignore_score, load_config())
    from src.extraction.extract_section_headings import (
        _CITATION_ONLY,
        _HEADER_BLOCK,
        _TITLE_CANDIDATE,
    )
    import re

    if is_address_line(norm):
        return ("IGNORE", "Address")
    if _is_firm_for_party(norm) and cl == "IGNORE":
        return (cl, "FirmName")
    if _is_party_line(norm) and cl == "IGNORE":
        cat = "FirmName" if re.search(r"\b(?:LLP|LLC|P\.?C\.?|PLLC|PLC|QUINN\s+EMANUEL)\b", norm, re.I) else "PartyInfo"
        return (cl, cat)
    # Standalone "DECISION" (no context) -> Decision; ": DECISION" continuation format -> Title (handled below)
    if norm.strip() == "DECISION" and not raw.strip().startswith(":"):
        return (cl, "Decision")
    if cl == "KEEP" and not _CITATION_ONLY.search(norm) and not _HEADER_BLOCK.match(norm) and _TITLE_CANDIDATE.match(norm):
        return (cl, "Title")
    from src.extraction.categorization import get_category

    return (cl, get_category(norm))


# ---- 1) PARTY / FIRM / IDENTITY LINES -> IGNORE (NEVER TITLE) ----

PARTY_IGNORE_CASES = [
    ("COUNSEL FOR THIRD PARTY REQUESTER BOOTH UDALL FULLER PLC", "IGNORE", "FirmName"),  # PLC = firm
    ("PATENT OWNER STEVEN J SHATTIL", "IGNORE", "PartyInfo"),
    ("THIRD PARTY REQUESTER MARK C. NELSON, ESQ", "IGNORE", "PartyInfo"),
    ("THIRD PARTY REQUESTER QUINN EMANUEL", "IGNORE", "FirmName"),
    ("THIRD PARTY REQUESTER CHAD PETERSON", "IGNORE", "PartyInfo"),
    ("THIRD PARTY REQUESTER WILEY HORTON", "IGNORE", "PartyInfo"),
    ("PATENT OWNER HAN DINGNAN 100007 POST BOX, 02 BRANCH POST BOX 100007 YOU XIANG, 02 FEN XIANG", "IGNORE", "PartyInfo"),
    ("NIKOLAI & MERRSEREAU, P.A. (FOR PATENT OWNER)", "IGNORE", "FirmName"),
    ("LANDO & ANASTASI (FOR THIRD PARTY REQUESTER)", "IGNORE", "FirmName"),
]


@pytest.mark.parametrize("raw_input,expected_cl,expected_cat", PARTY_IGNORE_CASES)
def test_party_firm_ignore(raw_input: str, expected_cl: str, expected_cat: str) -> None:
    """Party/firm lines must be IGNORE with PartyInfo or FirmName, never Title."""
    cl, cat = _classify_and_categorize(raw_input)
    assert cl == expected_cl, f"classification: got {cl}, expected {expected_cl}"
    assert cat == expected_cat, f"category: got {cat}, expected {expected_cat}"


# ---- 2) TITLE MERGE GUARD ----

@dataclass
class _Row:
    raw_line: str
    normalized_line: str
    source_file: str
    line_number: int
    classification: str = "KEEP"
    keep_score: int = 10
    ignore_score: int = 0
    matched_keep_rules: str = "K1"
    matched_ignore_rules: str = ""
    category: str = ""


def _row(raw: str, norm: str, source: str, line: int, **kw) -> _Row:
    defaults = dict(
        raw_line=raw,
        normalized_line=norm,
        source_file=source,
        line_number=line,
        classification="KEEP",
        keep_score=10,
        ignore_score=0,
        matched_keep_rules="K1",
        matched_ignore_rules="",
        category="",
    )
    defaults.update(kw)
    return _Row(**defaults)


MERGE_GUARD_CASES = [
    ("PATENT OWNER STEVEN J SHATTIL", "THIRD PARTY REQUESTER MARK C. NELSON, ESQ"),
    ("COUNSEL FOR THIRD PARTY REQUESTER BOOTH UDALL FULLER PLC", "1000 WEST MCNAB ROAD SUITE 308"),
    ("THIRD PARTY REQUESTER QUINN EMANUEL", "2121 NORTH PEARL STREET SUITE 700"),
    ("NIKOLAI & MERRSEREAU, P.A. (FOR PATENT OWNER)", "DECISION ON PETITION"),
    ("LANDO & ANASTASI (FOR THIRD PARTY REQUESTER)", "1000 WEST MCNAB ROAD SUITE 308"),
]


@pytest.mark.parametrize("line_a,line_b", MERGE_GUARD_CASES)
def test_no_title_merge_party_blocks(line_a: str, line_b: str) -> None:
    """Party blocks must NOT merge into Title."""
    norm_a = normalize_line(line_a)
    norm_b = normalize_line(line_b)
    rows = [
        _row(line_a, norm_a, "file.txt", 1, classification="IGNORE", category="PartyInfo"),
        _row(line_b, norm_b, "file.txt", 2, classification="IGNORE", category="Address"),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2
    assert not isinstance(result[0], MergedTitle)
    assert not isinstance(result[1], MergedTitle)


# ---- 3) TRUE TITLES -> KEEP + Title ----

TITLE_KEEP_CASES = [
    ("DECISION DENYING PETITION", "KEEP", "Title"),
    ("DECISION DISMISSING PETITION", "KEEP", "Title"),
    ("DECISION GRANTING PETITION", "KEEP", "Title"),
    ("DECISION ON PETITION", "KEEP", "Title"),
    ("CORRECTED DECISION ON PETITION FOR EXTENSION OF TIME IN REEXAMINATION", "KEEP", "Title"),
    ("DECISION REJECTING REEXAMINATION REQUEST AND DISMISSING PETITION", "KEEP", "Title"),
    ("EXPEDITE DECISION ON PETITION FOR SUSPENSION OF THE RULES AND FOR SUMMARY TERMINATION OF REEXAMINATION, AS A MATTER OF LAW", "KEEP", "Title"),
    ("OWNER'S PETITION TO VACATE EX PARTE REEXAMINATION ORDER OR, IN THE ALTERNATIVE, TO STAY REEXMINATION PROCEDING PURSUANT TO 37", "KEEP", "Title"),
    ("RECONSIDER ORDER GRANTING REEXAMINATION AND REJECT REEXAMINATION REQUEST UNDER 35 U.S.C. § 325(D)", "KEEP", "Title"),
    ("REQUESTER'S OPPOSITION TO PATENT OWNER PETITION TO THE DIRECTOR UNDER 37 C.F.R. § 1.181", "KEEP", "Title"),
    ("PURSUANT TO 37 C.F.R. § 1.183 AND 1.182 FOR SUSPENSION OF RULES AND TERMINATION OF REEXAMINATION", "KEEP", "Title"),
    ("UNDER 37 C.F.R. § 1.181 OR UNDER PROVISIONS DEEMED APPLICABLE BY THE COMMISSIONER", "KEEP", "Title"),
    ("UNDER 37 C.F.R. §§ 1.181, 1.182 TO VACATE THE FILING DATE FOR LACK OF SERVICE AND DEFICIENT REQUEST FOR EX PARTE REEXAMINATION", "KEEP", "Title"),
    ("UNDER 37 C.F.R. §§ 1.183 AND 1.182 TO DENY EX PARTE REEXAMINATION REQUEST UNDER 35 U.S.C. § 325(D)", "KEEP", "Title"),
    ("USPTO DIRECTOR UNDER 37 C.F.R. §§ 1.181–1.183, THE CRU DIRECTOR UNDER 37 C.F.R. §§ 1.181–1.183, THE CHIEF ADMINISTRATIVE PATENT JUDGE UNDER 37 C.F.R. §§ 41.3 & MPEP §§ 1208 & 2275 FOR AUTHORIZATION FOR THE BOARD TO CONSIDER THE REBUTTAL DECLARATION OF KELIN J. KUHN, PH.D., IN RESPONSE", "KEEP", "Title"),
    ("APPLE'S REPLYMEMORANDUM IN SUPPORT OF ITS MOTION FOR SUMMARY JUDGMENT ON PLAINTIFF'S PATENT INFRINGEMENT CLAIMS", "KEEP", "Title"),
    ("CISCO SYSTEMS, INC.'*S OPPOSITION TO PATENT OWNER'S COMBINED PETITION UNDER 37 C.F.R. §§ 1.183 AND 1.182 TO DENY EX PARTE REEXAMINATION REQUEST UNDER 35 U.S.C. § 325(D)", "KEEP", "Title"),
    # "THIS DECISION IS ISSUED PURSUANT TO" and numbered variants
    ("2. THIS DECISION IS ISSUED PURSUANT TO:", "KEEP", "Title"),
    ("THIS DECISION IS ISSUED PURSUANT TO:", "KEEP", "Title"),
    # "THIS IS A DECISION ON THE PETITION FILED" and numbered variants
    ("1. THIS IS A DECISION ON THE PETITION FILED 11/30/22.", "KEEP", "Title"),
    ("THIS IS A DECISION ON THE PETITION FILED 11/30/22.", "KEEP", "Title"),
    ("1. THIS IS A DECISION ON THE PETITION FILED 03/07/2024.", "KEEP", "Title"),
    ("1. THIS IS A DECISION ON THE PETITION FILED September 19, 2024.", "KEEP", "Title"),
    ("1. THIS IS A DECISION ON THE PETITION FILED September 24, 2024.", "KEEP", "Title"),
    ("1. THIS IS A DECISION ON THE PETITION FILED March 20, 2019.", "KEEP", "Title"),
    ("1. THIS IS A DECISION ON THE PETITION FILED October 15, 2024.", "KEEP", "Title"),
    # OCR variants
    ("1. THIS 1S A DECISION ON THE PETITION FILED _November 19, 2015", "KEEP", "Title"),
    ("1. THISIS A DECISION ON THE PETITION FILED 1 August 2016.", "KEEP", "Title"),
    # ": DECISION" continuation format -> Title (standalone "DECISION" before "In view of..." -> Decision, via context)
    (": DECISION", "KEEP", "Title"),
    (": DISMISSING PETITION", "KEEP", "Title"),
    (": GRANTING", "KEEP", "Title"),
    (": PETITION", "KEEP", "Title"),
]


@pytest.mark.parametrize("raw_input,expected_cl,expected_cat", TITLE_KEEP_CASES)
def test_true_titles_keep_and_title(raw_input: str, expected_cl: str, expected_cat: str) -> None:
    """True document titles must be KEEP with category Title."""
    cl, cat = _classify_and_categorize(raw_input)
    assert cl == expected_cl, f"classification: got {cl}, expected {expected_cl} for {raw_input[:50]!r}"
    assert cat == expected_cat, f"category: got {cat}, expected {expected_cat} for {raw_input[:50]!r}"


# ---- 4) CITATION-PREFIXED TITLES (STILL TITLE) ----

CITATION_TITLE_CASES = [
    ("C.F.R. § 1.181 REQUESTING WITHDRAWAL OF THE FINAL REJECTION AND ENTRY OF PATENT OWNER AMENDMENT IN AN EX PARTE REEXAMINATION PROCEEDING", "KEEP", "Title"),
    ("C.F.R. § 1.182 FOR REQUEST FOR CONTINUED REEXAMINATION AND ENTRY OF SUBMISSION AFTER FINAL REJECTION IN AN EX PARTE REEXAMINATION PROCEEDING", "KEEP", "Title"),
]


@pytest.mark.parametrize("raw_input,expected_cl,expected_cat", CITATION_TITLE_CASES)
def test_citation_prefixed_titles(raw_input: str, expected_cl: str, expected_cat: str) -> None:
    """Citation-prefixed lines (C.F.R. § at start) should still be Title."""
    cl, cat = _classify_and_categorize(raw_input)
    assert cl == expected_cl
    assert cat == expected_cat


# ---- 5) NORMALIZATION FIXES ----

NORMALIZATION_CASES = [
    ("DECISION DISMISSING PETITION UNDER§ 1.182", "DECISION DISMISSING PETITION UNDER § 1.182"),
    ("DECISION DISMISSING PETITION UNDER§ 1.183", "DECISION DISMISSING PETITION UNDER § 1.183"),
    ("DECISION DISMSSING PETITION UNDER 37 CER§ 1.181 AS UNTIMELY AND ENTERING AMENDMENT CANCELLING", "DECISION DISMISSING PETITION UNDER 37 C.F.R. § 1.181 AS UNTIMELY AND ENTERING AMENDMENT CANCELLING"),
    ("37 CFR 1.182).", "37 C.F.R. § 1.182"),
    ("CFR 1.956).", "37 C.F.R. § 1.956"),
    ("I], PETITION BASED ON UNINTENTIONAL DELAY", "PETITION BASED ON UNINTENTIONAL DELAY"),
]


@pytest.mark.parametrize("raw_input,expected", NORMALIZATION_CASES)
def test_normalization_fixes(raw_input: str, expected: str) -> None:
    """Normalization must fix UNDER§, CER§, DISMSSING, leading artifacts, citation-only."""
    result = normalize_line(raw_input)
    assert result == expected, f"got {result!r}, expected {expected!r}"


# ---- 6) CITATION-ONLY LINES – MUST NOT BE TITLE ----

CITATION_ONLY_NOT_TITLE = [
    ("37 CFR 1.182).", "KEEP"),
    ("CFR 1.956).", "KEEP"),
    ("MPEP § 2267.", "KEEP"),
    ("MPEP §724.02.", "KEEP"),
]


@pytest.mark.parametrize("raw_input,expected_cl", CITATION_ONLY_NOT_TITLE)
def test_citation_only_not_title(raw_input: str, expected_cl: str) -> None:
    """Citation-only lines must NOT be categorized as Title."""
    cl, cat = _classify_and_categorize(raw_input)
    assert cl == expected_cl
    assert cat != "Title", f"Citation-only {raw_input!r} must not be Title, got {cat}"


# ---- 7) HEADER BLOCKS – DO NOT MERGE INTO TITLE ----

HEADER_BLOCK_CASES = [
    "CENTRAL REEXAMINATION UNIT 2. THIS DECISION IS ISSUED PURSUANT TO:",
    "CENTRAL REEXAMINATION UNIT, 2. THIS DECISION IS ISSUED PURSUANT TO:",
]


@pytest.mark.parametrize("raw_input", HEADER_BLOCK_CASES)
def test_header_block_not_title(raw_input: str) -> None:
    """Header blocks (CENTRAL REEXAMINATION UNIT) must not be categorized as Title."""
    cl, cat = _classify_and_categorize(raw_input)
    assert cat != "Title", f"Header block must not be Title, got {cat}"


def test_no_merge_header_block_into_title() -> None:
    """Header block must NOT merge with following line into Title."""
    line_a = "CENTRAL REEXAMINATION UNIT 2. THIS DECISION IS ISSUED PURSUANT TO:"
    line_b = "37 C.F.R. § 1.181"
    norm_a = normalize_line(line_a)
    norm_b = normalize_line(line_b)
    rows = [
        _row(line_a, norm_a, "file.txt", 1, classification="KEEP", category=""),
        _row(line_b, norm_b, "file.txt", 2, classification="KEEP", category=""),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2
    assert not isinstance(result[0], MergedTitle)
    assert not isinstance(result[1], MergedTitle)


# ---- 8) DECISION CATEGORY (normalized line "DECISION" by itself) ----

DECISION_CATEGORY_CASES = [
    # L0 = "DECISION" in surrounding context (Request for Rehearing, petition granted/dismissed, etc.)
    ("DECISION", "Decision"),
]


@pytest.mark.parametrize("raw_input,expected_cat", DECISION_CATEGORY_CASES)
def test_decision_category(raw_input: str, expected_cat: str) -> None:
    """'DECISION' by itself (normalized) gets category 'Decision'."""
    _, cat = _classify_and_categorize(raw_input)
    assert cat == expected_cat, f"expected {expected_cat}, got {cat}"


# ---- 9) STATUS OF CLAIMS & STATUTES/REGULATIONS CATEGORIES ----

CATEGORY_CASES = [
    ("STATUS OF CLAIMS", "Status of Claims"),
    ("STATUS OF THE CLAIMS", "Status of Claims"),
    ("APPLICABLE LAW, RULES AND PROCEDURE", "Statutes, Regulations, and Procedures"),
    ("STATUTES AND REGULATIONS", "Statutes, Regulations, and Procedures"),
    ("RELEVANT AUTHORITY", "Statutes, Regulations, and Procedures"),
    # Laws and regs positive (from CSV)
    ("RELEVANT REGULATIONS", "Statutes, Regulations, and Procedures"),
    ("STATUTES, REGULATIONS, AND PATENT EXAMINING PROCEDURES", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE LAWS AND REGULATIONS", "Statutes, Regulations, and Procedures"),
    ("RELEVANT PROSECUTION HISTORY", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE RULES", "Statutes, Regulations, and Procedures"),
    ("APPLICABLE LAWS, RULES AND PROCEDURE", "Statutes, Regulations, and Procedures"),
    (r"\ APPLICABLE PROCEDURES", "Statutes, Regulations, and Procedures"),
    ("APPLICARLE PROCEDURES", "Statutes, Regulations, and Procedures"),
    ("RELEVANT LAW AND PROCEDURE", "Statutes, Regulations, and Procedures"),
    ("II. RELEVANT AUTHORITIES:", "Statutes, Regulations, and Procedures"),
    ("I. RELEVANT AUTHORITIES:", "Statutes, Regulations, and Procedures"),
    ("APPENDIX OF RELEVANT STATUTES, REGULATIONS, AND PROCEDURES*®", "Statutes, Regulations, and Procedures"),
]

# Negative: firm/CC lines must NOT get Statutes, Regulations, and Procedures
LAWS_REGS_NEGATIVE_CASES = [
    "SHIELLS LAW FIRM P.C",
    "LAW OFFICE OF PERRY M. FONSECA, PC",
    "CC: ETHERIDGE LAW GROUP",
    "CC: ETHERIDGE LAW GROUP.",
    "SOCIAL IP LAW GROUP, L.L.P.",
    "NEIFELD IP LAW, PC",
    "MATTER OF LAW, PURSUANT TO 37 C.EF.R. §§ 1.181, 1.182, AND 1.183.",
    "TERMINATION OF REEXAMINATION AS A MATTER OF LAW, PUSUANT TO 37",
    "TO INVOKE SUPERVISORY AUTHORITY OF THE DIRECTOR TO VACATE THE",
]


@pytest.mark.parametrize("raw_input,expected_cat", CATEGORY_CASES)
def test_new_categories(raw_input: str, expected_cat: str) -> None:
    """STATUS OF CLAIMS and Statutes/Regulations categories."""
    _, cat = _classify_and_categorize(raw_input)
    assert cat == expected_cat, f"expected {expected_cat}, got {cat}"


@pytest.mark.parametrize("raw_input", LAWS_REGS_NEGATIVE_CASES)
def test_laws_regs_negative_not_category(raw_input: str) -> None:
    """Firm names, CC lines, and title fragments must NOT get Statutes/Regulations category."""
    _, cat = _classify_and_categorize(raw_input)
    assert cat != "Statutes, Regulations, and Procedures", f"expected not Statutes/Regs, got {cat}"


# ---- 10) LAWS/REGS/CLAIMS HEADINGS -> KEEP (not REVIEW) ----

LAWS_REGS_KEEP_CASES = [
    "RELEVANT REGULATIONS",
    "STATUTES, REGULATIONS, PATENT EXAMINING PROCEDURES",
    "RELEVANT AUTHORITY",
    "REQUIREMENTS FOR A SHOWING OF SUFFICIENT CAUSE AND AN EXTENSION FOR A REASONABLE TIME",
    "RELEVANT PROSECUTION HISTORY",
    "STATUS OF CLAIMS",
    "APPLICABLE LAW, RULES AND PROCEDURE",
    "APPLICABLE RULE",
    "REGULATIONS AND PATENT EXAMINING PROCEDURES",
    "APPLICABLE LAW AND REGULATIONS",
    "APPLICABLE REGULATIONS",
    "APPLICABLE PROCEDURES",
    "STATUTES AND REGULATIONS",
    "STATUTES, REGULATIONS AND/OR PATENT EXAMINING PROCEDURES",
    "RELEVANT STATUTES",
    "PERTINENT RULES",
]


@pytest.mark.parametrize("raw_input", LAWS_REGS_KEEP_CASES)
def test_laws_regs_keep_classification(raw_input: str) -> None:
    """Laws/regs/claims section headings must be KEEP, not REVIEW."""
    cl, _ = _classify_and_categorize(raw_input)
    assert cl == "KEEP", f"expected KEEP, got {cl}"
