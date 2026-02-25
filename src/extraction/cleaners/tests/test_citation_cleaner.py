"""Tests for citation cleaner (MPEP, CFR, USC normalization)."""

import pytest

from src.extraction.cleaners.citation_cleaner import clean_citations


# Basic CFR
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 CFR 1.181", "37 C.F.R. § 1.181"),
        ("37 C.F.R. 1.181", "37 C.F.R. § 1.181"),
        ("37 C.F.R. §1.181", "37 C.F.R. § 1.181"),
        ("37 C.F.R § 1.181", "37 C.F.R. § 1.181"),
        ("CFR 1.183", "37 C.F.R. § 1.183"),
    ],
)
def test_cfr_basic(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Encoding
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 C.F.R. Â§ 1.181", "37 C.F.R. § 1.181"),
        ("C.F.R. Â§Â§ 1.181, 1.182", "37 C.F.R. §§ 1.181, 1.182"),
        ('â€œPETITION UNDER 37 CFR 1.181â€', "PETITION UNDER 37 C.F.R. § 1.181"),
        ("37 C.F.R. 8Â§ 1.181", "37 C.F.R. § 1.181"),
    ],
)
def test_encoding(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# USC
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("35 U.S.C. 304", "35 U.S.C. § 304"),
        ("35 USC § 304", "35 U.S.C. § 304"),
        ("35U SC. Â§Â§ 313, 314(0)", "35 U.S.C. §§ 313, 314(0)"),
        ("2135 U.S.C. § 304", "35 U.S.C. § 304"),
    ],
)
def test_usc(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# MPEP
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("MPEP Â§ 724.02", "MPEP § 724.02"),
        ("19 MPEP § 2261", "MPEP § 2261"),
        ("(MPEP) § 2261", "MPEP § 2261"),
        ("MPEP §724.02", "MPEP § 724.02"),
    ],
)
def test_mpep(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Multiple sections
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 C.F.R. §§ 1.181, 1.182, AND 1.183", "37 C.F.R. §§ 1.181, 1.182, 1.183"),
        ("37 CFR §§1.181 / 1.182", "37 C.F.R. §§ 1.181, 1.182"),
        ("37 C.F.R. §§ 1.181-1.183", "37 C.F.R. §§ 1.181–1.183"),
    ],
)
def test_multiple_sections(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Subsections
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 CFR 1.510(6)(5)", "37 C.F.R. § 1.510(6)(5)"),
        ("MPEP § 804(1)(D)", "MPEP § 804(1)(D)"),
        ("U.S.C. § 325(D)", "U.S.C. § 325(D)"),
    ],
)
def test_subsections(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# OCR
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 C.E.R. § 1.59", "37 C.F.R. § 1.59"),
        ("37 CEFR § 1.182", "37 C.F.R. § 1.182"),
        ("37 C.FR. § 1.182", "37 C.F.R. § 1.182"),
        ("UNDER37 C.F.R. § 1.181", "UNDER 37 C.F.R. § 1.181"),
    ],
)
def test_ocr(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Leading noise
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("°37 CFR § 1.183", "37 C.F.R. § 1.183"),
        ("2° MPEP § 2232", "MPEP § 2232"),
        ("15 37 CFR 1.510", "37 C.F.R. § 1.510"),
        ("737 CFR § 1.182", "37 C.F.R. § 1.182"),
        ("637 CFR § 1.182", "37 C.F.R. § 1.182"),
    ],
)
def test_leading_noise(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Trailing punctuation
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 CFR 1.181).", "37 C.F.R. § 1.181"),  # spec: citation-only strips trailing ).
        ('CFR 1.183"', "37 C.F.R. § 1.183"),
        ("37 C.F.R. § 1.182,", "37 C.F.R. § 1.182"),
    ],
)
def test_trailing_punct(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Embedded
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("PETITION UNDER 37 CFR 1.182 IN EX PARTE REEXAMINATION", "PETITION UNDER 37 C.F.R. § 1.182 IN EX PARTE REEXAMINATION"),
        ("UNDER 35 U.S.C. § 325(D)", "UNDER 35 U.S.C. § 325(D)"),
        ("AND MPEP §2281", "AND MPEP § 2281"),
    ],
)
def test_embedded(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# Failure cases - do not over-normalize
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("CLAIM UNDER 37 CFR", "CLAIM UNDER 37 C.F.R."),
        ("APPLICATION UNDER USC", "APPLICATION UNDER USC"),
        ("MPEP", "MPEP"),
        ("37 CFR LA7G@)", "37 C.F.R."),
        ("APPLICATION FOR PATENT ABANDONED UNINTENTIONALLY UNDER 37 CFR", "APPLICATION FOR PATENT ABANDONED UNINTENTIONALLY UNDER 37 C.F.R."),
    ],
)
def test_failure_cases(raw: str, expected: str) -> None:
    assert clean_citations(raw) == expected


