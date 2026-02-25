"""
Detect address-like lines for categorization as Address (IGNORE).
Used to tag address blocks so they are never merged into titles.
"""

import re

# US state abbreviations (2-letter)
_US_STATES_ABBREV = frozenset(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD "
    "MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC "
    "SD TN TX UT VT VA WA WV WI WY DC".split()
)

# US state full names (uppercase for matching)
_US_STATES_FULL = frozenset(
    "ALABAMA ALASKA ARIZONA ARKANSAS CALIFORNIA COLORADO CONNECTICUT "
    "DELAWARE FLORIDA GEORGIA HAWAII IDAHO ILLINOIS INDIANA IOWA KANSAS "
    "KENTUCKY LOUISIANA MAINE MARYLAND MASSACHUSETTS MICHIGAN MINNESOTA "
    "MISSISSIPPI MISSOURI MONTANA NEBRASKA NEVADA NEW HAMPSHIRE NEW JERSEY "
    "NEW MEXICO NEW YORK NORTH CAROLINA NORTH DAKOTA OHIO OKLAHOMA OREGON "
    "PENNSYLVANIA RHODE ISLAND SOUTH CAROLINA SOUTH DAKOTA TENNESSEE "
    "TEXAS UTAH VERMONT VIRGINIA WASHINGTON WEST VIRGINIA WISCONSIN "
    "WYOMING DISTRICT OF COLUMBIA".split()
)

# Canadian provinces/territories (abbrev + long-form)
# Note: exclude "AND" (from "NEWFOUNDLAND AND LABRADOR") to avoid false positives
_CA_PROVINCES_ABBREV = frozenset("AB BC MB NB NL NS NT NU ON PE QC SK YT".split())
_CA_PROVINCES_LONG = frozenset(
    "ALBERTA BRITISH COLUMBIA MANITOBA NEW BRUNSWICK NEWFOUNDLAND "
    "NOVA SCOTIA NORTHWEST TERRITORIES NUNAVUT ONTARIO PRINCE EDWARD ISLAND "
    "QUEBEC SASKATCHEWAN YUKON LABRADOR".split()
)

# Countries (international address signals)
_COUNTRIES = frozenset(
    "CANADA CHINA UNITED KINGDOM GERMANY JAPAN FRANCE INDIA KOREA "
    "MEXICO IRELAND AUSTRALIA".split()
)

# Street type tokens (whole-word)
_STREET_TYPES = frozenset(
    "ST STREET AVE AVENUE BLVD BOULEVARD RD ROAD DR DRIVE LN LANE "
    "CT COURT CIR CIRCLE PL PLACE PKWY PARKWAY PIKE HWY HIGHWAY "
    "TER TERRACE WAY PLZ PLAZA ROUTE EXPRESSWAY SQUARE CR".split()
)

# Unit tokens
_UNIT_TOKENS = frozenset("SUITE STE APT APARTMENT FLOOR FL UNIT".split())

# US ZIP: 5 digits or 5+4
_ZIP_RE = re.compile(r"\b\d{5}(?:-\d{4})?\b")
# Canadian postal: A1A 1A1 or A1A1A1
_CA_POSTAL_RE = re.compile(r"\b[A-Z]\d[A-Z]\s*\d[A-Z]\d\b", re.I)
# Leading number + street (e.g. "101 WEST", "12 HAMILTON", "875 15TM STREET")
_LEADING_NUM_STREET = re.compile(r"^\d+\s+\S+", re.I)

# ---- Exclusions: lines matching these are NOT addresses ----
_NOT_ADDRESS = re.compile(
    r"\b(?:U\.?\s*S\.?\s*C\.?|USC)\s*§|"  # 35 U.S.C. § 304
    r"\b(?:37|35)\s*(?:C\.?\s*F\.?\s*R\.?|CFR)\b|"  # 37 CFR, 35 CFR
    r"\bC\.?\s*F\.?\s*R\.?\s*§|"  # C.F.R. § 1.181 (standalone CFR citation)
    r"\b\d+\s*;\s*USPQ\b|"  # 190; USPQ 425
    r"\d+\s+494\s+U\.?\s*S\.\b|"  # 34 494 U.S. 319
    r"\d{4}/\d{7}\s*\([A-Z]+\)|"  # 2014/0142266 (SAKAMOTO)
    r"\b\d+\s+IPR\b|"  # 822 IPR, 1444 IPR
    r"IN THE UNITED STATES DISTRICT COURT|"
    r"UNITED STATES PATENT AND TRADEMARK|"  # OFFICE/OFFIGE
    r"UNITED STATES DEPARTMENT OF COMMERCE|"
    r"\bU\.?\s*S\.?\s*PATENT\b|"  # U.S. PATENT NO, U.S. PATENT 8,078,498
    r"\bUSPTO\b|"  # USPTO ORDER
    r"\bEX\s+PARTE\s+REEXAMINATION\b|"  # EX PARTE REEXAMINATION
    r"\bOFFICE\s+ACTION\b|"  # OFFICE ACTION
    r"\bVIA\s+IDS\b|"  # FILED VIA IDS (Information Disclosure Statement)
    r"\bCOVID-19\b|"  # pandemic reference
    r"\bPATENT\s+NO\.?\s*(?:\d|$)|"  # PATENT NO or PATENT NO. 123
    r"\b\d+\.\d{2,}\s+TO\s+SEAL\b|"  # 1.182 TO SEAL (CFR section)
    r"\b\d{1,2}\s*,\s*\d{4}\s+OFFICE\b",  # SEPTEMBER 16, 2021 OFFICE (date)
    re.I,
)


