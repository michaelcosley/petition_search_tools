"""Tests for address detection and Address category."""

from dataclasses import dataclass

import pytest

from src.extraction.address_detector import is_address_line
from src.extraction.extract_section_headings import classify, load_config, score_line
from src.extraction.normalization import normalize_line
from src.extraction.title_merge import merge_consecutive_titles


def _classify_line(text: str) -> tuple[str, str]:
    """Run text through normalize, score, classify. Returns (classification, category)."""
    norm = normalize_line(text)
    keep_score, ignore_score, _, _ = score_line(norm)
    cl = classify(keep_score, ignore_score, load_config())
    # Address override (same as pipeline)
    if is_address_line(norm):
        return ("IGNORE", "Address")
    from src.extraction.categorization import get_category

    cat = get_category(norm)
    return (cl, cat)


# ---- A) Address Detector Cases ----

ADDRESS_DETECTOR_CASES = [
    # (raw_input, expected_is_address, test_id)
    # Full US addresses
    ("101 WEST BROADWAY, SUITE 1600 SAN DIEGO, CA 92101", True, "us_full_suite_city_state_zip"),
    ("1290 AVENUE OF THE AMERICAS NEW YORK, NY 10104", True, "us_full_city_state_zip"),
    ("2323 VICTORY AVENUE, SUITE 700 DALLAS, TEXAS 75219", True, "us_full_state_spelled_out"),
    ("379 LYLTON AVENUE PALO ALTO, CA 94301", True, "us_full_no_commas_city_state_zip"),
    ("400 SOUTH HOPE STREET LOS ANGELES, CA 90071-2899", True, "us_full_zip_plus4"),
    # Partial US addresses
    ("1000 WEST MCNAB ROAD, SUITE 308", True, "us_partial_suite_only"),
    ("1001 FOURTH AVENUE ; SUITE 4200", True, "us_partial_semicolon_suite"),
    ("1301 MCKINNEY : SUITE 5100", True, "us_partial_colon_suite"),
    ("2200 PENNSYLVANIA AVE. NW SUITE 400E", True, "us_partial_ave_nw_suite"),
    ("3333 LEE PARKWAY SUITE 460", True, "us_partial_parkway_suite"),
    ("10250 CONSTELLATION BOULEVARD", True, "us_partial_street_only_boulevard"),
    ("12 HAMILTON COURT", True, "us_partial_street_only_court"),
    # PO Box
    ("P.O. BOX 11583 SALT LAKE CITY, UT 84110", True, "po_box_periods"),
    ("PO BOX 390460 MOUNTAIN VIEW, CA 94039-0460", True, "po_box_no_periods_zip4"),
    ("PO BOX 1860 LOS GATOS, CA 95031-1860", True, "po_box_city_state_zip"),
    # Street types
    ("1451 DOLLEY MADISON BLVD. SUITE 210", True, "street_type_blvd"),
    ("707 WILSHIRE BOULEVARD LOS ANGELES, CA 90017", True, "street_type_boulevard"),
    ("1940 DUKE STREET", True, "street_type_street_only"),
    ("215 SOUTH MONROE STREET", True, "street_type_street_with_directional"),
    ("492 ROUTE 46 EAST", True, "street_type_route"),
    ("5718 WESTHEIMER RD SUITE 1000", True, "street_type_rd"),
    ("2930 DOMINGO AVENUE", True, "street_type_avenue"),
    ("465 FAIRCHILD DRIVE SUITE 125 MOUNTAIN VIEW, CA 94043", True, "street_type_drive_suite_city_state_zip"),
    # Unit/floor
    ("875 15TM STREET, N.W.", True, "unit_floor_street_nw_ocr"),
    ("1100 13'# STREET, NW SUITE 1200", True, "unit_floor_hash_quote_noise"),
    ("233 SOUTH WACKER DRIVE 6300 WILLIS TOWER", True, "unit_floor_building_number_like"),
    ("SUITE 1700 2 NORTH LASALLE STREET", True, "suite_leading"),
    ("SUITE 400 WASHINGTON, D.C. 20007", True, "suite_then_city_state_zip"),
    # International
    ("#2607-1178 HEFFLEY CR. COQUITLAM, BRITISH COLUMBIA V3B0A7 CANADA", True, "canada_bc_postal_code"),
    ("COQUITLAM, BC V3B 0A7 CANADA", True, "canada_abbrev_province_postal_code"),
    ("BEIJING, 10000-7 CHINA", True, "china_city_postal_country"),
    # OCR noise
    ("9582 FEATHERHILL DR : VILLA PARK, CA 92861", True, "ocr_colon_city_state_zip"),
    ("8150 NORTH CENTRAT. EXPRESSWAY :", True, "ocr_expressway_misspell"),
    ("225 § 6! STREET, SUITE 3900", True, "ocr_weird_symbol_in_street"),
    # Party blocks with address
    ("THIRD PARTY REQUESTER: CHAD PETERSON 4409 TETBURY PLACE", True, "party_line_contains_address"),
    ("ATTN: IP DOCKETING DEPT 555 TWELFTH STREET, NW", True, "attn_docketing_contains_address"),
]