# HEFFLEY CR. bug - "CR." (Crescent) in addresses must NOT become C.F.R.
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("#2607-1178 HEFFLEY CR. COQUITLAM, BRITISH COLUMBIA V3B0A7 CANADA", "#2607-1178 HEFFLEY CR. COQUITLAM, BRITISH COLUMBIA V3B0A7 CANADA"),
        ("HEFFLEY CR. 37 CFR 1.181", "HEFFLEY CR. 37 C.F.R. § 1.181"),
    ],
)
def test_no_cr_to_cfr_in_address(raw: str, expected: str) -> None:
    """CR. (Crescent) in addresses must not be normalized to C.F.R."""
    assert clean_citations(raw) == expected


# ============================================================
# SPEC GROUPS A–G (CITATION CLEANER CONSOLIDATED FIX SPEC)
# ============================================================


# A. Acronym Normalization
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 CFR 1.181", "37 C.F.R. § 1.181"),
        ("37CFR 1.550(c)", "37 C.F.R. § 1.550(c)"),
        ("CFR 1.182", "37 C.F.R. § 1.182"),
        ("35 USC 101", "35 U.S.C. § 101"),
    ],
)
def test_spec_a_acronym_normalization(raw: str, expected: str) -> None:
    """Acronym forms normalized: CFR->C.F.R., USC->U.S.C., MPEP->MPEP."""
    assert clean_citations(raw) == expected


# B. Trailing Garbage
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("35 U.S.C. § 302.", "35 U.S.C. § 302"),
        ("35 U.S.C. § 302...", "35 U.S.C. § 302"),
        ("37 C.F.R. § 1.182).", "37 C.F.R. § 1.182"),
    ],
)
def test_spec_b_trailing_garbage(raw: str, expected: str) -> None:
    """No trailing dot(s) or stray parenthesis."""
    assert clean_citations(raw) == expected


# C. Missing §
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 C.F.R. 1.181", "37 C.F.R. § 1.181"),
        ("MPEP 2266.03", "MPEP § 2266.03"),
    ],
)
def test_spec_c_missing_section_symbol(raw: str, expected: str) -> None:
    """§ inserted once and correctly spaced."""
    assert clean_citations(raw) == expected


# D. OCR Parentheses
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 C.F.R. § 1.137(b}(1)", "37 C.F.R. § 1.137(b)(1)"),
        ("MPEP § 804(1\\(D)", "MPEP § 804(1)(D)"),
    ],
)
def test_spec_d_ocr_parentheses(raw: str, expected: str) -> None:
    """Parentheses balanced and valid (b}->b), \\(->)()."""
    assert clean_citations(raw) == expected


# E. Roman OCR
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("MPEP § 2265 VIL. 45.", "MPEP § 2265 VII 45"),
        ("MPEP § 2271(II1)", "MPEP § 2271(III)"),
    ],
)
def test_spec_e_roman_ocr(raw: str, expected: str) -> None:
    """Roman numerals corrected only in clear MPEP context."""
    assert clean_citations(raw) == expected


# F. Leading Numeric Noise
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("735 U.S.C. 305", "35 U.S.C. § 305"),
        ("737CFR. § 1.182", "37 C.F.R. § 1.182"),
    ],
)
def test_spec_f_leading_numeric_noise(raw: str, expected: str) -> None:
    """Only CFR/USC contexts cleaned; case law unchanged."""
    assert clean_citations(raw) == expected


# F. Negative - case law unchanged
@pytest.mark.parametrize(
    "raw",
    [
        "51424 U.S. 319, 334 (U.S. 1976)",
        "190 USPQ 425",
        "90/013,069 06/07/2017 RE43529",
    ],
)
def test_spec_f_negative_unchanged(raw: str) -> None:
    """Case citations, USPQ, metadata remain unchanged."""
    assert clean_citations(raw) == raw


