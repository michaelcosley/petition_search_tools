"""Tests for classification (KEEP/IGNORE/REVIEW) of section headings."""

import pytest

from src.extraction.extract_section_headings import classify, load_config, score_line
from src.extraction.normalization import normalize_line


def _classify_line(text: str, *, normalized: bool = False) -> str:
    """Run text through normalize_line, score_line, and classify."""
    if not normalized:
        text = normalize_line(text)
    keep_score, ignore_score, _, _ = score_line(text)
    config = load_config()
    return classify(keep_score, ignore_score, config)


# =========================
# ADDRESSES (should be IGNORE)
# =========================

@pytest.mark.parametrize(
    "raw_input,expected",
    [
        ("901 NORTH GLEBE ROAD, 11TH FLOOR ARLINGTON, VA 22203", "IGNORE"),
        ("30 ROCKEFELLER PLAZA 20TH FLOOR NEW YORK, NY 10112", "IGNORE"),
        ("2040 MAIN STREET, FOURTEENTH FLOOR IRVINE CA 92614", "IGNORE"),
        ("101 WEST BROADWAY, SUITE 1600 SAN DIEGO, CA 92101", "IGNORE"),
        ("2001 ROSS AVENUE SUITE 900 DALLAS, TX 75201", "IGNORE"),
        ("445 WILLARD AVE SUITE 600 CHEVY CHASE, MD 20815", "IGNORE"),
        ("P.O. BOX 1022 MINNEAPOLIS, MN 55440-1022", "IGNORE"),
        ("PO BOX 1860 LOS GATOS, CA 95031-1860", "IGNORE"),
        ("DOCKET CLERK P.O. DRAWER 800889 DALLAS, TX 75380", "IGNORE"),
        ("1574 NE QUAYSIDE TERRACE MIAMI FL 33138", "IGNORE"),
        ("345 SOUTH PATRICK STREET ALEXANDRIA, VA 22314", "IGNORE"),
        ("THE CHRYSLER BUILDING 405 LEXINGTON AVE, 46TH FLOOR NEW YORK, NY 10174", "IGNORE"),
        ("ONE GATEWAY CENTER NEWARK, NJ 07102", "IGNORE"),
        ("8150 NORTH CENTRAL EXPRESSWAY 10 FLOOR DALLAS, TX 75206", "IGNORE"),
        ("107 FLOOR WASHINGTON, DC 20005 NAVEEN MODI", "IGNORE"),
        ("30 SOUTH 177 STREET PHILADELPHIA, PA 19103-4196 DEC 0 4 2025 OFFICE OF PETITIONS CHAD PETERSON", "IGNORE"),
        ("UNITED STATES PATENT AND TRADEMARK OFFICE BEFORE THE PATENT TRIAL AND APPEALS BOARD", "IGNORE"),
        ("3120 PRINCETON PIKE SUITE 303 LAWRENCEVILLE, NJ 08648", "IGNORE"),
        ("101 WEST BROADWAY, SUITE 1600 SAN DIEGO, CA 92101", "IGNORE"),
        ("UNITED STATES PATENT AND TRADEMARK OFFICE CAREY RODRIQUEZ MILIAN GONYA, LLP 1395 BRICKELL AVENUE, SUITE 700 MIAMI FL 33131", "IGNORE"),
        ("1000 WEST MCNAB ROAD, SUITE 308 POMPANO BEACH FL 33069", "IGNORE"),
        ("UNITED STATES PATENT AND TRADEMARK OFFICE ADLER POLLOCK & SHEEHAN P.C ONE CITIZENS PLAZA 8TH FLOOR PROVIDENCE, RI 02903", "IGNORE"),
        ("492 ROUTE 46 EAST FAIRFIELD NJ 07004", "IGNORE"),
        ("30 ROCKEFELLER PLAZA 20TM FLOOR NEW YORK, NY 10112", "IGNORE"),
        ("REEXAMINATION CONTROL NO. : 90013949 PATENT NO. : D778103 ART UNIT : 2900", "IGNORE"),
        ("30 ROCKEFELLER PLAZA 207! FLOOR NEW YORK, NY 10112", "IGNORE"),
        ("THOMAS M. FREIBURGER P.O. BOX 1026 FEB - 8 2018 TIBURON CA 94920", "IGNORE"),
        ("2000 VALLEJO STREET, APT. 6 SAN FRANCISCO, CA 94123", "IGNORE"),
        ("PO BOX 1860 LOS GATOS, CA 95031-1860", "IGNORE"),
        ("UNITED STATES PATENT AND TRADEMARK OFFICE BEFORE THE PATENT TRIAL AND APPEAL BOARD", "IGNORE"),
    ],
    ids=[
        "standard_street_address",
        "highrise_address",
        "floor_spelled_out",
        "suite_address",
        "suite_address_no_comma",
        "suite_md",
        "po_box_standard",
        "po_box_no_periods",
        "po_drawer_variant",
        "no_comma_zip",
        "standard_zip_no_suite",
        "building_name",
        "gateway_center",
        "floor_number_ocr",
        "floor_plus_name",
        "uspto_office_petitions",
        "uspto_ptab_board",
        "princeton_pike_suite",
        "west_broadway_suite",
        "uspto_firm_address",
        "mcnab_road_suite",
        "uspto_citizens_plaza",
        "route_46_east",
        "20tm_floor_ocr",
        "reexam_control_patent_art",
        "207_exclaim_floor_ocr",
        "person_po_box",
        "apt_suite",
        "po_box_los_gatos",
        "uspto_appeal_board",
    ],
)
def test_address_ignore(raw_input: str, expected: str) -> None:
    assert _classify_line(raw_input) == expected