def is_address_line(normalized: str) -> bool:
    """
    True if the normalized line looks like an address (street, PO box, etc.).
    Returns False for statute citations, case cites, IPR markers, court captions.
    """
    s = normalized.strip()
    if not s or len(s) < 10:
        return False

    # Exclusions first
    if _NOT_ADDRESS.search(s):
        return False

    # Early exit: no digits and not PO Box / not country-at-end => unlikely address
    has_any_digit = bool(re.search(r"\d", s))
    if not has_any_digit and not re.search(r"\bP\.?\s*O\.?\s*(?:BOX|DRAWER)\s+\d+", s, re.I):
        last_word = s.upper().split()[-1].rstrip(".,;:") if s.split() else ""
        if last_word not in _COUNTRIES:
            return False

    words = s.upper().split()
    if not words:
        return False

    # PO Box / Drawer
    if re.search(r"\bP\.?\s*O\.?\s*(?:BOX|DRAWER)\s+\d+", s, re.I):
        return True

    # US state + ZIP (city, ST 12345 or city, TEXAS 12345)
    if _ZIP_RE.search(s):
        for i, w in enumerate(words):
            w_clean = w.rstrip(".,;:")
            if w_clean in _US_STATES_ABBREV:
                return True
            if w_clean in _US_STATES_FULL:
                return True
            # Multi-word: NEW YORK, NEW JERSEY, etc.
            if w_clean == "NEW" and i + 1 < len(words):
                nxt = words[i + 1].rstrip(".,;:")
                if nxt in ("YORK", "JERSEY", "MEXICO", "HAMPSHIRE"):
                    return True
            if w_clean == "NORTH" and i + 1 < len(words) and words[i + 1].rstrip(".,;:") in ("CAROLINA", "DAKOTA"):
                return True
            if w_clean == "SOUTH" and i + 1 < len(words) and words[i + 1].rstrip(".,;:") in ("CAROLINA", "DAKOTA"):
                return True
            if w_clean == "WEST" and i + 1 < len(words) and words[i + 1].rstrip(".,;:") == "VIRGINIA":
                return True
            if w_clean == "DISTRICT" and i + 2 < len(words) and words[i + 1].rstrip(".,;:") == "OF" and words[i + 2].rstrip(".,;:") == "COLUMBIA":
                return True

    # Canadian province + postal
    if _CA_POSTAL_RE.search(s):
        return True
    # "NEWFOUNDLAND AND LABRADOR" (phrase; "AND" alone excluded to avoid false positives)
    if "NEWFOUNDLAND AND LABRADOR" in s.upper():
        if "CANADA" in words or _CA_POSTAL_RE.search(s):
            return True
    for w in words:
        wc = w.rstrip(".,;:")
        if wc in _CA_PROVINCES_ABBREV or wc in _CA_PROVINCES_LONG:
            if "CANADA" in words or _CA_POSTAL_RE.search(s):
                return True
            # "COQUITLAM, BRITISH COLUMBIA" even without postal
            if wc in ("BRITISH", "COLUMBIA") or "BRITISH COLUMBIA" in s.upper():
                return True
            if wc in _CA_PROVINCES_LONG:
                return True

    # Country at end (international)
    if words[-1].rstrip(".,;:") in _COUNTRIES:
        # City, postal COUNTRY or City, province COUNTRY
        if "," in s or _CA_POSTAL_RE.search(s) or re.search(r"\b\d{5,}\b", s):
            return True
        # BEIJING, 10000-7 CHINA
        if re.search(r",\s*\d[\d\-]+\s+(?:CHINA|JAPAN|KOREA)", s, re.I):
            return True

    # Washington, D.C. / DC
    if re.search(r"WASHINGTON\s*,\s*D\.?\s*C\.?\s*\d{5}", s, re.I):
        return True

    # Street type + number (e.g. "101 WEST BROADWAY, SUITE 1600")
    has_street_type = any(w.rstrip(".,;:") in _STREET_TYPES for w in words)
    has_unit = any(w.rstrip(".,;:") in _UNIT_TOKENS for w in words)
    has_leading_num = bool(_LEADING_NUM_STREET.match(s))
    has_digit = bool(re.search(r"\d", s))

    # Require at least one digit for street-type/unit matches (avoids "CAUSE AND AN EXTENSION FOR A REASONABLE")
    if has_street_type and (has_unit or has_leading_num or _ZIP_RE.search(s)) and has_digit:
        return True

    # SUITE/STE/FLOOR leading or with street (require digit)
    if has_unit and (has_leading_num or has_street_type) and has_digit:
        return True

    # Partial: "1000 WEST MCNAB ROAD, SUITE 308" - number + ROAD + SUITE
    if has_unit and re.search(r"\d+\s+(?:WEST|EAST|NORTH|SOUTH|N\.?W\.?|S\.?E\.?|N\.?E\.?|S\.?W\.?)?\s+[A-Z]", s, re.I):
        return True

    # "12 HAMILTON COURT" - number + name + court/street type
    if has_leading_num and has_street_type:
        return True

    # "10250 CONSTELLATION BOULEVARD" - number + name + boulevard
    if has_leading_num and any(w.rstrip(".,;:") in _STREET_TYPES for w in words):
        return True

    # ATTN/CC + street (e.g. "ATTN: IP DOCKETING 555 TWELFTH STREET, NW") - require digit
    if re.search(r"^(?:ATTN|CC|ATIN)\s*:", s, re.I) and (has_street_type or _ZIP_RE.search(s)) and has_digit:
        return True

    # Party block with address (THIRD PARTY REQUESTER: ... 4409 TETBURY PLACE)
    if re.search(r"(?:PATENT\s+OWNER|THIRD\s+PARTY\s+REQUESTER|COUNSEL\s+FOR)\s*:", s, re.I):
        if (has_street_type or has_unit or _ZIP_RE.search(s) or _LEADING_NUM_STREET.search(s)) and has_digit:
            return True

    return False