# G. MPEP Consistency
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("3° MPEP 2266.03.", "MPEP § 2266.03"),
        ("19 MPEP § 2261.", "MPEP § 2261"),
    ],
)
def test_spec_g_mpep_consistency(raw: str, expected: str) -> None:
    """All MPEP citations uniform."""
    assert clean_citations(raw) == expected


# ============================================================
# OCR FIXES (comma, 35->37, 37 default, brackets, etc.)
# ============================================================


# Comma as decimal, trailing period, 35 CFR -> 37 CFR
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 CFR 1,183", "37 C.F.R. § 1.183"),
        ("DECISION ON PETITION UNDER 37 CFR 1,183", "DECISION ON PETITION UNDER 37 C.F.R. § 1.183"),
        ("MPEP § 724.02.", "MPEP § 724.02"),
        ("submitted in accordance with MPEP § 724.02. If any", "submitted in accordance with MPEP § 724.02 If any"),
    ],
)
def test_comma_decimal_and_trailing_period(raw: str, expected: str) -> None:
    """1,183 -> 1.183; trailing period stripped."""
    assert clean_citations(raw) == expected


# 35 CFR -> 37 CFR, add 37 when missing
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("35 C.F.R. § 1.181", "37 C.F.R. § 1.181"),
        ("35 C.F.R. § 2635.402(a)", "37 C.F.R. § 2635.402(a)"),
        ("C.F.R. § 1.111", "37 C.F.R. § 1.111"),
        ("C.F.R. § 1.116", "37 C.F.R. § 1.116"),
        ("C.F.R. § 1.116(b)", "37 C.F.R. § 1.116(b)"),
    ],
)
def test_cfr_title_fixes(raw: str, expected: str) -> None:
    """35 is USC; 37 is CFR. Add 37 when missing."""
    assert clean_citations(raw) == expected


# OCR: section number, parentheses, brackets
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37 C.F.R. § 1.1.83", "37 C.F.R. § 1.183"),
        ("37 C.F.R. § 1.510(b)5)", "37 C.F.R. § 1.510(b)(5)"),
        ("37 C.F.R. § 1.550(c)", "37 C.F.R. § 1.550(c)"),
        ("37 C.F.R. § 1.550(C)(2)", "37 C.F.R. § 1.550(C)(2)"),
        ("37 C.F.R. § 1206(I])", "37 C.F.R. § 1206(II)"),
        ("37 C.F.R. § 41.37({a)", "37 C.F.R. § 41.37(a)"),
        ("C.F.R. § 2635.102(])", "37 C.F.R. § 2635.102(I)"),
    ],
)
def test_ocr_section_and_parens(raw: str, expected: str) -> None:
    """1.1.83->1.183; )5)->)(5); {->(; (1])/(I])->(II); (])->(I)."""
    assert clean_citations(raw) == expected


# Spacing: 37C.F.R., 37CFR1
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("37C.F.R. § 1.550(c)", "37 C.F.R. § 1.550(c)"),
        ("37CFR1", "37 C.F.R."),
    ],
)
def test_cfr_spacing(raw: str, expected: str) -> None:
    """37C.F.R. -> 37 C.F.R.; 37CFR1 -> 37 C.F.R. (no section: § 1 likely incomplete)."""
    assert clean_citations(raw) == expected


# MPEP OCR: 1I->II, ]->), (D(A)->(D)(A)
@pytest.mark.parametrize(
    "raw,expected",
    [
        ("MPEP § 1206(I])", "MPEP § 1206(II)"),
        ("MPEP § 2258(1I)", "MPEP § 2258(II)"),
        ("MPEP § 711.03(C)(D(A)", "MPEP § 711.03(C)(D)(A)"),
        ("MPEP § 804(1])", "MPEP § 804(II)"),
        ("MPEP § 804(I])", "MPEP § 804(II)"),
        ("MPEP § 804(II)", "MPEP § 804(II)"),
    ],
)
def test_mpep_ocr(raw: str, expected: str) -> None:
    """Roman 1I->II; (1])/(I])->(II); (])->(I); (D(A)->(D)(A)."""
    assert clean_citations(raw) == expected


# Negative: do not replace comma in application numbers
@pytest.mark.parametrize(
    "raw",
    [
        "90/013,069 06/07/2017 RE43529",
    ],
)
def test_comma_decimal_negative(raw: str) -> None:
    """Application numbers with comma unchanged."""
    assert clean_citations(raw) == raw