NOT_ADDRESS_CASES = [
    ("535 U.S.C. 302 § 35 U.S.C. § 304", "not_address_statute_citations"),
    ("737 CFR. § 1.182", "not_address_cfr_citation"),
    # Patent document false positives (should not be Address)
    ("RESPONSE AND (2) A REQUEST FOR A TEMPORARY SUSPENSION IN RESPONDING", "not_address_patent_response_and_request"),
    ("AND (2) USPTO ORDER GRANTING REEXAMINATION OF U.S. PATENT NO", "not_address_uspto_order_patent_no"),
    ("THE REQUEST FOR EX PARTE REEXAMINATION OF U.S. PATENT 8,078,498 AND REQUEST", "not_address_ex_parte_reexam_patent_number"),
    ("OUTBREAK MUST ACTUALLY MENTION COVID-19 BY NAME AND EXPLAIN HOW", "not_address_covid19_reference"),
    ("SEPTEMBNER 16, 2021 OFFICE ACTION AND FOR WITHDRAWAL OF THE", "not_address_office_action_date"),
    ("1.182 TO SEAL DOCUMENT VERSIONS FILED VIA IDS AND SUBSTITUTE", "not_address_cfr_section_via_ids"),
    ("190; USPQ 425, 426-27 (CCPA 1976)", "not_address_case_cite_with_numbers"),
    ("34 494 U.S. 319, 335 (1976)", "not_address_us_reports_case_cite"),
    ("2014/0142266 (SAKAMOTO)", "not_address_pub_number"),
    ("90/013,069 06/07/2017 RE43529 124370240 9958 113093 7590 Q2/22/24 EXAMINER", "not_address_metadata_row"),
    ("822 IPR", "not_address_ipr_marker"),
    ("1444 IPR", "not_address_ipr_marker_2"),
    ("3 BUSINESS PARTNERSHIP", "not_address_leading_number_no_street_type"),
    ("24341 CONVERSION REQUEST", "not_address_request_id"),
    ("IN THE UNITED STATES DISTRICT COURT FOR THE DISTRICT OF DELAWARE MASIMO CORPORATION", "not_address_court_caption"),
    ("UNITED STATES PATENT AND TRADEMARK OFFIGE UNTTED STATES DEPARTMENT OF COMMERCE", "not_address_uspto_header"),
]


@pytest.mark.parametrize("raw_input,expected,test_id", ADDRESS_DETECTOR_CASES, ids=[c[2] for c in ADDRESS_DETECTOR_CASES])
def test_is_address_line_true(raw_input: str, expected: bool, test_id: str) -> None:
    """Address-like lines should return True from is_address_line."""
    norm = normalize_line(raw_input)
    assert is_address_line(norm) is True, f"{test_id}: expected is_address_line=True for {raw_input!r}"


@pytest.mark.parametrize("raw_input,test_id", NOT_ADDRESS_CASES, ids=[c[1] for c in NOT_ADDRESS_CASES])
def test_is_address_line_false(raw_input: str, test_id: str) -> None:
    """Non-address lines (citations, IPR, etc.) should return False."""
    norm = normalize_line(raw_input)
    assert is_address_line(norm) is False, f"{test_id}: expected is_address_line=False for {raw_input!r}"


# ---- B) Integration: Address => IGNORE + category Address ----

INTEGRATION_CASES = [
    ("1000 WEST MCNAB ROAD, SUITE 308", "IGNORE", "Address"),
    ("101 WEST BROADWAY, SUITE 1600 SAN DIEGO, CA 92101", "IGNORE", "Address"),
    ("P.O. BOX 11583 SALT LAKE CITY, UT 84110", "IGNORE", "Address"),
    ("#2607-1178 HEFFLEY CR. COQUITLAM, BRITISH COLUMBIA V3B0A7 CANADA", "IGNORE", "Address"),
    ("BEIJING, 10000-7 CHINA", "IGNORE", "Address"),
]


@pytest.mark.parametrize("raw_input,expected_cl,expected_cat", INTEGRATION_CASES)
def test_integration_address_ignore_and_category(raw_input: str, expected_cl: str, expected_cat: str) -> None:
    """Address lines should be IGNORE with category Address."""
    cl, cat = _classify_line(raw_input)
    assert cl == expected_cl, f"classification: got {cl}, expected {expected_cl}"
    assert cat == expected_cat, f"category: got {cat}, expected {expected_cat}"


# ---- C) Title-merge guard: address lines must NOT merge into Title ----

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
    ("1001 FOURTH AVENUE SUITE 4200", "SEATTLE, WA 98154"),
    ("ATTN: IP DOCKETING DEPT 555 TWELFTH STREET, NW", "WASHINGTON, DC 20004-1206"),
    ("THIRD PARTY REQUESTER: CHAD PETERSON 4409 TETBURY PLACE", "RALEIGH, NC 27613"),
    ("DECISION DISMISSING PETITION", "1000 WEST MCNAB ROAD, SUITE 308"),
]


@pytest.mark.parametrize("line_a,line_b", MERGE_GUARD_CASES)
def test_no_title_merge_address_continuation(line_a: str, line_b: str) -> None:
    """Address-like lines must never be merged into Title."""
    norm_a = normalize_line(line_a)
    norm_b = normalize_line(line_b)
    rows = [
        _row(line_a, norm_a, "file.txt", 1),
        _row(line_b, norm_b, "file.txt", 2),
    ]
    result = merge_consecutive_titles(rows)
    assert len(result) == 2, "Address continuation must not merge"
    from src.extraction.title_merge import MergedTitle

    assert not isinstance(result[0], MergedTitle) or result[0].category != "Title"
    assert not isinstance(result[1], MergedTitle)