# =========================
# FIRM NAMES (should be IGNORE)
# =========================

@pytest.mark.parametrize(
    "raw_input,expected",
    [
        ("ARNOLD & PORTER LLP", "IGNORE"),
        ("FINNEGAN, HENDERSON, FARABOW GARRETT & DUNNER LLP", "IGNORE"),
        ("NIXON PEABODY LLP", "IGNORE"),
        ("PAUL HASTINGS LLP", "IGNORE"),
        ("LUEDEKA NEELY GROUP, P.C.", "IGNORE"),
        ("HOLLAND & BONZAGNI, P.C.", "IGNORE"),
        ("BUCHANAN, INGERSOLL & ROONEY PC", "IGNORE"),
        ("BRYAN CAVE LEIGHTON PAISNERLLP", "IGNORE"),
        ("GIVSON DUNN & CRUTCHER LLP", "IGNORE"),
        ("PERKINS COIJE LLP-SDO GENERAL", "IGNORE"),
        ("FISH & RICHARDSON P.C. (DC) P.O. BOX 1022 MINNEAPOLIS, MN 55440-1022", "IGNORE"),
        ("BAKER HOSTETLER 1735 MARKET STREET SUITE 3300 PHILADELPHIA PA 19103-7501", "IGNORE"),
        ("RAMEY LLP", "IGNORE"),
        ("UNIFIED PATENTS, LLC", "IGNORE"),
        ("SABETY+ASSOCIATES, PLLC", "IGNORE"),
        ("ATTN: IP DOCKETING P.O. BOX 7037 ATLANTA, GA 30357-0037", "IGNORE"),
        ("CC: ETHERIDGE LAW GROUP 2600 EAST SOUTHLAKE BLVD, SUITE 120-324 SOUTHLAKE TX 76092", "IGNORE"),
    ],
    ids=[
        "major_llp",
        "finnegan",
        "nixon_peabody",
        "paul_hastings",
        "pc_suffix",
        "pc_variant",
        "pc_no_period",
        "llp_missing_space",
        "ocr_misspelled_gibson",
        "ocr_perkins_coie",
        "firm_plus_address",
        "firm_plus_full_address",
        "small_llp",
        "llc",
        "pllc_plus_symbol",
        "attn_line",
        "cc_law_group",
    ],
)
def test_firm_name_ignore(raw_input: str, expected: str) -> None:
    assert _classify_line(raw_input) == expected


# =========================
# PARTY INFO / FIRM / ADDRESS (spec tests - should be IGNORE)
# =========================

@pytest.mark.parametrize(
    "raw_input,expected",
    [
        ("PATENT OWNER: STEVEN J SHATTIL", "IGNORE"),
        ("THIRD PARTY REQUESTER: QUINN EMANUEL", "IGNORE"),
        ("PATENT OWNER'S CORRESPONDENCE ADDRESS: WOLF GREENFIELD & SACKS, P.C. 600 ATLANTIC AVENUE BOSTON, MA 02210-2206", "IGNORE"),
        ("#2607-1178 HEFFLEY CR. COQUITLAM, BRITISH COLUMBIA V3B0A7 CANADA", "IGNORE"),
        ("FISH & RICHARDSON, P.C.", "IGNORE"),
    ],
    ids=[
        "party_owner_name_only",
        "third_party_requester_firm_only",
        "correspondence_address_block",
        "foreign_address_canada",
        "firm_name_only",
    ],
)
def test_party_firm_address_ignore(raw_input: str, expected: str) -> None:
    """Party blocks, firm names, and addresses must be IGNORE."""
    assert _classify_line(raw_input) == expected
